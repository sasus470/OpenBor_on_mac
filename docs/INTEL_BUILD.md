# Intel Build

Current Intel build: `20261004-0122`, based on the current V2 launcher source.
Target: `x86_64`, macOS 14 or later. This is a separate experimental package,
not a Universal app, and has not yet been validated on physical Intel hardware.

## Package

`build/intel/final/OpenBOR Frontend Launcher Intel 20261004-0122.zip`

The archive contains the launcher, current V2 engine, Intel dependencies and
third-party license notices. No games, user saves or personal logs are included.
The Apple Silicon app installed in Applications was not replaced.

This build reclaims host focus on the first game frame for all launches, not
only live savestate restores. Automatic fullscreen is deferred until that
frame, after the engine's hidden SDL window has initialized.

## Rebuild

Run `python3 build_openbor_intel.py` with Xcode, CMake and Ninja available.
The script keeps its engine sources, downloaded dependencies and intermediate
objects in a project-specific `/tmp/openbor-intel-*` directory. Final artifacts
are copied into `build/intel/final/`.

SDL2 2.32.10 and SDL2_gfx 1.0.4 are compiled from their checksum-verified upstream
archives. Ogg/Vorbis use official Intel Homebrew packages. PNG and VPX are built
from verified upstream source when Intel packages are unavailable. NASM is a
build-only tool, not bundled with the app. Download provenance and hashes are
recorded in `build/intel/dependency-manifest.json` and inside the engine's
`Contents/Resources/ThirdParty/` folder.

## Validation

- All 10 bundled Mach-O binaries/libraries contain only `x86_64` code.
- Runtime library dependencies resolve within the bundle or to macOS system libraries.
- Local ad-hoc signatures pass deep, strict verification on staging and on the extracted ZIP.
- Rosetta CLI tests passed for help, `--pak`, `--launch`, actual game-frame publication and custom log folders.
- Rosetta integration tests passed for Metal and OpenGL rendering, keyboard quick-menu input, live suspension/resume and fast shutdown, with no duplicate SDL loading.
- Windowed and fullscreen integration tests passed for both renderers, checking that the host is key and on the active Space.
- GUI checks of the actual launcher confirmed Metal fullscreen and OpenGL windowed/fullscreen startup, with immediate F1 quick-menu input.

Launch the runtime test app through LaunchServices (`open -n -W` with `--env`
for its isolated support root and test PAK), rather than directly from a shell,
to test foreground activation. Do not run another GUI test concurrently.
The test uses AppKit's application event loop and waits for native fullscreen
animations before issuing input or resuming a suspended session.

File-provider folders can inject FinderInfo into the loose `.app` copy in
Documents, invalidating strict verification there. Use the verified ZIP and
extract it outside a synced folder for distribution and signature checks.

Rosetta execution does not validate physical Intel GPU behavior, performance or
controller hardware. The app is locally signed, not Apple-notarized. Do not
label this build as fully Intel-tested until a physical Mac has been tested.
