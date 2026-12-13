# Changelog

## 1.4.2 — Smaller blade and 1050 kW

Bulldozer-only **1.4.2** reduces the blade size and sets the engine to **1,050 kW** for Dirt Town Steam Build **27290801**.

### Changes from 1.4.1
- Engine power: **810 → 1,050 kW**.
- Blade working geometry scaled to **80% in width, height and depth**: working width **7.00 → 5.60 m**, configured height **2.50 → 2.00 m**, thickness **0.108 → 0.0864 m**.
- Scaled around the previous lower cutting-edge plane so the lowest model edge keeps its height.
- Updated the working profile, collision hulls, recovery eyes and coarse-mesh reference together.

The wider tracks, track contact width, body/blade masses, hydraulics, steering, terrain settings and **1,620 kN maximum pull** remain unchanged. The animation rig is unchanged. Personal bindings and saves are preserved; no automatic heading helper is included.

### Package scope
This remains **bulldozer only**. All **818 resources outside the five-file dozer payload** match the native game, including all other vehicles, attachments and dynamite. Recognized earlier dozer-only and complete packs for this Steam build are accepted. Installation reconstructs the verified native base before applying only the dozer payload.

### Install
Save and close Dirt Town. Run **DirtTown-Nur-Bulldozer-1.4.2-Setup.exe**, check the folder and click **Nur Bulldozer installieren**. Both multiplayer players should use this version. The exact-original restoration option is retained.

### Validation
The build checks 0.8 scale along all three blade axes, 5.60 m model width, preserved lower cutting-edge height, unchanged non-blade nodes/vertices, normals, topology and material/paint mappings. Configuration checks cover 1,050 kW and unchanged tracks, masses, hydraulics, maximum pull and animation rig. Archive readback compares all 818 other resources with the native build.

Isolated tests cover original installation, actual **dozer-only 1.4.1 → dozer-only 1.4.2** upgrade, repeated operations, exact original restoration, failure guards, UI search filters and export text.

In-game pushing performance, sinking/rut depth, handling and two-PC multiplayer remain untested. Wider tracks do not disable terrain deformation.


## 1.4.1 — Only the bulldozer; everything else stock

**This is the requested bulldozer-only package. Everything else in the game archive is restored to the Steam original.**

For Dirt Town **Steam Build 27290801**, installer **1.4.1** keeps the upgraded bulldozer from 1.4.0 and removes the other upgrades from the active package.

### Active bulldozer upgrade
- 810 kW engine and 1,620 kN configured maximum pull.
- 7.00 m wide blade, configured height 2.50 m.
- 30% wider tracks than the earlier package through 1.3.2, with matching geometry/contact width and unchanged mass.
- The five bulldozer resource files are byte-identical to their 1.4.0 versions. No further bulldozer tuning is added here.

### Everything else is standard
The dump truck, wheel loader, excavator, all other buckets/attachments, rock claw and dynamite use their original Build 27290801 data.

The installer reconstructs the verified native archive first, then installs **only five bulldozer files**. All **818 other archive resources** match the native game. This also removes the old non-bulldozer upgrades when converting an existing complete-pack installation.

### Install
1. Save and completely close Dirt Town.
2. Run **DirtTown-Nur-Bulldozer-1.4.1-Setup.exe**.
3. Check the game folder, then click **Nur Bulldozer installieren**.
4. Use this same version on both multiplayer PCs.

Recognized complete-pack archives through 1.4.0 and the verified original of this build are accepted. You do not need to manually restore the original first. The exact-original restoration option is retained; using it also restores the bulldozer to stock. Personal saves and bindings are preserved. No automatic heading helper is included.

### Validation
Native readback checks cover all 818 resources outside the five-file dozer payload, including every other vehicle and dynamite. Isolated tests cover installation, actual **complete pack 1.4.0 → dozer-only 1.4.1** conversion, repeated operations, exact original restoration and failure guards. The detailed German interface, search filters, UTF-8 labels and export text are checked.

Actual sinking/rut depth, pushing performance, steering under load and two-PC multiplayer remain untested inside the game. Wider tracks are intended to reduce ground pressure; this release does not disable terrain deformation.


## 1.4.0 — Bulldozer power, blade and tracks

