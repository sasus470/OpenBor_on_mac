"""Build an isolated Intel launcher without changing the installed ARM app."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
import urllib.request

ROOT = Path(__file__).resolve().parent
# The legacy Makefile splits include paths on spaces, so stage outside the project path.
WORK = Path("/tmp") / ("openbor-intel-" + hashlib.sha256(str(ROOT).encode()).hexdigest()[:12])
PREFIX = WORK / "dependencies"
MANIFEST = []


def run(*args, cwd=None, env=None):
    subprocess.run([str(arg) for arg in args], cwd=cwd, env=env, check=True)


def make_writable(folder):
    for path in folder.rglob("*"):
        if not path.is_symlink():
            path.chmod(path.stat().st_mode | 0o200)


def download(url, destination, checksum=None):
    destination.parent.mkdir(parents=True, exist_ok=True)
    if not destination.exists():
        headers = {}
        if url.startswith("https://ghcr.io/"):
            token_url = "https://ghcr.io/token?service=ghcr.io&scope=repository:homebrew/core/" + url.split("/core/")[1].split("/")[0] + ":pull"
            with urllib.request.urlopen(token_url, timeout=60) as response:
                headers["Authorization"] = "Bearer " + json.load(response)["token"]
        request = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(request, timeout=120) as response, destination.open("wb") as output:
            shutil.copyfileobj(response, output)
    digest = hashlib.sha256(destination.read_bytes()).hexdigest()
    if checksum and digest != checksum:
        destination.unlink()
        raise RuntimeError(f"Checksum mismatch: {url}")
    return digest


def unpack(archive, destination):
    destination.mkdir(parents=True, exist_ok=True)
    with tarfile.open(archive) as source:
        base = destination.resolve()
        for member in source.getmembers():
            target = (base / member.name).resolve()
            if base not in target.parents and target != base:
                raise RuntimeError(f"Unsafe archive path: {member.name}")
            if member.isdev() or member.isfifo():
                raise RuntimeError(f"Unsafe archive entry: {member.name}")
            if member.issym() or member.islnk():
                link = ((target.parent if member.issym() else base) / member.linkname).resolve()
                if base not in link.parents and link != base:
                    raise RuntimeError(f"Unsafe archive link: {member.name}")
        source.extractall(destination)


def bottle(name):
    metadata = WORK / "downloads" / (name + ".json")
    download(f"https://formulae.brew.sh/api/formula/{name}.json", metadata)
    info = json.loads(metadata.read_text())
    package = info["bottle"]["stable"]["files"].get("sonoma")
    if not package:
        stable = info["urls"]["stable"]
        return source(name + "-" + info["versions"]["stable"], stable["url"], stable["checksum"])
    archive = WORK / "downloads" / (name + ".tar.gz")
    download(package["url"], archive, package["sha256"])
    folder = WORK / "bottles" / name
    if not folder.exists():
        unpack(archive, folder)
    keg = next((folder / name).iterdir())
    for directory in ["include", "lib"]:
        if (keg / directory).exists():
            shutil.copytree(keg / directory, PREFIX / directory, dirs_exist_ok=True)
    make_writable(PREFIX)
    MANIFEST.append({"name": name, "version": info["versions"]["stable"], "license": info["license"], "url": package["url"], "sha256": package["sha256"]})
    return None


def source(name, url, checksum):
    archive = WORK / "downloads" / (name + ".tar.gz")
    download(url, archive, checksum)
    folder = WORK / "sources" / name
    if not folder.exists():
        unpack(archive, folder)
    MANIFEST.append({"name": name, "url": url, "sha256": checksum})
    return next(folder.iterdir())


def assembler():
    metadata = WORK / "downloads/nasm.json"
    download("https://formulae.brew.sh/api/formula/nasm.json", metadata)
    info = json.loads(metadata.read_text())
    architecture = subprocess.check_output(["uname", "-m"], text=True).strip()
    tag = "arm64_sonoma" if architecture == "arm64" else "sonoma"
    package = info["bottle"]["stable"]["files"][tag]
    archive = WORK / "downloads/nasm.tar.gz"
    download(package["url"], archive, package["sha256"])
    folder = WORK / "tools/nasm"
    if not folder.exists():
        unpack(archive, folder)
    MANIFEST.append({"name": "nasm (build tool only)", "url": package["url"], "sha256": package["sha256"]})
    return next((folder / "nasm").iterdir()) / "bin"


def relocate(folder):
    libraries = {p.name: p for p in folder.glob("*.dylib") if p.is_file()}
    primary = ["libSDL2_gfx-1.0.0.dylib", "libSDL2-2.0.0.dylib", "libvorbisfile.3.dylib",
               "libvorbisenc.2.dylib", "libvorbis.0.dylib", "libogg.0.dylib", "libpng16.16.dylib"]
    primary += [name for name in libraries if name.startswith("libvpx.") and name.split(".")[1].isdigit()]
    aliases = {}
    for name in libraries:
        for canonical in primary:
            if name.split(".")[0] == canonical.split(".")[0]:
                aliases[name] = canonical
                break
        if name.startswith("libpng"):
            aliases[name] = "libpng16.16.dylib"
        if name.startswith("libSDL2_gfx"):
            aliases[name] = "libSDL2_gfx-1.0.0.dylib"
        if name.startswith("libSDL2") and not name.startswith("libSDL2_gfx"):
            aliases[name] = "libSDL2-2.0.0.dylib"
        if name not in aliases:
            raise RuntimeError(f"Unknown library: {name}")
    for path in libraries.values():
        run("lipo", path, "-verify_arch", "x86_64")
        run("install_name_tool", "-id", "@rpath/" + aliases[path.name], path)
        output = subprocess.check_output(["otool", "-L", str(path)], text=True)
        for line in output.splitlines()[2:]:
            dependency = line.strip().split(" (", 1)[0]
            basename = Path(dependency).name
            if basename in libraries:
                run("install_name_tool", "-change", dependency, "@loader_path/" + aliases[basename], path)
            elif not dependency.startswith(("/usr/lib/", "/System/Library/")):
                raise RuntimeError(f"Unbundled dependency {dependency} in {path}")
        run("codesign", "--force", "--sign", "-", path)
    return aliases


def main():
    PREFIX.mkdir(parents=True, exist_ok=True)
    make_writable(PREFIX)
    for name in ["libogg", "libvorbis"]:
        bottle(name)
    png = bottle("libpng")
    if png:
        run("cmake", "-S", png, "-B", WORK / "png-build", "-G", "Ninja", "-DCMAKE_OSX_ARCHITECTURES=x86_64", "-DCMAKE_OSX_DEPLOYMENT_TARGET=14.0", "-DCMAKE_BUILD_TYPE=Release", f"-DCMAKE_INSTALL_PREFIX={PREFIX}", "-DPNG_SHARED=ON", "-DPNG_STATIC=OFF", "-DPNG_TESTS=OFF", "-DPNG_TOOLS=OFF")
        run("cmake", "--build", WORK / "png-build", "-j", "8")
        run("cmake", "--install", WORK / "png-build")
    vpx = bottle("libvpx")
    if vpx:
        env = os.environ.copy()
        env["PATH"] = str(assembler()) + os.pathsep + env["PATH"]
        env.update(CC="clang", CXX="clang++", CFLAGS="-arch x86_64 -mmacosx-version-min=14.0", LDFLAGS="-arch x86_64 -mmacosx-version-min=14.0")
        if not (vpx / "config.mk").exists():
            run(vpx / "configure", "--target=x86_64-darwin23-gcc", f"--prefix={PREFIX}", "--as=nasm", "--enable-shared", "--disable-static", "--disable-examples", "--disable-tools", "--disable-docs", "--disable-unit-tests", cwd=vpx, env=env)
        run("make", "-j8", cwd=vpx, env=env)
        run("make", "install", cwd=vpx, env=env)
    sdl = source("SDL2-2.32.10", "https://github.com/libsdl-org/SDL/releases/download/release-2.32.10/SDL2-2.32.10.tar.gz", "5f5993c530f084535c65a6879e9b26ad441169b3e25d789d83287040a9ca5165")
    run("cmake", "-S", sdl, "-B", WORK / "sdl-build", "-G", "Ninja", "-DCMAKE_OSX_ARCHITECTURES=x86_64", "-DCMAKE_OSX_DEPLOYMENT_TARGET=14.0", "-DCMAKE_BUILD_TYPE=Release", f"-DCMAKE_INSTALL_PREFIX={PREFIX}", "-DSDL_SHARED=ON", "-DSDL_STATIC=OFF", "-DSDL_TEST=OFF", "-DSDL_TESTS=OFF")
    run("cmake", "--build", WORK / "sdl-build", "-j", "8")
    run("cmake", "--install", WORK / "sdl-build")
    gfx = source("SDL2_gfx-1.0.4", "https://www.ferzkopp.net/Software/SDL2_gfx/SDL2_gfx-1.0.4.tar.gz", "63e0e01addedc9df2f85b93a248f06e8a04affa014a835c2ea34bfe34e576262")
    run("xcrun", "clang", "-arch", "x86_64", "-mmacosx-version-min=14.0", "-O2", "-dynamiclib", "-Wl,-headerpad_max_install_names", "-I", PREFIX / "include/SDL2", "-L", PREFIX / "lib", "-lSDL2", *[gfx / name for name in ["SDL2_framerate.c", "SDL2_gfxPrimitives.c", "SDL2_imageFilter.c", "SDL2_rotozoom.c"]], "-o", PREFIX / "lib/libSDL2_gfx-1.0.0.dylib")
    shutil.copy(PREFIX / "lib/libSDL2_gfx-1.0.0.dylib", PREFIX / "lib/libSDL2_gfx.dylib")
    for header in gfx.glob("*.h"):
        shutil.copy(header, PREFIX / "include/SDL2")
    aliases = relocate(PREFIX / "lib")
    engine = WORK / "engine"
    shutil.copytree(ROOT / "openbor-src/engine", engine, dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns("releases", "android", ".git", "*.o", "*.elf", "*.pak", "OpenBOR"))
    include = f'-I"{PREFIX}/include" -I"{PREFIX}/include/SDL2"'
    # Relink against the canonical install names, even when object files are cached.
    for name in ["OpenBOR", "OpenBOR.elf"]:
        (engine / name).unlink(missing_ok=True)
    run("make", "-j8", "BUILD_DARWIN=1", "CC=clang", "ARCHFLAGS=-arch x86_64 -mmacosx-version-min=14.0", "TARGET_ARCH=x86_64", f"EXTRA_INCLUDES={PREFIX}/include", f"EXTRA_LIBRARIES={PREFIX}/lib", f"LIBPNG_PREFIX={PREFIX}", f"SDL2_CFLAGS={include}", f'SDL2_LIBS=-L"{PREFIX}/lib" -lSDL2', f'SDL2_GFX_LIBS=-L"{PREFIX}/lib" -lSDL2_gfx', cwd=engine)
    app = WORK / "OpenBOR.app"
    if app.exists():
        shutil.rmtree(app)
    contents = app / "Contents"
    for name in ["MacOS", "Resources", "Libraries"]:
        (contents / name).mkdir(parents=True, exist_ok=True)
    shutil.copy(engine / "OpenBOR", contents / "MacOS/OpenBOR-bin")
    # Read the canonical shell wrapper without requiring an existing ARM bundle.
    packaging = (ROOT / "openbor-src/engine/release_mac_app.sh").read_text()
    marker = 'cat > "$MACOS_DIR/OpenBOR" <<\'EOF\'\n'
    _, found, remainder = packaging.partition(marker)
    wrapper, ended, _ = remainder.partition("\nEOF\n")
    if not found or not ended or not wrapper.startswith("#!/bin/sh"):
        raise RuntimeError("Cannot locate the canonical engine launch wrapper")
    wrapper_path = contents / "MacOS/OpenBOR"
    wrapper_path.write_text(wrapper + "\n")
    wrapper_path.chmod(0o755)
    for source_name, target in [("Info.plist", contents), ("PkgInfo", contents), ("OpenBOR.icns", contents / "Resources")]:
        shutil.copy(engine / "resources" / source_name, target)
    for name in sorted(set(aliases.values())):
        shutil.copy(PREFIX / "lib" / name, contents / "Libraries" / name)
    notices = contents / "Resources/ThirdParty"
    notices.mkdir(parents=True, exist_ok=True)
    license_roots = [("SDL2", sdl), ("SDL2_gfx", gfx)]
    for folder in (WORK / "bottles").iterdir():
        license_roots.append((folder.name, next((folder / folder.name).iterdir())))
    for folder in (WORK / "sources").iterdir():
        if folder.name.startswith(("libpng", "libvpx")):
            license_roots.append((folder.name, next(folder.iterdir())))
    for name, folder in license_roots:
        for filename in ["COPYING", "LICENSE", "LICENSE.txt", "LICENSE.TXT", "PATENTS", "COPYING.txt"]:
            if (folder / filename).is_file():
                shutil.copy(folder / filename, notices / (name + "-" + filename))
    (notices / "dependency-manifest.json").write_text(json.dumps(MANIFEST, indent=2) + "\n")
    shutil.copy(ROOT / "openbor-src/engine/LICENSE", notices / "OpenBOR-LICENSE")
    binary = contents / "MacOS/OpenBOR-bin"
    output = subprocess.check_output(["otool", "-L", str(binary)], text=True)
    for line in output.splitlines()[1:]:
        dependency = line.strip().split(" (", 1)[0]
        basename = aliases.get(Path(dependency).name, Path(dependency).name)
        if (contents / "Libraries" / basename).exists():
            run("install_name_tool", "-change", dependency, "@executable_path/../Libraries/" + basename, binary)
        elif not dependency.startswith(("/usr/lib/", "/System/Library/")):
            raise RuntimeError(f"Unbundled engine dependency: {dependency}")
    run("codesign", "--force", "--deep", "--sign", "-", app)
    env = os.environ.copy()
    # Sign and archive outside file-provider folders, which can inject FinderInfo.
    env.update(FRONTEND_ARCH="x86_64", FRONTEND_BUILD_DIR=str(WORK / "frontend"), FRONTEND_FINAL_DIR=str(WORK / "final"), FRONTEND_APP_NAME="OpenBOR Frontend Launcher Intel", ENGINE_APP_SOURCE=str(app))
    run(ROOT / "build_openbor_frontend.sh", env=env)
    output = ROOT / "build/intel/final"
    output.mkdir(parents=True, exist_ok=True)
    latest = sorted((WORK / "final").glob("OpenBOR Frontend Launcher Intel [0-9]*.zip"))[-1]
    shutil.copy(latest, output / latest.name)
    checksum = hashlib.sha256(latest.read_bytes()).hexdigest()
    (output / "SHA256SUMS.txt").write_text(f"{checksum}  {latest.name}\n")
    # Script signatures are stored in extended attributes, not in Mach-O data.
    archive = ROOT / "build/archived-apps.noindex/project-build/intel/final"
    archive.mkdir(parents=True, exist_ok=True)
    run("ditto", "--rsrc", "--extattr", latest.with_suffix(".app"), archive / latest.with_suffix(".app").name)
    (ROOT / "build/intel/dependency-manifest.json").write_text(json.dumps(MANIFEST, indent=2) + "\n")
    print("Intel package:", output / latest.name)


if __name__ == "__main__":
    main()
