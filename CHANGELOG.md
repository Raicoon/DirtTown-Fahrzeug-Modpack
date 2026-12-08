# Changelog

## Compatibility recheck — 2026-12-08

- Rechecked the installed full-game Build **27184849** and its exact original EXE/archive hashes against package **1.1.0**.
- Rechecked the local installer SHA-256 against the published GitHub asset. The binary is unchanged; no new package version was required.
- Added a direct EXE download and instructions for reinstalling after Steam verification or repair restores the original game archive.
- No balance, geometry or gameplay changes in this documentation update. Existing pre-release testing limitations still apply.

## Dirt Town Vehicle Upgrade Pack 1.1.0

Compatibility update for **Steam Build 27184849**. All previously included vehicle, attachment and dynamite upgrades are included in this single installer.

### Updated for the new game build

- Rebuilt the upgraded bulldozer, excavator and dump truck from the updated native vehicle models. Preserved the new model topology, materials, paint data and node relationships.
- Preserved the game's new vehicle lighting, illuminated instruments and dump-truck indicator configuration. Light positions follow the enlarged bulldozer and widened dump-truck chassis.
- Kept the new dump-truck roll-spring settings, updated large-loader rear collision geometry and light positions, and revised excavator wiper sweep.
- Kept the new loose-rock scooping settings and the updated dynamite configuration schema. The four explosion/crater/soil radii remain **50% above this build's original values**.
- Preserved all **732 archive resources outside the 35 modded resources**, including all 15 resources added by this game update.

### Included upgrades

- **Bulldozer:** enlarged vehicle, 5.10 m × 2.00 m blade, 450 kW engine power, 900 kN tractive force and stronger hydraulics.
- **Dump truck:** 25% larger bed geometry, 225 kW engine power, increased pulling force, wider track and revised chassis settings.
- **Large wheel loader:** 25% more engine power, approximately 26% larger standard bucket geometry, stronger hydraulics, wider track and additional rear weight.
- **Excavator:** 25% more engine and pump power, 15% wider tracks, lower configured center-of-mass positions and stronger hydraulics.
- **Excavator standard, grading and rock buckets; wheel-loader grading and rock buckets:** approximately 26% larger working/loading geometry, with matching original mounting interfaces.
- **Rock claw:** 20% larger moving working assembly, including matching joints and hydraulic cylinder geometry.
- **Dynamite:** blast radius 2 → 3 m; related crater and soil radii also increased by 50%.

### Installer and restoration

- Requires the updated **Steam Build 27184849** with its original archive. Previous game builds and unknown modified archives are rejected.
- Uses a separate backup for this build: `TK-Komplettpaket-Backup-27184849/data.original.pack`. Older backups are preserved.
- **“Original wiederherstellen”** restores this build's exact original archive. It can reconstruct the verified original even if this build's backup is missing.
- Blocks installation while Steam reports an unfinished update and checks the game EXE again before replacing the archive.
- Personal saves and control bindings are preserved. No extra mod loader or Python installation is required.

### Updating from 1.0.0

1. Save your progress and close Dirt Town.
2. Finish the Steam update. If an old mod archive remains or Steam reports an error, use **Properties → Installed Files → Verify integrity of game files** and let it finish.
3. Download **DirtTown-Komplettpaket-Setup.exe** from this release.
4. Open it, check the game folder, and click **“Alles installieren / aktualisieren”**.
5. Restart Dirt Town. Both multiplayer players must install **1.1.0**; the host does not automatically transfer it.

The installer interface is in German. `SHA256SUMS.txt` contains the installer checksum.

### Validation and known limits

Archive readback, native mesh/topology checks, preservation of unmodified resources, installation, exact backup/restoration, repeated operations, build checks, pending-update protection and relevant failure paths were tested on isolated copies.

**This is a pre-release:** in-game driving, loading, rollover, attachment, blasting and two-PC multiplayer tests have not been performed for this build. Bucket capacity figures describe geometric volume, not measured payload mass. Revised stability settings do not prevent tipping. No game installation, private saves or personal control bindings are included in the download.
