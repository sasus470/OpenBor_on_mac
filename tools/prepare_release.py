"""Package the validated launcher and historical ZIPs without personal/game data."""
import argparse
import hashlib
import json
import pathlib
import plistlib
import re
import shutil
import subprocess
import tempfile
import zipfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
FINAL = ROOT / "build/final"
APP = ROOT / "build/frontend/OpenBOR Frontend Launcher.app"


def excluded(name):
    lower = name.lower()
    return (lower.endswith((".pak", ".sav", ".cfg", ".log", ".sqlite", ".boot", ".entityvars"))
            or any(segment in lower for segment in ("/logs/", "/saves/", "/screenshots/"))
            or lower.endswith(("/openborlog.txt", "/scriptlog.txt")))


def digest(path):
    result = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(chunk)
    return result.hexdigest()


def prepare(current_only=False, app=APP, build_stamp=None, release_version=None):
    app = app.resolve()
    dated = sorted(path for path in FINAL.glob("*.zip")
                   if re.fullmatch(r"OpenBOR Frontend Launcher \d{8}-\d{4}\.zip", path.name))
    if not dated:
        raise SystemExit("No versioned launcher packages found")
    latest = FINAL / f"OpenBOR Frontend Launcher {build_stamp}.zip" if build_stamp else dated[-1]
    if not latest.is_file():
        raise SystemExit(f"Build package not found: {latest}")
    stamp = re.search(r"\d{8}-\d{4}", latest.name).group()
    # Refuse to label a different build as the validated latest package.
    with zipfile.ZipFile(latest) as archive:
        for suffix in ("/Contents/MacOS/OpenBORFrontend",
                       "/Contents/Resources/Engine/OpenBOR.app/Contents/MacOS/OpenBOR-bin"):
            entries = [name for name in archive.namelist() if name.endswith(suffix) and not name.startswith("__MACOSX/")]
            if len(entries) != 1 or hashlib.sha256(archive.read(entries[0])).hexdigest() != digest(app / suffix.lstrip("/")):
                raise SystemExit("Latest versioned package does not match the current built app")
    with (app / "Contents/Info.plist").open("rb") as stream:
        version = release_version or plistlib.load(stream)["CFBundleShortVersionString"]
    if not re.fullmatch(r"\d+\.\d+(?:\.\d+)?", version):
        raise SystemExit("Release version must be numeric, for example 2.1.1")
    output = ROOT / "build/publish" / f"v{version}-{stamp}"
    output.mkdir(parents=True, exist_ok=True)
    current = output / f"OpenBOR-Frontend-Launcher-V{version}-{stamp}-macOS-arm64.zip"
    # Package a clean copy: engine startup can create runtime directories in the bundle.
    def ignore_runtime_data(directory, names):
        return [name for name in names
                if excluded((pathlib.Path(directory) / name).relative_to(app).as_posix()
                            + ("/" if (pathlib.Path(directory) / name).is_dir() else ""))]

    with tempfile.TemporaryDirectory(prefix="release-stage-", dir=output) as staging:
        staged_app = pathlib.Path(staging) / "OpenBOR Frontend Launcher.app"
        shutil.copytree(app, staged_app, symlinks=True, ignore=ignore_runtime_data)
        for suffix in ("Contents/MacOS/OpenBORFrontend",
                       "Contents/Resources/Engine/OpenBOR.app/Contents/MacOS/OpenBOR-bin"):
            if digest(staged_app / suffix) != digest(app / suffix):
                raise SystemExit(f"Packaging changed the validated executable: {suffix}")
        if release_version:
            plist_path = staged_app / "Contents/Info.plist"
            with plist_path.open("rb") as stream:
                info = plistlib.load(stream)
            info["CFBundleShortVersionString"] = release_version
            info["CFBundleVersion"] = stamp.replace("-", ".")
            with plist_path.open("wb") as stream:
                plistlib.dump(info, stream, sort_keys=False)
            subprocess.run(["xattr", "-cr", str(staged_app)], check=True)
            subprocess.run(["codesign", "--force", "--deep", "--sign", "-", str(staged_app)], check=True)
            subprocess.run(["codesign", "--verify", "--deep", "--strict", str(staged_app)], check=True)
        subprocess.run(["ditto", "-c", "-k", "--sequesterRsrc", "--keepParent", str(staged_app), str(current)], check=True)
    with zipfile.ZipFile(current) as archive:
        if any(excluded(name) for name in archive.namelist()):
            current.unlink()
            raise SystemExit("Current app contains game/runtime data; distribution refused")
    if current_only:
        checksum = digest(current)
        manifest = {"current_build": stamp, "version": version,
                    "packages": [{"file": current.name, "sha256": checksum}]}
        (output / "release-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        (output / "SHA256SUMS.txt").write_text(f"{checksum}  {current.name}\n", encoding="ascii")
        print(f"Current package: {current.name}")
        print(f"Output: {output}")
        return
    historical = [path for path in sorted(FINAL.glob("*.zip")) if path != latest]
    history = output / f"Historical-Launcher-Builds-through-{stamp}.zip"
    manifest = {"current_build": stamp, "version": version, "historical_count": len(historical), "builds": []}
    with zipfile.ZipFile(history, "w", compression=zipfile.ZIP_STORED, allowZip64=True) as outer:
        for path in historical:
            with zipfile.ZipFile(path) as archive:
                omissions = [item.filename for item in archive.infolist() if excluded(item.filename)]
                asset = path
                if omissions:
                    asset = output / (path.stem + "-clean.zip")
                    with zipfile.ZipFile(asset, "w", compression=zipfile.ZIP_DEFLATED) as cleaned:
                        for item in archive.infolist():
                            if not excluded(item.filename):
                                cleaned.writestr(item, archive.read(item.filename))
            outer.write(asset, arcname=asset.name)
            manifest["builds"].append({"file": asset.name, "sha256": digest(asset), "removed_entries": len(omissions)})
    manifest["packages"] = [{"file": path.name, "sha256": digest(path)} for path in (current, history)]
    (output / "release-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (output / "SHA256SUMS.txt").write_text("".join(f"{digest(path)}  {path.name}\n" for path in (current, history)), encoding="ascii")
    print(f"Current package: {current.name}")
    print(f"Historical builds: {len(historical)} ({history.stat().st_size // (1024 * 1024)} MiB)")
    print(f"Output: {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--current-only", action="store_true",
                        help="Prepare only the current release; leave historical archives unchanged")
    parser.add_argument("--app", type=pathlib.Path, default=APP,
                        help="Validated app bundle to package")
    parser.add_argument("--build-stamp", help="Explicit numbered build to validate against")
    parser.add_argument("--version", help="Release version to set in the staged bundle")
    args = parser.parse_args()
    if args.build_stamp and not re.fullmatch(r"\d{8}-\d{4}", args.build_stamp):
        parser.error("--build-stamp must use YYYYMMDD-HHMM")
    prepare(args.current_only, args.app, args.build_stamp, args.version)
