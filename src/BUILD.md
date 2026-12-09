# Build notes

The release installer contains the modified resource payload and its own source archive as .NET manifest resources. No full game archive or private saves are stored in this repository.

To rebuild the C# installer on Windows with .NET Framework 4.x, extract `Payload.zip` and `Sources.zip` from the official 1.2.1 release EXE into `src/resources` (using .NET `Assembly.GetManifestResourceStream`). The manifest and German instructions are already included in this repository. Then run `src/Build-Setup.ps1`. The result is placed in `dist`. Extraction only reads the assembly resources; do not invoke its entry point to extract them.

The Python files document the archive and geometry conversion. `build_update.py` is the development rebase pipeline. It needs locally owned original game files for both supported development snapshots, plus the archived 1.0.0 mod archive. Those game archives are deliberately not distributed. Its development input/output paths must be adapted to a local workspace before use. The three historical geometry modules are called for their transformation functions; their old standalone `main` entry points are not the current build pipeline.

Automated validation was run on isolated copies, as described in `releases/v1.2.1`. In-game behavior and two-PC multiplayer remain untested for this build. No claim of a byte-identical rebuild is made.

Version 1.2.1 deliberately includes no input-preset/reset code. The payload matches the current 1.2.0 vehicle archive. Installation and restoration must preserve local input settings.
