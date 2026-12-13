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
