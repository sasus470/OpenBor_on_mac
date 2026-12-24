# OpenBOR Frontend Launcher 2.1.1

Updated Apple Silicon and Intel downloads based on user-tested build **20261225-0013**.
Requires macOS 14 or later. This is an update from release 2.1.

## Launcher And Fullscreen

- Fixed the library search field taking keyboard focus without being clicked.
- Added a persistent fullscreen cursor visibility setting, translated into
  English, Italian, Spanish and Portuguese.
- Cursor hiding is restricted to the game area. The pointer remains visible
  near the top window controls and screen edges used to reveal the Dock.
- Restored cursor hiding when returning to gameplay from macOS menus, without
  hiding the cursor globally or interfering with quick-menu input.
- Refreshed both library layouts: removed SELECT GAME / PLAYER ONE labels and
  placed the orange launcher mascot and controller on a transparent background
  only in the left header. The corresponding right-header space stays empty.
- The Intel launcher and engine now include the same 2.1.1 fixes and preferences
  as the Apple Silicon build. Both Metal and OpenGL remain available.

## Engine Compatibility And Stability

- Fixed a crash during Airgallet Fighters stage transitions when an optional
  HUD/GO sprite is missing. Sprite queue validation also rejects invalid sprite
  IDs and missing sprite data safely.
- Scoped Hyperduel projectile compatibility behavior to detected Hyperduel
  content, rather than applying it to unrelated games with similar model names.
- Fixed tested Airgallet Fighters player projectiles disappearing before
  reaching the screen edge, without looping their attack animation or changing
  damage values. These compatibility rules identify content, not PAK filenames.

Existing Metal/OpenGL rendering, controller support, quick menu, savestates,
shaders, rewind, custom library folders and CLI launch features are retained.
Game compatibility is not guaranteed for every OpenBOR mod.

## Download And Validation

Choose the download for your Mac:

- Apple Silicon: `OpenBOR-Frontend-Launcher-V2.1.1-20261225-0013-macOS-arm64.zip`.
- Intel (experimental): `OpenBOR-Frontend-Launcher-V2.1.1-20261225-0013-macOS-x86_64.zip`.

Extract the app and replace an older launcher in Applications while it is closed.
User settings and games remain in their existing locations.

The fullscreen cursor fixes, updated graphics and tested game behavior were validated by the user.
Automated checks cover cursor policy, launcher focus, projectile compatibility,
missing sprites and CLI help/launch/custom log directories.

**The Intel build is experimental and may present instability.** Its architecture,
bundled dependencies, signatures, CLI launches, Metal/OpenGL rendering, fullscreen,
quick menu and suspension/resume were checked under Rosetta on Apple Silicon.
Rosetta checks do not replace testing on physical Intel hardware or validate its
GPU behavior, performance or controller hardware. Requires macOS 14 or later.

These updated assets replace the initial 20261224-2254 ARM download within this
same 2.1.1 release. Updated launcher/build sources are available on the main
branch; the original v2.1.1 tag has not been moved.

The app is locally signed, not Apple-notarized. macOS may require explicit
approval to open it. **No games, ROMs, PAKs, user saves or personal runtime logs
are included.** Supply your own legally obtained compatible games.

`SHA256SUMS.txt` and `release-manifest.json` identify the packaged build.
