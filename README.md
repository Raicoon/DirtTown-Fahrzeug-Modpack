# Dirt Town Vehicle Upgrade Pack

Vehicle and attachment upgrades for Dirt Town, packaged in a Windows installer.

**Current installer: 1.4.0 · Vehicle data: 1.4.0 · Steam Build 27290801 (0.2.0 5c25db8fe242).**

[Download the installer](https://github.com/Raicoon/DirtTown-Fahrzeug-Modpack/releases/download/v1.4.0/DirtTown-Komplettpaket-1.4.0-Setup.exe) · [Release notes and checksums](https://github.com/Raicoon/DirtTown-Fahrzeug-Modpack/releases/tag/v1.4.0)

The 1.3.1 hauler correction restores the original bed length and tailgate positions; the extra bed volume now comes from width. Actual unloading still needs an in-game check.

## New in 1.4.0

Only the bulldozer changes: 810 kW (+80%), 1,620 kN configured maximum pull (+80%), a 7.00 × 2.50 m blade and 30% wider tracks at the previous mass. The model cutting edge keeps its previous height. Wider tracks target lower ground pressure; actual rut depth and handling still need an in-game check. All other upgrades stay included.

## Read every change inside the EXE

Open the installer to view four German tabs: overview, vehicle details, full configuration comparison, and version history/checks. The details show original and upgraded values with explanations: 103 summary entries and 1604 technical configuration changes. Both detail tables are searchable; the overview can be saved as a text file.

Installer 1.4.0 includes the new dozer values. Existing 1.3.1 / 1.3.2 users should run the installer to apply them; the other vehicle upgrades remain unchanged.

## Included upgrades

- Larger, stronger bulldozer with a 7.00 × 2.50 m blade, 810 kW and wider tracks.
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

Both multiplayer players need the same game build and vehicle data version (1.4.0). If the installer reports an unknown archive, verify the game's files through Steam first.

## Restore the original

Close the game, run the same installer and choose its original-restoration option. The installer restores the exact original for **Build 27290801**, using a build-specific backup and checksum validation.

Old installers target older builds and should not be used to restore this update.

## Tested scope

Automated checks passed for the new model dimensions, retained cutting-edge height, track geometry, collision/LOD references, unchanged other resources, installation, real update from 1.3.1 / installer 1.3.2, repeated operations, exact original restoration and installer guards. UI filtering and export-text checks passed.

In-game sinking, rut depth, road damage, actual pushing, steering under load and two-PC multiplayer have not been tested for 1.4.0. Nominal contact-pressure figures are geometric estimates. Stability tuning does not prevent every rollover; complete hauler unloading remains unconfirmed.

## Source and build

The release installer embeds its modified resource payload and source archive. A separate source ZIP and validation records are attached to the release. Full original game archives, original game executables and private saves are not distributed.

This is an unofficial community mod and is not affiliated with Skyturns.
