"""Prepare verified ARM/Intel assets for an update to an existing release."""
import argparse
import hashlib
import json
from pathlib import Path
import plistlib
import re
import shutil
import subprocess
import zipfile

from prepare_release import ROOT, digest, excluded, prepare


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--arm-app", required=True, type=Path)
    parser.add_argument("--intel-app", required=True, type=Path)
    parser.add_argument("--build-stamp", required=True)
    parser.add_argument("--version", required=True)
    args = parser.parse_args()
    if not re.fullmatch(r"\d{8}-\d{4}", args.build_stamp):
        parser.error("--build-stamp must use YYYYMMDD-HHMM")
    if not re.fullmatch(r"\d+\.\d+\.\d+", args.version):
        parser.error("--version must use major.minor.patch")

    intel_zip = ROOT / "build/intel/final" / f"OpenBOR Frontend Launcher Intel {args.build_stamp}.zip"
    suffixes = ("Contents/MacOS/OpenBORFrontend",
                "Contents/Resources/Engine/OpenBOR.app/Contents/MacOS/OpenBOR-bin")
    with zipfile.ZipFile(intel_zip) as archive:
        if any(excluded(name) for name in archive.namelist()):
            raise SystemExit("Intel archive contains game/runtime data; distribution refused")
        root = f"OpenBOR Frontend Launcher Intel {args.build_stamp}.app/"
        info = plistlib.loads(archive.read(root + "Contents/Info.plist"))
        if info["CFBundleShortVersionString"] != args.version:
            raise SystemExit("Intel archive has the wrong release version")
        for suffix in suffixes:
            if hashlib.sha256(archive.read(root + suffix)).hexdigest() != digest(args.intel_app / suffix):
                raise SystemExit("Intel archive does not match the validated app")
        mascot = "Contents/Resources/LauncherMascot.png"
        if hashlib.sha256(archive.read(root + mascot)).hexdigest() != digest(args.arm_app / mascot):
            raise SystemExit("ARM/Intel mascot assets do not match")

    for app, arch in ((args.arm_app, "arm64"), (args.intel_app, "x86_64")):
        for suffix in suffixes:
            subprocess.run(["lipo", str(app / suffix), "-verify_arch", arch], check=True)
    subprocess.run(["codesign", "--verify", "--deep", "--strict", str(args.intel_app)], check=True)
    prepare(True, args.arm_app, args.build_stamp, args.version)
    output = ROOT / "build/publish" / f"v{args.version}-{args.build_stamp}"
    intel_asset = output / f"OpenBOR-Frontend-Launcher-V{args.version}-{args.build_stamp}-macOS-x86_64.zip"
    shutil.copy2(intel_zip, intel_asset)
    arm_asset = output / f"OpenBOR-Frontend-Launcher-V{args.version}-{args.build_stamp}-macOS-arm64.zip"
    packages = [{"file": path.name, "architecture": arch, "experimental": arch == "x86_64",
                 "sha256": digest(path)}
                for path, arch in ((arm_asset, "arm64"), (intel_asset, "x86_64"))]
    (output / "release-manifest.json").write_text(json.dumps({
        "current_build": args.build_stamp, "version": args.version, "packages": packages
    }, indent=2) + "\n", encoding="utf-8")
    (output / "SHA256SUMS.txt").write_text("".join(
        f"{item['sha256']}  {item['file']}\n" for item in packages), encoding="ascii")
    print(f"ARM/Intel release assets ready: {output}")


if __name__ == "__main__":
    main()
