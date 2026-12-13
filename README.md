# Dirt Town vehicle mods

## New: Cat D11 U native vehicle

An additional D11-inspired crawler with its own original model, 634 kW engine, 106,824 kg mass, 6.34 m U blade, high-drive tracks and rear ripper. **Test release: offline checks passed; in-game testing pending.**

[Download D11 installer](https://github.com/Raicoon/DirtTown-Fahrzeug-Modpack/releases/download/cat-d11-v0.1.0/Cat-D11-0.1.0-Setup.exe) · [D11 release and native ZIP](https://github.com/Raicoon/DirtTown-Fahrzeug-Modpack/releases/tag/cat-d11-v0.1.0) · [D11 details](native/cat-d11/README.md)

Installs one additive native mod folder. No stock archives or global controls are changed. No Workshop upload has been made.

---

## Existing bulldozer-only archive patch (1.4.2)

**Only the bulldozer is modified. Every other vehicle, attachment and dynamite uses the original game data.**

Current installer: **1.4.2** · Dirt Town **Steam Build 27290801**.

[Download the bulldozer-only EXE](https://github.com/Raicoon/DirtTown-Fahrzeug-Modpack/releases/download/v1.4.2/DirtTown-Nur-Bulldozer-1.4.2-Setup.exe) · [Release notes and checksums](https://github.com/Raicoon/DirtTown-Fahrzeug-Modpack/releases/tag/v1.4.2)

## Bulldozer
- **1,050 kW** engine.
- **5.60 m blade width and 2.00 m configured height**. The blade working geometry is 20% smaller along each axis than in 1.4.1; the lower cutting-edge plane is retained.
- Existing wider tracks and contact width, unchanged mass, hydraulics, steering and 1,620 kN maximum pull.

Actual pushing performance, sinking and rut depth still need an in-game check.

## Everything else is stock
The dump truck, large wheel loader, excavator, all other buckets/attachments, rock claw and dynamite remain standard for this build. Only five dozer files are installed; the other **818 archive resources** match the verified Steam original.

Existing dozer-only and recognized complete-pack users can run this installer directly. It reconstructs the verified native base before applying the dozer payload. Old complete-pack releases remain historical and include other upgrades.

## Install
1. Save and fully close Dirt Town.
2. Run the EXE linked above.
3. Check the detected folder and click **Nur Bulldozer installieren**.
4. Use this same package version on both multiplayer PCs.

Personal saves and keyboard/mouse/controller bindings are preserved. No additional mod loader or Python installation is needed for this installer. No automatic heading helper is included.

## Restore
Use **Original wiederherstellen** in this same installer to restore the complete original archive for Build 27290801, including the bulldozer.

## Validation
Automated checks cover blade dimensions and cutting-edge height, unchanged other model geometry/settings, all 818 native resources, installation, actual update from 1.4.1, repeat operations, exact original restoration and failure guards. The German detail views, search filters and export text are checked. Validation records and source are attached to the release.

In-game handling, soil/rut behavior and two-PC multiplayer remain untested. Original game archives/executables and private saves are not distributed.

This is an unofficial community mod.
