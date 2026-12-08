# Dirt Town Vehicle Upgrade Pack

An unofficial vehicle, attachment and dynamite upgrade pack, bundled into one Windows installer.

**Current package: 1.1.0 · Supported game: Steam Build 27184849 · Pre-release**

## Download

[Download version 1.1.0](https://github.com/Raicoon/DirtTown-Fahrzeug-Modpack/releases/tag/v1.1.0)

Download **DirtTown-Komplettpaket-Setup.exe** from the release assets. The single installer contains the complete package. Previous individual installers are not required. The installer interface is in German.

## Compatibility check — 2026-12-08

The full-game installation checked on December 8 still uses **Steam Build 27184849**. Its original game EXE and archive match the exact build supported by **Vehicle Upgrade Pack 1.1.0**. The released installer checksum was rechecked against the published GitHub asset; no binary changes or new package version were needed.

**Steam's file verification can restore `data.pack` to its original state and remove these archive-based mods.** If the upgrades disappear after verification or a repair download, finish Steam's operation, close the game, and run the 1.1.0 installer again using **“Alles installieren / aktualisieren”**. Both multiplayer players should reinstall the same package version when necessary.

[Download the installer directly](https://github.com/Raicoon/DirtTown-Fahrzeug-Modpack/releases/download/v1.1.0/DirtTown-Komplettpaket-Setup.exe)

Other game builds are still rejected by the installer's checks. This compatibility check does not add in-game or two-PC multiplayer testing.

## Included upgrades

| Vehicle or tool | Changes |
|---|---|
| Bulldozer | Enlarged vehicle, 5.10 m × 2.00 m blade, 450 kW engine power, 900 kN tractive force and stronger hydraulics |
| Dump truck | 25% larger bed geometry, 225 kW engine power, wider track and revised chassis settings |
| Large wheel loader | 25% more engine power, approximately 26% larger standard bucket geometry, stronger hydraulics and revised stability settings |
| Excavator | 25% more engine and pump power, 15% wider tracks, lower configured center-of-mass positions and stronger hydraulics |
| Excavator standard, grading and rock buckets | Approximately 26% larger working/loading geometry |
| Wheel-loader grading and rock buckets | Approximately 26% larger working/loading geometry |
| Rock claw | 20% larger moving working assembly, including matching joints and hydraulic cylinder geometry |
| Dynamite | 50% larger blast radius: 2 → 3 m, with related crater and soil radii increased accordingly |

## What changed in 1.1.0

Rebased all upgrades onto the new game build, including the updated bulldozer, excavator and dump-truck models. Retains the game's new lighting/instrument configuration, dump-truck roll springs, large-loader rear collision geometry, excavator wiper settings and loose-rock scooping configuration.

All 732 resources outside the 35 modded resources are preserved, including all 15 resources added by this game update. [Read the full patch notes](CHANGELOG.md).

## Installation or update from 1.0.0

1. Save your progress and completely close Dirt Town.
2. Finish the Steam update to **Build 27184849**. If an older mod archive remains, use **Properties → Installed Files → Verify integrity of game files** and let it finish first.
3. Run **DirtTown-Komplettpaket-Setup.exe** from release 1.1.0.
4. Check the detected game folder and click **“Alles installieren / aktualisieren”** — Install all / update.
5. Restart Dirt Town.

The installer checks the exact game EXE and archive. Other game builds, unknown modified archives and unfinished Steam updates are rejected. No additional mod loader or Python installation is required. The EXE contains the payload and own installer/generator source code; it does not contain a complete game archive.

## Multiplayer

Both players must use the same game build and install package **1.1.0**, then restart the game. The package is not automatically transferred when joining the host.

## Backup and original restoration

The installer backs up this build's original archive and existing local saves under **TK-Komplettpaket-Backup-27184849** in the game folder. Backups from earlier game builds are kept separately.

**“Original wiederherstellen”** restores the exact original archive for Build 27184849, including when its backup is missing. Personal saves and control bindings are retained. Saved changes to the game world are not undone.

## Testing status

Archive readback, geometry/topology checks, preservation of unmodified resources, installation, exact backup/restoration, repeated operations, pending-update protection, game-build checks and relevant failure paths were tested on isolated copies.

**Pre-release:** in-game driving, loading, rollover, attachment, blasting and two-PC multiplayer tests have not been performed for this build. Bucket capacity figures describe geometric volume, not measured payload mass. Revised stability settings do not prevent tipping.

## Disclaimer

This is an unofficial community modification, not an official update from the Dirt Town developers. The download contains no private saves or personal control bindings.
