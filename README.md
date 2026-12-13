# Dirt Town Vehicle Upgrade Pack

Vehicle and attachment upgrades for Dirt Town, packaged in a Windows installer.

**Current installer: 1.3.2 · Vehicle data: 1.3.1 · Steam Build 27290801 (0.2.0 5c25db8fe242).**

[Download the installer](https://github.com/Raicoon/DirtTown-Fahrzeug-Modpack/releases/download/v1.3.2/DirtTown-Komplettpaket-1.3.2-Setup.exe) · [Release notes and checksums](https://github.com/Raicoon/DirtTown-Fahrzeug-Modpack/releases/tag/v1.3.2)

**Compatibility rechecked on 13 December 2026:** live Valve Steam metadata still lists public Build **27290801**, matching this package. The existing 1.3.2 EXE download and SHA-256 were verified; no binary or vehicle-data update was needed. [Verification record](releases/v1.3.2/compatibility-check-2026-12-13.json)

The 1.3.1 hauler correction restores the original bed length and tailgate positions; the extra bed volume now comes from width. Actual unloading still needs an in-game check.

## Read every change inside the EXE

Open the installer to view four German tabs: overview, vehicle details, full configuration comparison, and version history/checks. The details show original and upgraded values with explanations: 101 summary entries and 1,604 technical configuration changes. Both detail tables are searchable; the overview can be saved as a text file.

Installer 1.3.2 contains exactly the same vehicle data as 1.3.1. Existing 1.3.1 users do not need to reinstall just to read the details. This is an interface/documentation update.

## Included upgrades

- Larger, stronger bulldozer with a 5.10 × 2.00 m blade.
- More powerful dump truck with approximately 25% larger bed geometry and a wider stance.
- Large wheel loader with 25% more engine power, larger buckets, stronger hydraulics and a 65° upper arm limit.
- Excavator with 25% more engine and pump power, wider tracks and lower configured center-of-mass positions.
- Larger excavator and wheel-loader working buckets, with mounting geometry retained.
- A 20% larger rock-claw moving assembly.
- A 50% larger dynamite blast radius, increased from 2 to 3 m.

The package replaces the existing vehicles and attachments. The automatic bulldozer heading helper has been removed. Personal keyboard, mouse and controller bindings are preserved.

## Install

1. Fully update Dirt Town through Steam, save and close the game.
2. Download and run the installer linked above.
3. Confirm the detected game folder.
4. Click **Alles installieren / aktualisieren**.
5. Start the game.

Both multiplayer players need the same game build and vehicle data version (1.3.1 in installer 1.3.2). If the installer reports an unknown archive, verify the game's files through Steam first.

## Restore the original

Close the game, run the same installer and choose its original-restoration option. The installer restores the exact original for **Build 27290801**, using a build-specific backup and checksum validation.

Old installers target older builds and should not be used to restore this update.

## Tested scope

The new installer interface, filters, detail data and export text passed automated checks. The vehicle payload, manifest and install/restore core were verified unchanged from 1.3.1. Installation, upgrade, repeated installation, exact restoration, archive integrity and model/collision checks previously passed for that unchanged vehicle/core version; those tests were not rerun for this interface-only release.

This compatibility update has not been tested inside the game or on two multiplayer PCs. Bucket capacity increases describe geometric volume, not measured payload mass. Revised stability settings do not prevent every rollover.

## Source and build

The release installer embeds its modified resource payload and source archive. A separate source ZIP and validation records are attached to the release. Full original game archives, original game executables and private saves are not distributed.

This is an unofficial community mod and is not affiliated with Skyturns.
