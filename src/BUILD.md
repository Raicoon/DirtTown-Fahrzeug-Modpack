# Build notes — Bulldozer only 1.4.1

Targets Dirt Town Steam Build 27290801. The active payload is exactly five dozer files, byte-identical to their 1.4.0 versions. All 818 other archive resources use the verified native bytes, including every other vehicle and dynamite.

For a C# installer rebuild on Windows with .NET Framework 4.x, extract Payload.zip, Sources.zip, ModManifest.json, LIESMICH.txt and Aenderungen.json from the 1.4.1 EXE into src/resources using Assembly.GetManifestResourceStream without running the entry point, then run src/Build-Setup.ps1. The source ZIP contains the generated C# source and detail data; byte-identical recompilation is not claimed.

src/Build-Dozer-Only-141.py documents the new protected Windows build pipeline. It expects the development checkout and private native fixture under RUNNER_TEMP/OnlyDozer141. It imports the earlier Build-Dozer-140.py for its TOML comparison utility, alongside archive.py and asset_helpers.py; those remain in this repository. Historical generation scripts are not active end-user mods. Native original archives/executables and private saves are not distributed.

The installer reconstructs the native prefix from a recognized original/complete-pack archive before applying the five-file dozer payload. It uses the existing build-specific native backup, validates all hashes, and can restore the exact original. The embedded manifest is tk-dozer-only, with an explicit five-file allow-list. Personal saves and bindings are preserved.

Readback, actual full-pack-to-dozer-only conversion, install/repeat/restore, guards, UI filters and UTF-8 labels passed isolated checks. Native driving, sinking and two-PC multiplayer remain untested. Target archive SHA-256: 21677fcb201f9910d9745dc646c55968769336fc90cc440fb1262c60fe13805d.
