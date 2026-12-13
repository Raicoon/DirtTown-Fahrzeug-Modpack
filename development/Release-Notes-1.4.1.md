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
