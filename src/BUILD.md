# Build notes — Bulldozer only 1.4.2

Targets Steam Build 27290801. Only five dozer payload files are active; all other 818 archive resources match native data.

The new pipeline src/Build-Dozer-Only-142.py starts from the verified 1.4.1 payload. It scales only the three blade working-geometry nodes and their vertices by 0.8 around the previous lower cutting-edge plane. It updates the matching collision hulls, working profile, recovery points, thickness and coarse-mesh reference, and sets drive.power to 1050000 W. Non-blade model nodes and vertices, all normals, topology/material/paint data, track/rad parameters, masses, hydraulics, maximum pull and the animation rig remain unchanged.

For an installer rebuild on Windows with .NET Framework 4.x, extract Payload.zip, Sources.zip, ModManifest.json, LIESMICH.txt and Aenderungen.json from the 1.4.2 EXE into src/resources using Assembly.GetManifestResourceStream without running the entry point, then run src/Build-Setup.ps1. The source ZIP contains the generated C# source and detail data; byte-identical recompilation is not claimed.

The protected generation pipeline expects the development checkout and private native fixture under RUNNER_TEMP/Dozer142. It uses archive.py, asset_helpers.py, generators/excavator.py for mesh-layout/quaternion utilities, and the historical Build-Dozer-140.py for TOML comparison. Those sources remain in this repository; their standalone historical commands are not active end-user mods. Original game archives/executables and private saves are not distributed.

Installation reconstructs the verified native base before applying the dozer payload. The current manifest is tk-dozer-only with an explicit five-file allow-list and known-build checks. Exact original restoration is retained.

Geometry/configuration checks, all 818 native resources, actual 1.4.1-to-1.4.2 upgrade, install/repeat/restore, guards and UI checks passed on isolated copies. In-game handling, soil/ruts and multiplayer remain untested.

Target archive SHA-256: 7bdbbe1a3911413926eb93e2a3caf0bfe6b6fbe626b940e2b80c249a581a2f65.
