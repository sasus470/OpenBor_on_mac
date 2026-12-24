# OpenBOR Frontend Launcher 2.1.1

Apple Silicon release based on user-tested build **20261224-2254**.
Requires macOS 14 or later. This is an update from release 2.1.

## Launcher And Fullscreen

- Fixed the library search field taking keyboard focus without being clicked.
- Added a persistent fullscreen cursor visibility setting, translated into
  English, Italian, Spanish and Portuguese.
- Cursor hiding is restricted to the game area. The pointer remains visible
  near the top window controls and screen edges used to reveal the Dock.
- Restored cursor hiding when returning to gameplay from macOS menus, without
  hiding the cursor globally or interfering with quick-menu input.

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

Download `OpenBOR-Frontend-Launcher-V2.1.1-20261224-2254-macOS-arm64.zip`.
Extract the app and replace an older launcher in Applications while it is closed.
User settings and games remain in their existing locations.

The fullscreen cursor fixes and tested game behavior were validated by the user.
Automated checks cover cursor policy, launcher focus, projectile compatibility,
missing sprites and CLI help/launch/custom log directories.

**This release's app download is Apple Silicon only.** The experimental Intel
download remains available in release 2.1, may be unstable and does not include
the new fixes in 2.1.1. No updated Intel binary is included here.

The app is locally signed, not Apple-notarized. macOS may require explicit
approval to open it. **No games, ROMs, PAKs, user saves or personal runtime logs
are included.** Supply your own legally obtained compatible games.

`SHA256SUMS.txt` and `release-manifest.json` identify the packaged build.
