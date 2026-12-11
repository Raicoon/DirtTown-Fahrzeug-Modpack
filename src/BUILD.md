# Build notes

Version 1.3.1 targets Steam Build 27290801 (0.2.0 5c25db8fe242). Original archive and EXE checksums are recorded in the release manifest. The installer refuses other executables and unknown archives.

To rebuild the C# installer on Windows with .NET Framework 4.x, extract the embedded Payload.zip and Sources.zip from the 1.3.1 release EXE into src/resources using Assembly.GetManifestResourceStream. Do not execute the installer entry point just to read resources. The current manifest and German instructions are in this repository. Run src/Build-Setup.ps1; its output is dist/DirtTown-Komplettpaket-1.3.1-Setup.exe. The separate release source ZIP contains the exact generated Setup.cs and InstallerTests.cs used in the remote build. Its historical Build-Setup.ps1 can also be used with an explicit -Output path.

The geometry rebase pipeline is src/build_update.py. It is the Windows CI development pipeline, not a one-click end-user installer. It expects GITHUB_WORKSPACE to point at a source checkout, RUNNER_TEMP/DirtTownUpdate/game to contain the privately supplied original data.pack and dirttown.exe, and RUNNER_TEMP/DirtTownUpdate/previous to contain the extracted 1.2.3 payload and manifest. These full original game files are not distributed. The earlier geometry modules are called for their transformation functions; their historical standalone main entry points are not the current pipeline.

The current upgrade is regenerated from the new native models. It retains the new excavator tiltrotator/coupler, adds a matching widened hauler animation rig, and preserves native control tables. The mod replaces 36 resources; the other 787 entries remain byte-identical.

Automated checks run on isolated copies, including repeated installation, exact original restoration, backups, update/lock/concurrency guards, and model/collision/coarse references. Native driving, loading, rollover, blasting and two-PC multiplayer tests have not been performed. No claim of a byte-identical recompilation or tested in-game handling is made.

This release contains no automatic heading helper and no personal input preset/reset code.

The 1.3.1 correction source is Fix-Hauler-131.py. It reuses the 1.3.0 payload unchanged except for four hauler resources. The former build_update.py documents the earlier 1.3.0 rebase and is historical; use the current embedded payload for a C# installer rebuild.
