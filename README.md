# WARRIORS OROCHI 3 Ultimate on Android

WARRIORS OROCHI 3 Ultimate (PS4, CUSA00661, v01.02) running natively on Android phones. The original x86-64 game
code runs through FEXCore, graphics through Vulkan (Turnip, PanVK or the phone's driver), sound through the
runtime's NGS2 mixer.

This repository holds the releases (Android APK) and the source of the port: build scripts and the launcher's own
sources. **No game files, no game code and no game artwork are included or distributed.** You need your own dump of
the game from your own console. The port never connects to official servers.

## Status

| | |
|---|---|
| Boot, menus, story battles | ✅ |
| Sound and music | ✅ |
| Touch controls and gamepad | ✅ |
| FPS limit 30 / 60 (60: adaptive, the game keeps its speed when the phone drops below 60) | ✅ |
| Resolution 720p / 540p / 480p / 360p (scene drawn smaller, scaled to the screen) | ✅ |
| Load PKG (read straight from the .pkg) | ✅ |
| Widescreen | 🚧 experimental, not in the release |

## Requirements

- Android phone with a Vulkan 1.3 driver (Qualcomm Adreno with Turnip recommended; Mali with PanVK is experimental)
- 8 GB RAM or more recommended
- Your own dump of WARRIORS OROCHI 3 Ultimate (CUSA00661, update 01.02)

## Install

1. Download the APK from [Releases](../../releases).
2. Install it and open the launcher.
3. Point the launcher to your CUSA00661 folder, or load your .pkg files (base game and the 01.02 update).
4. Pick a resolution and the FPS limit (30 or 60) on Home, press Launch.

## Building

See BUILD.md. In short, next to `dmc_android/` (gow3_android with `patches/dmc_android.diff`) and `B4S-Android/`:

```fish
env DW8_VERSION=0.2.0 bash wo3u_android_apk.sh   # -> Warriors-Orochi-3-Ultimate-v0.2.0.apk
```

A personal build can carry a recompiled module made from your own executable (`wo3u_make_recomp.sh`); it is made
from the game's code, so it is for your own phones only and never part of a release or this repository.

## Credits and licence

- Based on gow3_android by zFitness (https://github.com/zFitness/gow3_android), GPL-2.0-or-later. This port's
  changes are under the same licence (LICENSE).
- DW8XL PC Port / SanctuaryPort by worrycloud23 (GPL-2.0): KTGL engine runtime work.
- B4S-Android by PotatoRecomp / DeZer04 (GPL-2.0-or-later): .pkg reader and recompiler bridge.
- Mesa (Turnip, PanVK), FEX-Emu, shadPS4 and their contributors. More in NOTICE.md.

WARRIORS OROCHI © KOEI TECMO GAMES CO., LTD. This project is not affiliated with or endorsed by KOEI TECMO or Sony
Interactive Entertainment.