Vehicle Upgrade Pack **1.4.0** changes only the bulldozer in the existing complete pack, for Dirt Town Steam Build **27290801**.

### Bulldozer changes compared with 1.3.1 / installer 1.3.2
- Engine power: **450 → 810 kW (+80%)**.
- Configured maximum pulling/pushing force: **900 → 1,620 kN (+80%)**. Actual pushing depends on traction and ground conditions.
- Blade working width: **5.10 → 7.00 m**.
- Blade configured height: **2.00 → 2.50 m**. The model grows upward around its previous lowest cutting-edge plane.
- Updated the rendered blade, collision hulls, working profile, recovery eyes and coarse-mesh reference together.
- Track/contact width: **0.9072 → 1.17936 m (+30%)**, with matching shoe/wheel geometry. Track centers move outward by half the extra width so the previous inner contact edge is retained.
- Existing body, blade and frame masses are retained. The increased contact width gives approximately **23.1% lower nominal static ground pressure** at the same weight. This is a geometric estimate, not a measured reduction in rut depth.
- Existing full **24° blade angle**, steering, hydraulics, terrain compaction/shear constants and personal bindings remain unchanged. No automatic heading helper is included.

### Other vehicles
All **32 other payload resources**, including the dozer animation rig, are byte-identical to the previous complete pack. The hauler unloading correction, wheel-loader upgrades, excavator/tools and dynamite remain included.

### Installation
1. Save and completely close Dirt Town.
2. Run **DirtTown-Komplettpaket-1.4.0-Setup.exe**.
3. Check the detected folder and choose **Alles installieren / aktualisieren**.
4. Both multiplayer players should install this vehicle-data version.

The installer accepts this build's verified Steam original and the known 1.3.0 / 1.3.1 vehicle archives (installer 1.3.2 uses 1.3.1 vehicle data). Exact-original restoration remains included. The detailed German overview, searches and TXT export now show the 1.4.0 values.

### Validation and test status
Automated checks cover blade width, preserved model cutting-edge height, track-width geometry, unchanged unrelated vertices/topology/materials, mesh/collision/coarse references, preservation of the other 32 payload files and all 787 unrelated native resources. Installation, real upgrade from 1.3.1 / installer 1.3.2, repeated operations, exact original restoration, failure guards and the UI checks are run on isolated copies.

**Pre-release:** actual sinking, rut depth, road damage, pushing performance, steering under load and two-PC multiplayer have not been tested inside the game. Wider tracks are intended to reduce ground pressure; this release does not disable terrain deformation.


## Compatibility recheck — 2026-12-13

- Queried current branch metadata directly from Valve with SteamCMD on an isolated GitHub Windows runner.
- The normal Steam branch remains Build **27290801**. Installer **1.3.2**, containing vehicle data **1.3.1**, already targets that build.
- Downloaded the published EXE and verified its SHA-256 and size against the release. The existing download is intact.
- No new executable, vehicle tuning, geometry, controls or gameplay changes were required. Existing in-game validation limits remain unchanged.
- The newer staging2 test branch is Build 27345207 and is outside this package's verified build scope.

[Verification record](releases/v1.3.2/compatibility-check-2026-12-13.json)

## 1.3.2 — Detailed installer

Installer 1.3.2 makes every included vehicle upgrade readable directly in the EXE. The vehicle payload remains **1.3.1**, for **Dirt Town Steam Build 27290801 (0.2.0 5c25db8fe242)**.

### Detailed information inside the installer
- Four tabs: overview, vehicle details, complete configuration comparison, and version history/checks.
- 101 explained entries across the bulldozer, hauler, large wheel loader, excavator, buckets, rock claw, dynamite and compatibility sections.
- Original and upgraded values side by side, with units and explanations of power, forces, dimensions, hydraulics, masses and stability parameters.
- A searchable technical comparison containing 1,604 changed TOML configuration entries. Select a row to read its full values, including long geometry arrays.
- A German text overview that can be saved using **Übersicht als TXT speichern**.
- Details are available immediately when opening the EXE, before installation.

### Vehicle data and compatibility
This release changes the installer interface and documentation only. Its embedded vehicle payload and installation manifest are byte-identical to 1.3.1; the installation and original-restoration core is unchanged. No new vehicle handling changes, personal input bindings or automatic bulldozer heading helper are included.

