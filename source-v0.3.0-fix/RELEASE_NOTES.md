WARRIORS OROCHI 3 Ultimate (PS4, CUSA00661 v01.02) on Android.

**No game files are included.** Use your own dump of the game. The port never connects to official servers.

### Update, 23 December 2026 (same version, new APK)
- Fixed: "Game stopped (43)" on some phones although update 01.02 is loaded.
- Fixed: "Game stopped (132)" at the start on phones with an older Linux kernel (before 4.17, for example POCO X3 GT).

If you downloaded v0.3.0 before this update, download it again and install it over the old one. Your game and saves stay.

### New in v0.3.0

**Launcher**
- **Damage check**: a .pkg or game folder is checked when you load it. A .pkg is compared with its own checksum, a complete 1.02 folder with a list of known good checksums. If something is wrong you see which file.
- **Update 01.02 is asked for on Home**: Launch stays off until the update is in.
- A game folder together with a separate 01.02 update folder now starts (it was refused before).
- **First settings follow the chip**: MediaTek and other Mali phones start with Effects LOW, Snapdragon with FULL, both at 30 FPS. This is applied once, also when you update from an older version. Picking 60 FPS on Mali shows a note first.

**Picture**
- **Widescreen** switch on Home for screens wider than 16:9: you see more of the battlefield. Menus and the HUD are stretched.
- **Effects** OFF / LOW / FULL on the Patch tab. LOW keeps fire and similar effects but draws far fewer of them.
- **Camera (experimental)** on the Patch tab: NORMAL / FAR / FARTHER. Story scenes may be affected too, and objects at the screen's edges look stretched.

**Speed**
- Much lighter effects on Mali GPUs, and less CPU time spent on graphics work.

**Cheats** (single player, offline, all off at first)
- 1 Hit Kill, Infinite Health, Infinite Musou, Full Team Gauge. In the Cheat tab and in the in-game menu, changed while you play.

### Also in it
- Load Folder or Load PKG (read straight from your .pkg files, nothing is extracted).
- Resolution row on Home: 1080p / 720p / 540p / 480p / 360p. FPS limit 30 or 60.

### Known issues
- Busy battles are heavy, above all on Mali phones: use 30 FPS, and 540p or 360p if needed.
- At FPS limit 60 the whole game runs slower whenever the phone cannot reach 60.
- With Effects LOW, fire can flicker a little. With OFF, fire and similar attacks cannot be seen.
- Some effects can show graphical glitches in battle.

### Requirements
- Android phone with a Vulkan 1.3 driver (Qualcomm Adreno with Turnip recommended; Mali with PanVK is experimental).
- 8 GB RAM or more recommended.
- Your own dump of WARRIORS OROCHI 3 Ultimate (CUSA00661, update 01.02).

### Install
1. Download the APK below and install it.
2. Open the launcher, set your CUSA00661 folder or load your .pkg files, pick a resolution and the FPS limit, press Launch.

### Source
The source of this release (build scripts, launcher, runtime changes) is in this repository: SOURCES.md, BUILD.md, `patches/`. GPL-2.0-or-later.

### Support
If this port helps you, you can support my work. Donations are for my time on the open-source launcher and runtime patches; they don't buy the game, any game files or any feature.

- Saweria (QRIS, GoPay, OVO, DANA; for Indonesia): https://saweria.co/quinaport
- PayPal: https://paypal.me/anisadanial
- USDT on Solana (SPL, send on the Solana network only): `9xAs88mShwMJ1WykfyN7Yyma8Q9ryK9zcvJe9C8ewpks`

---
Based on gow3_android by zFitness (GPL-2.0-or-later): https://github.com/zFitness/gow3_android. DW8XL PC Port / SanctuaryPort by worrycloud23 (GPL-2.0). B4S-Android by PotatoRecomp / DeZer04 (GPL-2.0-or-later). Mesa (Turnip, PanVK), FEX-Emu, shadPS4 and their contributors. WARRIORS OROCHI © KOEI TECMO GAMES CO., LTD. Not affiliated with or endorsed by KOEI TECMO or Sony Interactive Entertainment.
