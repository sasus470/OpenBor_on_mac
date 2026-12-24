# OpenBOR on macOS

Native macOS frontend and patched OpenBOR engine build for Apple Silicon Macs.

Latest release: **2.1.1**, updated with **20261225-0013** builds for
Apple Silicon and experimental Intel. See [release notes](docs/RELEASE_2.1.1.md).

This project packages:

- a patched OpenBOR engine source tree for macOS
- a native SwiftUI frontend launcher
- a reusable macOS build script for generating the app bundle

## What This Repo Contains

- `OpenBORFrontend/`
  SwiftUI macOS launcher UI
- `openbor-src/`
  OpenBOR source tree used for the macOS port
- `OpenBORMacV2/`
  Shared V2 runtime host, Metal/OpenGL rendering, quick menu and state management
- `build_openbor_frontend.sh`
  Main script that builds the engine and packages the frontend app

## Current Features

- native macOS launcher app
- current V2 engine with selectable Metal and OpenGL rendering
- keyboard and Bluetooth controller input
- quick menu with configurable shortcut and English, Italian, Spanish and Portuguese
- suspended live sessions, disk savestate slots and selectable shader presets
- preview-based rewind with synchronized music and half-second checkpoints
- fullscreen/windowed rewind layouts and optional animated launcher background
- selectable sidebar list or centered library grid, with animated game titles
- configurable PAK library folder and optional fullscreen game launch
- optional fullscreen cursor hiding with visible window controls and Dock edges
- generated local covers, local file import and an embedded online cover-search browser
- local SQLite cover cache; manually chosen covers are preserved
- command-line game launches automatically quit the launcher when the game closes
- support-ready structure for future frontend integrations such as ES-DE

## Build Requirements

- macOS on Apple Silicon
- Xcode command line tools
- Homebrew
- required libraries installed through Homebrew:
  - `sdl2`
  - `sdl2_gfx`
  - `libpng`
  - `libogg`
  - `libvorbis`
  - `libvpx`

## How To Build

From the repository root:

```bash
./build_openbor_frontend.sh
```

The generated app will be placed in:

```text
build/frontend/OpenBOR Frontend Launcher.app
```

### Intel Build

An experimental Intel (`x86_64`) build can be prepared separately:

```bash
python3 build_openbor_intel.py
```

This requires Xcode, Python 3.9 or later, CMake and Ninja. It downloads
checksum-verified dependencies into an isolated temporary build directory,
compiles missing Intel libraries and writes the versioned app/ZIP to
`build/intel/final/`. The installed Apple Silicon launcher is not replaced.
Intel builds require macOS 14 or later and still need testing on physical Intel
hardware; Rosetta tests on Apple Silicon are only a preliminary check.

## Runtime Notes

- Launcher Settings offers Metal (default) and OpenGL host rendering with the same current V2 engine, quick menu, shaders, and live savestates. The selection applies to new sessions; resuming a suspended session keeps its original renderer.
- The arcade-style launcher includes an optional animated background, which pauses while playing or when the app is inactive and respects Reduce Motion. Language and quick-menu shortcut settings also apply to the in-game menu.
- Optional rewind can be enabled in Settings or the quick menu, with a configurable shortcut (initially F6). Press it to pause and browse a bottom horizontal rail of 30 session-local checkpoints at half-second intervals, oldest left and newest right. Hover/click or arrows change the full-screen visual preview without applying state. Enter, controller A or Resume here confirms; Escape/B cancels without changing the game. Short synthesized opening/navigation cues accompany browsing. Confirmation restores the checkpoint in the same engine process and discards its future history. Background clocks and scrolling state are included. History resets on level changes or disabling rewind, and manual save slots are unaffected.
- Rewind restores the music decoder cursor, buffered PCM and mixer position together with volume/fade state for the selected checkpoint (OGG and BOR/ADPCM). These audio checkpoints are session-local, not part of disk savestates. New V8 snapshots preserve transient-effect cleanup flags, while V6/V7 imports remain supported.
- The rewind rail centers the active checkpoint, including both endpoints. Empty space to the right of the newest frame fills with newer checkpoints when browsing backwards. Each arrow/D-pad press has a short navigation cue, including presses at the history limits.
- The selected game preview fits entirely above the rewind rail. Windowed mode uses smaller thumbnails and controls, while fullscreen retains the larger rail and navigation hints.
- The launcher stores its user data in `~/Library/Application Support/OpenBOR Frontend/`
- Covers are cached locally and stored in a local SQLite database
- Imported covers are copied into the local `Covers` folder

## Command Line Usage

The frontend launcher also supports command-line usage for integrations and advanced workflows.

When a game is launched from the command line, closing its window also quits the launcher and shuts down the engine. Normal launches from the library keep the launcher open for resume or another game.

Supported options:

- `--pak <file>`
- `--launch <file>`
- `--paks-dir <dir>`
- `--saves-dir <dir>`
- `--logs-dir <dir>`
- `--screenshots-dir <dir>`
- `--engine-arg <arg>`
- `--engine-args ...`
- `--help`

Examples:

```bash
./build/final/OpenBOR\ Frontend\ Launcher.app/Contents/MacOS/openbor-launch --pak "/path/to/game.pak"
```

```bash
./build/final/OpenBOR\ Frontend\ Launcher.app/Contents/MacOS/openbor-launch --pak "/path/to/game.pak" --saves-dir "/path/to/saves"
```

If a single file path is passed directly, `openbor-launch` treats it as a `.pak` shortcut automatically.

## GitHub Releases

Source code belongs in the repository.

Built app packages such as:

- `.app`
- `.zip`

should be published through GitHub `Releases`, not committed into source control.

Current launcher build: **V2.0, 20261003-1512**, macOS 14+ on Apple Silicon.
See [release notes](docs/RELEASE_20261003.md). Historical development builds are
archived separately and should not be confused with the current launcher.
Games, user saves, logs and compilation caches are not distributed.

Prepare the current package and a cleaned historical archive locally with:

```bash
python3 tools/prepare_release.py
```

Use `--current-only` when publishing an update without rebuilding the historical archive.

The generated packages and SHA-256 manifests are placed in `build/publish/`.

## Project Status

This is a custom macOS port and frontend integration project, not an official OpenBOR release.

The current focus is:

- stable macOS launcher workflow
- native-feeling frontend UX
- preserving compatibility with OpenBOR content on Apple Silicon