The 1.3.1 hauler correction remains included: original bed length/tailgate positions and 25% extra nominal volume through width. Actual complete unloading has not yet been confirmed in-game.

If you already installed 1.3.1, you can open this EXE to read the new information without reinstalling. The two installers use the same vehicle data for multiplayer. New installations use **Alles installieren / aktualisieren**; close the game before installing or restoring.

### Validation
The new WinForms interface, category data, search filters, complete technical comparison and export text passed automated checks on an isolated Windows runner. Preview screenshots are attached. Vehicle payload, manifest and install/restore core identity were verified against 1.3.1.

The installation, 1.3.0 upgrade and exact restoration checks previously passed for the unchanged 1.3.1 vehicle/core version. They were not rerun for this interface-only release. Live unloading, handling, rollover, blasting and two-PC multiplayer tests remain pending. Geometric volume is not measured payload mass; stability tuning does not guarantee rollover prevention.

### Download
Use **DirtTown-Komplettpaket-1.3.2-Setup.exe** below. No separate mod loader or Python installation is needed. The installer interface and detailed descriptions are in German.


## 1.3.1 — Hauler unloading geometry

Vehicle Upgrade Pack 1.3.1 changes only the dump truck's bed geometry, for Steam Build 27290801.

### Hauler unloading correction
- Removes the previous approximately 11.6% increase in bed length.
- Restores the factory longitudinal positions of the bed, rear opening, tailgate and hoist geometry.
- Keeps approximately 25% more nominal bed volume by using a 25% wider bed with the original length and height.
- Rebuilds the matching mesh, collision hulls, coarse-mesh reference and load dimensions together.
- Keeps the truck's existing power, pulling force, wider chassis and stability tuning.
- All 32 other payload resources remain byte-identical to version 1.3.0. No automatic heading helper or input-binding changes are included.

This targets the geometry changes as a possible cause of rocks remaining in the raised bed. A successful in-game unloading test has not yet been performed, so complete discharge is not confirmed.

### Install
Save and completely close Dirt Town. Run DirtTown-Komplettpaket-1.3.1-Setup.exe and click "Alles installieren / aktualisieren". Supports the verified Steam original and the installed 1.3.0 vehicle pack on Build 27290801. Both multiplayer players should install the same package version.

The installer retains the exact-original restore option for this Steam build. Automated checks cover the factory longitudinal geometry, mesh/collision consistency, archive integrity, installation, actual 1.3.0-to-1.3.1 upgrade and exact restoration. Live unloading and two-PC multiplayer tests remain pending.


## 1.3.0 — Build 27290801

Vehicle Upgrade Pack 1.3.0 updates the complete vehicle and attachment package for Dirt Town Steam Build 27290801 (game build 0.2.0 5c25db8fe242).

### Compatibility update
- Rebuilt all upgraded models from the current game files, including the revised excavator and detachable tiltrotator.
- Kept the new native tiltrotator, coupler, hydraulic relief, driver-pose, exhaust and keyboard-control changes.
- Updated the hauler's new animation rig to match its widened bogie mounts.
- Preserved all 823 resource entries; 36 mod resources are replaced and the other 787 remain byte-identical.
- Uses a separate backup for Build 27290801. Previous-build archives and executables are rejected.

### Included upgrades
- Bulldozer: larger vehicle, 5.10 m wide × 2.00 m high blade, 450 kW engine and 900 kN tractive force; existing hydraulic and track-grip tuning retained. Full 24° blade angle retained.
- Dump truck: approximately 25% larger bed geometry, 225 kW engine, 210 kN tractive force, wider stance and existing chassis/stability tuning.
- Large wheel loader: 25% more engine power, stronger hydraulics, larger standard bucket, wider stance and rear ballast. The previously added 65° upper arm limit remains included.
- Excavator: 25% more engine and pump power, stronger hydraulics, wider tracks, lower configured center of mass and the existing slower boom response.
- Excavator standard, grading and rock buckets, and wheel-loader grading and rock buckets: approximately 26% more geometric volume, with mounting geometry retained.
- Rock claw: 20% larger moving assembly with matching joints and cylinders.
- Dynamite: the four blast/soil radii remain 50% larger; blast radius is 3 m.

