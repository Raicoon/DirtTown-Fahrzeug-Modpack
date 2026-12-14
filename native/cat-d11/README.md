# Cat D11 U for Dirt Town

An additional native D11-inspired crawler dozer with an original 3D model, a 6.34 m U blade, high-drive tracks, cab interior and a single-shank rear ripper.

**0.1.0 is a test release. Offline package and installer checks are supplied; live game testing is still pending.**

## Installation

1. Save and close Dirt Town.
2. Run Cat-D11-0.1.0-Setup.exe. Select the detected Steam profile and click **D11 installieren / aktualisieren**.
3. Start Dirt Town, open **MODS**, enable/reload the D11 and check the vehicle station.

The installer needs no administrator privileges. It installs only:
AppData/Roaming/Dirt Town/<numeric Steam profile>/mods/raicoon_cat_d11

An existing copy of this same mod is backed up under the profile's mod_backups folder, outside the game's mod scan. Removing the mod moves its folder to a backup. Other vehicles, game archives, saves and global key bindings are preserved.

Manual installation: extract the raicoon_cat_d11 folder from Cat-D11-0.1.0-Native-Mod.zip directly into the manual mods folder shown by the game's MODS page. Confirm mods/raicoon_cat_d11/mod.toml exists, without an extra nested folder.

When replacing an older copy, remove the existing mods/raicoon_cat_d11 folder first, then extract the updated folder so that mods/raicoon_cat_d11/mod.toml is the manifest. Do not extract the ZIP inside the old mod folder.

Use a game build supporting native machine format 2. No DirtTown ModLoader plugin is required. Workshop upload is done through the game's MODS page using this manual working folder; this GitHub release is not a Workshop upload.

## Controls

| Key | Action |
|---|---|
| W / S | Travel |
| A / D | Steer |
| Space | Brake |
| Up / Down | Raise / lower blade |
| Left / Right | Blade tilt |
| X / Z | Blade pitch |
| Bild ab / Bild auf | Lower / raise rear ripper |
| M | Horn |

Six drive gears follow the BD776 reference speeds: 3, 5 and 7.5 km/h for pushing, then 10, 17 and 25 km/h for transport. The mod starts in gear 2. The governor has one RPM setting per gear. Gamepad controls use the left stick for travel/steering, LB plus the right stick for blade lift/tilt, the D-pad for blade pitch and RB plus the right stick for ripper lift.

The game displays the machine's control list. These defaults belong to the new vehicle and do not replace global control files.

## Included files

Native mod ZIP, Windows installer, front and rear previews, original Blender/GLB source assets, model generator, machine configuration, specifications, validation report and SHA-256 checksums.

See SPECIFICATIONS.md for real reference figures, simulation approximations and the exact testing boundary. In particular, real reverse power, powershift transmission, Cat automation features and certified load performance are not reproduced.

Original geometry/code by Raicoon project, MIT licensed in LICENSE.txt. No stock game archives or other people's vehicle models are included. Unofficial fan mod; not endorsed by Caterpillar.
