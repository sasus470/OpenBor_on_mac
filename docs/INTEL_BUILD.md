# Intel Build

Current Intel build: **2.1.1 / `20261225-0013`**, based on the current V2 launcher source.
Target: `x86_64`, macOS 14 or later. This is a separate experimental package,
not a Universal app, and has not yet been validated on physical Intel hardware.

## Package

`build/intel/final/OpenBOR Frontend Launcher Intel 20261225-0013.zip`

The archive contains the launcher, current V2 engine, Intel dependencies and
third-party license notices. No games, user saves or personal logs are included.
The Apple Silicon app installed in Applications was not replaced.

This update includes the 2.1.1 search-focus fix, the configurable fullscreen
cursor visibility setting, view-local cursor handling around native controls,
and the Airgallet stage-transition/projectile and Hyperduel compatibility fixes.
The engine and launcher were both recompiled for Intel; this is not the previous
Intel binary with a new version label.
The library headers now use only the orange mascot and controller on a
transparent background, without the app-icon tile. The mascot appears only on
the left in both layouts; the corresponding detail-header space stays empty.
The SELECT GAME / PLAYER ONE labels remain removed.

This build reclaims host focus on the first game frame for all launches, not
only live savestate restores. Automatic fullscreen is deferred until that
frame, after the engine's hidden SDL window has initialized.

## Rebuild

Run `python3 build_openbor_intel.py` with Xcode, CMake and Ninja available.
The script keeps its engine sources, downloaded dependencies and intermediate
objects in a project-specific `/tmp/openbor-intel-*` directory. Final artifacts
are copied into `build/intel/final/`. Loose numbered app copies are preserved in
`build/archived-apps.noindex/project-build/intel/final/` to avoid adding duplicate
launchers to the macOS application list.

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
- The cursor policy/region regression test also passes as an x86_64 executable under Rosetta.
- Rosetta integration tests passed for Metal and OpenGL rendering, keyboard quick-menu input, live suspension/resume and fast shutdown, with no duplicate SDL loading.
- Windowed and fullscreen integration tests passed for both renderers, checking that the host is key and on the active Space.
- Integration checks confirm the fullscreen cursor preference propagates to the game view, leaves the native top-control region visible and shows the pointer in the quick menu.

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
