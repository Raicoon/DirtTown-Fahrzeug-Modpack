# Build notes

Installer **1.3.2**, unchanged vehicle data **1.3.1**, targets Dirt Town Steam Build **27290801** (0.2.0 5c25db8fe242).

## Rebuild the Windows installer

Use a Windows machine with .NET Framework 4.x. The exact C# source is in this repository and the release source ZIP. Extract all five embedded resources from the 1.3.2 EXE into `src/resources` using `Assembly.GetManifestResourceStream`:

- `Payload.zip`
- `Sources.zip`
- `ModManifest.json`
- `LIESMICH.txt`
- `Aenderungen.json`

Do not execute the installer entry point just to read resources. Run `src/Build-Setup.ps1`; its default output is `dist/DirtTown-Komplettpaket-1.3.2-Setup.exe`. The current build script explicitly selects UTF-8 for source compilation. This UI rebuild does not require the original game archive.

`Aenderungen.json` holds the overview, 101 explained before/after rows, 1,604 complete TOML differences, history and checks. It is generated from the public 1.3.1 payload and already published native technical configuration records. The generator and fixed Windows workflow used for this release are retained on the `codex/detailed-installer` branch at build commit `70a3c449f62a66330449353343693646e275934d`; `development/Build-Details-132.py` is also in the release source ZIP. That generator expects the development checkout layout, including the preserved 1.3.1 source for its core comparison; it is not the standalone end-user installer.

## Verification and version separation

`--ui-check <log-file>` checks categories, grids, search filters, export text and control layout. `--preview <png>` and `--preview-details <png>` render the interface on an isolated runner. These checks do not install the package.

Installer 1.3.2 embeds byte-identical `Payload.zip` and `ModManifest.json` from 1.3.1. The manifest's vehicle data version intentionally remains 1.3.1; the EXE assembly/interface version is 1.3.2. The install/restore Core class is source-identical. Target modified archive SHA-256: `7a14e458ba2c1a69ffa6c0796419840e1fb8aaac59ca562b6f0b01683e0f502d`.

The UI checks and resource/core identity checks passed for 1.3.2. Installation, real 1.3.0-to-1.3.1 upgrade, repeated operations and exact restoration previously passed for the unchanged vehicle/core version. They were not rerun without the private game fixture in this interface-only build. No claim of byte-identical recompilation or tested in-game handling is made.

## Vehicle generation history

The previous geometry rebase pipeline is `src/build_update.py`. It expects a privately supplied native archive and game executable and preserves the updated native topology, tiltrotator/coupler, control tables and hauler rig. The 1.3.1 hauler correction is documented by `src/Fix-Hauler-131.py`; it changes four hauler resources while keeping the other 32 payload resources identical to 1.3.0. Use the current embedded payload for an installer-only rebuild.

Full original game archives/executables and private saves are not distributed. The package replaces 36 resources and preserves the other 787 entries. Live unloading, driving, loading, rollover, blasting and two-PC multiplayer checks remain pending. No automatic heading helper or personal input preset/reset code is included.
