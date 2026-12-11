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
