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
