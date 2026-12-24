"""Verify every executable/library in the Intel app and its portable dependencies."""
import argparse
from pathlib import Path
import plistlib
import subprocess


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("app", type=Path)
    args = parser.parse_args()
    app = args.app.resolve()
    assert not any(path.suffix.lower() == ".pak" for path in app.rglob("*")), "Release must not bundle games"
    engine = app / "Contents/Resources/Engine/OpenBOR.app/Contents/MacOS/OpenBOR-bin"
    count = 0
    for path in app.rglob("*"):
        if not path.is_file() or path.is_symlink():
            continue
        with path.open("rb") as stream:
            magic = stream.read(4)
        if magic not in [b"\xcf\xfa\xed\xfe", b"\xfe\xed\xfa\xcf"]:
            continue
        architectures = subprocess.check_output(["lipo", str(path), "-archs"], text=True).strip()
        assert architectures == "x86_64", (path, architectures)
        lines = subprocess.check_output(["otool", "-L", str(path)], text=True).splitlines()[1:]
        if path.suffix == ".dylib":
            lines = lines[1:]  # The library's own install name is not a dependency.
        for line in lines:
            dependency = line.strip().split(" (", 1)[0]
            if dependency.startswith(("/usr/lib/", "/System/Library/", "@rpath/libswift")):
                continue
            if dependency.startswith("@loader_path/"):
                target = path.parent / dependency.removeprefix("@loader_path/")
            elif dependency.startswith("@executable_path/"):
                target = engine.parent / dependency.removeprefix("@executable_path/")
            else:
                raise AssertionError((path, dependency))
            assert target.is_file(), (path, dependency)
        count += 1
    assert count >= 8
    with (app / "Contents/Info.plist").open("rb") as stream:
        assert plistlib.load(stream)["LSMinimumSystemVersion"] == "14.0"
    subprocess.run(["codesign", "--verify", "--deep", "--strict", str(app)], check=True)
    print(f"PASS: {count} Intel Mach-O files, bundled dependencies and signatures; macOS 14+")


if __name__ == "__main__":
    main()
