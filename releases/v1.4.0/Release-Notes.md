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
