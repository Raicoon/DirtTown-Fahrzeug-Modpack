# Rebuild the native D11

Build on a separate machine. Python 3.11 is used by the hosted workflow.

    pip install bpy==4.3.0 numpy Pillow
    python native/cat-d11/generate.py

Copy mod.toml, d_eleven.toml and d_eleven.luau from this source directory to out/raicoon_cat_d11/. Run:

    python native/cat-d11/render.py

Download tools/dt_check.py from veilednet/DirtTownModLoader commit
2d7177968963f742551bfb943e6dd79d0b20b256 into out/dt_check.py, then run:

    python native/cat-d11/validate.py
    python native/cat-d11/package.py

The checker is an external community tool, not Caterpillar or the game's official parser. Its license and documentation remain at:
https://github.com/veilednet/DirtTownModLoader

The native mesh writer is an original implementation of the documented DIGM2 layout. Blender renders the shipped .mesh itself and exports the corresponding .blend and .glb. The model was not converted from somebody else's D11.

On Windows the .NET Framework C# compiler builds Installer.cs with references to System.Windows.Forms, System.Drawing, System.IO.Compression and System.IO.Compression.FileSystem, embedding out/payload.zip as payload.zip and out/payload.sha256 as payload.sha256. Run the compiled executable with --self-test in an isolated hosted environment before distribution.

The GitHub development branch codex/cat-d11-native contains the hosted build workflow. It runs generation, real-mesh rendering, validation, Windows installer compilation, isolated installation/replacement/rollback/removal tests and a UI render. Release checksums and reports are attached to the GitHub release.

A successful offline build is not a successful live game test. Confirm native format acceptance, driving, digging, motion and multiplayer in Dirt Town before promoting beyond a test release.
