# Build notes

Version 1.4.0 targets Steam Build 27290801. Only four dozer payload files change; the other 32 payload files and 787 unrelated native resources are unchanged.

For an installer rebuild on Windows with .NET Framework 4.x, extract Payload.zip, Sources.zip, ModManifest.json, LIESMICH.txt and Aenderungen.json from the 1.4.0 EXE into src/resources using Assembly.GetManifestResourceStream, without running its entry point. Run src/Build-Setup.ps1. The source ZIP contains the exact generated C# source and detail data. Recompilation is not claimed byte-identical.

src/Build-Dozer-140.py documents the new geometry pipeline. It expects the Windows development checkout and private native fixture under RUNNER_TEMP/Dozer140 via the protected receiver. The native archive and game executable are verified by SHA-256 and are not distributed. The old src/build_update.py and generators document earlier rebases and are not standalone 1.4.0 end-user commands.

The current pipeline starts from the verified public 1.3.2 payload, enlarges the blade around its prior lowest plane, widens track/shoe geometry and physics contact width, updates matching collision/LOD references, regenerates the canonical archive, and runs isolated install/upgrade/restore and UI checks. Personal binding files are preserved. No automatic heading helper is included.

See releases/v1.4.0/validation.json, installer-tests.txt and ui-tests.txt for the checked scope. Native handling, sinking/ruts and multiplayer remain untested. Target archive SHA-256: f60694e46f83401f4a431f94c9dbf0a0d2a85f4e32aa76c9c8ba7d0bd96c3369.
