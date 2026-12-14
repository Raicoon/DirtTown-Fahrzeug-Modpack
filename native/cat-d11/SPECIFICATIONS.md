# Cat D11 U - specifications and implementation

Unofficial fan-made native vehicle for Dirt Town. This is original procedural geometry inspired by the current D11, not Caterpillar CAD or an exact engineering reproduction. No stock game model, downloaded D11 mesh, textures or third-party vehicle audio is included.

Reference: https://www.cat.com/de_DE/products/new/equipment/dozers/large-dozers/15969853.html
Reference checked: 2026-12-13.

| Parameter | Cat reference | Mod implementation |
|---|---:|---|
| Engine | Cat C32 | 12-cylinder reference; native voice parameter capped at 8 by game schema |
| Net forward power | 634 kW | 634,000 W |
| Operating mass, 11U / single-shank ripper | 106,824 kg | Sum of four rigid bodies: 106,824 kg |
| U blade width | 6.340 m | Mesh and central cutting profile: 6.340 m |
| U blade capacity | 34.4 cubic metres | Reference only; no invented bucket-capacity field |
| Track gauge | 2.896 m | Track centres at +/-1.448 m |
| Shoe width | 710 mm | Mesh and contact width: 0.710 m |
| Height | 4.723 m | Model including beacon: 4.723 m |
| Track ground contact length | 4.444 m | Eight contact stations spanning 4.444 m |

These are game approximations: blade height 2.70 m, body proportions and internal layout, contact model, 46 visual shoes per side, maximum tractive force 1.45 MN, hydraulic forces, lift/tilt limits, single-speed hydrostatic representation and maximum speed 3.30 m/s. They are not certified D11 engineering data. The real machine has a torque converter / powershift transmission; the game implementation uses its native hydrostatic crawler drive.

The visual pass is informed by the supplied Dirt Town D11 reference views: a wide forward U blade, high-drive tracked layout, yellow panels, enclosed ROPS cab, rear ripper and exposed lower track frames. It remains original procedural geometry and is not a traced or reconstructed third-party model.

The Gearhunter BD776 1.4 Workshop description supplied by the user is used as a gameplay-settings reference, not as a source for D11 engine, mass or blade dimensions. The D11 retains its own specifications and uses six reference-speed ratios (3 / 5 / 7.5 / 10 / 17 / 25 km/h), starting in gear 2, plus corresponding keyboard/gamepad control labels. The actual in-game speed response still needs testing.

The real D11 has a higher reverse power rating. This first mod version uses one 634 kW power value in both directions. The U blade has lift, tilt and pitch, with no side-angle adjustment. The rear ripper has an independent lift ram. A small native Luau script counter-rotates the blade as its arms rise. It does not steer automatically.

Native format 2, DIGM2 vertex-colour mesh, flat package, one new item ID. No loader plugin is required. Package installation does not overwrite game packs, saves, other mods or global controls.

## Validation boundary

Offline checks inspect the manifest, mesh structure, dimensions, rigid-body mass, rig references, audio encoding, controls references and installer transactions. The pinned community dt_check.py is a first pass, not the game's parser.

No live Dirt Town driving, digging, attachment motion, station availability, sound or multiplayer test has been performed. The game can reject a key or value the checker does not cover. Ripper rock-breaking behavior is unverified. Treat 0.1.0 as a test release and report the MODS page/log message if the game refuses it.

Caterpillar and CAT are trademarks of their respective owner. This mod is not affiliated with or endorsed by Caterpillar.