### Installation
1. Finish the Steam update, save your game and completely close Dirt Town.
2. Run DirtTown-Komplettpaket-1.3.0-Setup.exe.
3. Check the detected game folder and click "Alles installieren / aktualisieren".
4. Restart the game. Both multiplayer players need the same game and package version.

The installer includes an exact-original restore option for this build. If the current archive is rejected, verify the game's files through Steam before installing.

No automatic heading/straight-line helper is included. This package does not change personal keyboard, mouse or controller bindings.

### Validation
Archive readback, preservation of untouched resources, native mesh topology/materials/paint/node relationships, collision and coarse-mesh references, installer guards, repeated installation, and exact original restoration were checked remotely on isolated copies.

In-game driving, loading, rollover, blasting and two-PC multiplayer tests have not been performed for this build. Bucket volume figures describe geometry, not measured payload mass; stability tuning does not guarantee that a vehicle cannot tip over.


## Dirt Town Vehicle Upgrade Pack 1.2.1

**Vehicle package only. Your existing keyboard, mouse, controller and joystick bindings are preserved.** No control preset, binding reset tool or personal configuration is included.

For **Steam Build 27184849**. This is a package update for the same supported game build, not a claim of support for a newer Steam build.

### Changes since public release 1.1.0

- Includes the current complete set of 35 modified vehicle, attachment and dynamite resources.
- Retains the latest excavator hydraulic tuning: 20% slower maximum main-boom movement, with a gentler hydraulic ramp-up (0.15 to 0.25 seconds). Engine power, pump power, digging forces and larger attachments are retained.
- Updates directly from the original archive or package 1.1.0. An existing 1.2.0 vehicle archive is already current and is retained.
- The installer contains only vehicle installation and exact original-archive restoration. It does not write input bindings, mouse sensitivity, camera settings or keyboard layout presets. It also does not undo a control preset you installed separately.

### Complete included upgrades

- **Bulldozer:** enlarged vehicle, 5.10 m wide by 2.00 m high blade, 450 kW engine power, 900 kN tractive force and stronger hydraulics.
- **Dump truck:** 25% larger bed geometry, 225 kW engine power, increased pulling force, wider track and revised chassis settings.
- **Large wheel loader:** 25% more engine power, approximately 26% larger standard bucket geometry, stronger hydraulics, wider track and additional rear weight.
- **Excavator:** 25% more engine and pump power, 15% wider tracks, lower configured center-of-mass positions, stronger hydraulics and the updated boom response described above.
- **Excavator standard, grading and rock buckets; wheel-loader grading and rock buckets:** approximately 26% larger working/loading geometry, with original mounting interfaces retained.
- **Rock claw:** 20% larger moving working assembly, including matching joints and hydraulic cylinder geometry.
- **Dynamite:** 50% larger blast radius (2 to 3 metres), with associated crater and soil radii increased by 50%.

### Installation and multiplayer

1. Save your progress and completely close Dirt Town.
2. Finish any pending Steam update. For an older game build or an unrecognised archive, verify the game files in Steam first.
3. Download and run **DirtTown-Komplettpaket-1.2.1-Setup.exe** from this release.
4. Check the game folder, then click **"Alles installieren / aktualisieren"** (Install all / update).
5. Restart the game. Install this package on both multiplayer PCs; it is not automatically transferred by the host.

All upgrades are in this one installer. No additional mod loader or Python installation is needed. The installer interface is in German.

### Backup and validation

Uses the existing build-specific original-archive backup in `TK-Komplettpaket-Backup-27184849`. Exact restoration of this build's original archive is included, including verified reconstruction if the backup is missing. Previous-build backups are preserved. Saves and input settings are not reset.

Installation, upgrade from 1.1.0, repeated operations, exact original restoration, pending-update/build checks and relevant failure paths were tested on isolated copies. Local input bindings remained byte-identical. All 732 resources outside the 35 modified resources are preserved, including the native input/layout files.

**Pre-release:** in-game driving, loading, rollover, attachment, blasting and two-PC multiplayer tests have not been performed for this package. Bucket volume figures describe geometry, not measured payload mass. Revised stability settings do not prevent tipping.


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

