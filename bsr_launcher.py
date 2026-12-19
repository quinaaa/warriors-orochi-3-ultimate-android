#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Sengoku Basara 4 Sumeragi launcher for Android: a copy of dmc_android's launcher
(android-launcher, as dmc_android_patch.py left it) in android-launcher-bsr, with
  - app id com.lxnis.basara4 (installs next to the other ports), name "Sengoku Basara 4 Sumeragi";
  - CUSA01159 accepted as a game folder (v01.00 / v01.02; 720p/540p resolution patches for v01.02), every DmC / God of
    War text renamed; the game links libc and Fios2 like the desktop run (bsr_android_run.sh);
  - the launcher's own layout and settings as zFitness/gow3_android ships them (git HEAD), in a
    Sengoku Basara theme (bsr-android-theme: Date Masamune's gold and blue, the logo's red over
    deep night-sky navy);
  - home screen: "SENGOKU BASARA 4 / SUMERAGI", player Masamune with his portrait as the profile
    picture, the game's key art as the wallpaper;
  - icon, adaptive icon, wallpaper and profile picture from bsr_assets/ (made from the game's own
    sce_sys/icon0.png and pic1.png: the APK contains the game's artwork, so it is for your own use).
The DmC launcher is not touched. Every run copies it again and redoes all of this.
Based on gow3_android by zFitness (https://github.com/zFitness/gow3_android), GPL-2.0-or-later.
    python3 bsr_launcher.py /path/to/dmc_android /path/to/bsr_assets
"""
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

APP_ID = 'com.lxnis.basara4'
APP_NAME = 'Sengoku Basara 4 Sumeragi'
SHORT = 'Sengoku Basara 4'
FILE_TAG = 'BSR'
SERIAL = 'CUSA01159'
SKIP = shutil.ignore_patterns('build', '.gradle', '.kotlin', '.cxx', 'local.properties')
PATCH_XML = f'''<?xml version='1.0' encoding='utf-8'?>
<Patch>
    <TitleID>
        <ID>{SERIAL}</ID>
    </TitleID>
    <!-- bsr-android: Sengoku Basara 4 Sumeragi (v01.02). bsr-android-reso: 720p patches the
         back-buffer size of MT Framework's device setup (the same code as DMC4's, at 0xdbc305) and
         the device's 1920x1080 screen size (0xdbd210, 0xdbd262). 540p also sets the
         engine's 1280x720 default view sizes and display-mode table, and its screen viewport to 1280x720 (0xd9099a) so the 2D layer is
         laid out as at 720p; the runtime keeps full-screen copies at 960x540 (bsr-android-blitfix). -->
    <Metadata Title="Sengoku Basara 4 Sumeragi" Name="Resolution Patch - 720p" Note="Sets the back-buffer size the engine (Capcom's MT Framework, as in DMC4) picks at device setup (1920x1080, 1600x900 or 1280x720 by video mode) and the device's 1920x1080 screen size (movies and other full-screen passes) to 1280x720. Experimental; the whole frame, UI included, renders at 1280x720 and is scaled to the screen." Author="bsr-android-reso" PatchVer="1.0" AppVer="01.02" AppElf="eboot.bin" isEnabled="false" Validation="bsr-device-resolution">
        <PatchList>
            <Line Type="bytes" Address="0xdbc322" Value="00050000" Pattern="41 c7 45 28 0b 00 00 00 41 8b 45 20 66 a9 06 04 74 65 a8 04 74 18 41 c7 85 b8 00 00 00 80 07 00 00 41 c7 85 bc 00 00 00 38 04 00 00 eb 3e f6 c4 04 74 18 41 c7 85 b8 00 00 00 40 06 00 00 41 c7 85 bc 00 00 00 84 03 00 00 eb 21 a8 02 74 0c 48 b8 00 05 00 00 d0 02 00 00 eb 0a 48 b8 80 07 00 00 38 04 00 00 49 89 85 b8 00 00 00 41 c7 85 f4" At="0x1d" />
            <Line Type="bytes" Address="0xdbc32d" Value="d0020000" Pattern="41 c7 45 28 0b 00 00 00 41 8b 45 20 66 a9 06 04 74 65 a8 04 74 18 41 c7 85 b8 00 00 00 80 07 00 00 41 c7 85 bc 00 00 00 38 04 00 00 eb 3e f6 c4 04 74 18 41 c7 85 b8 00 00 00 40 06 00 00 41 c7 85 bc 00 00 00 84 03 00 00 eb 21 a8 02 74 0c 48 b8 00 05 00 00 d0 02 00 00 eb 0a 48 b8 80 07 00 00 38 04 00 00 49 89 85 b8 00 00 00 41 c7 85 f4" At="0x28" />
            <Line Type="bytes" Address="0xdbc33f" Value="00050000" Pattern="41 c7 45 28 0b 00 00 00 41 8b 45 20 66 a9 06 04 74 65 a8 04 74 18 41 c7 85 b8 00 00 00 80 07 00 00 41 c7 85 bc 00 00 00 38 04 00 00 eb 3e f6 c4 04 74 18 41 c7 85 b8 00 00 00 40 06 00 00 41 c7 85 bc 00 00 00 84 03 00 00 eb 21 a8 02 74 0c 48 b8 00 05 00 00 d0 02 00 00 eb 0a 48 b8 80 07 00 00 38 04 00 00 49 89 85 b8 00 00 00 41 c7 85 f4" At="0x3a" />
            <Line Type="bytes" Address="0xdbc34a" Value="d0020000" Pattern="41 c7 45 28 0b 00 00 00 41 8b 45 20 66 a9 06 04 74 65 a8 04 74 18 41 c7 85 b8 00 00 00 80 07 00 00 41 c7 85 bc 00 00 00 38 04 00 00 eb 3e f6 c4 04 74 18 41 c7 85 b8 00 00 00 40 06 00 00 41 c7 85 bc 00 00 00 84 03 00 00 eb 21 a8 02 74 0c 48 b8 00 05 00 00 d0 02 00 00 eb 0a 48 b8 80 07 00 00 38 04 00 00 49 89 85 b8 00 00 00 41 c7 85 f4" At="0x45" />
            <Line Type="bytes" Address="0xdbc356" Value="00050000d0020000" Pattern="41 c7 45 28 0b 00 00 00 41 8b 45 20 66 a9 06 04 74 65 a8 04 74 18 41 c7 85 b8 00 00 00 80 07 00 00 41 c7 85 bc 00 00 00 38 04 00 00 eb 3e f6 c4 04 74 18 41 c7 85 b8 00 00 00 40 06 00 00 41 c7 85 bc 00 00 00 84 03 00 00 eb 21 a8 02 74 0c 48 b8 00 05 00 00 d0 02 00 00 eb 0a 48 b8 80 07 00 00 38 04 00 00 49 89 85 b8 00 00 00 41 c7 85 f4" At="0x51" />
            <Line Type="bytes" Address="0xdbc362" Value="00050000d0020000" Pattern="41 c7 45 28 0b 00 00 00 41 8b 45 20 66 a9 06 04 74 65 a8 04 74 18 41 c7 85 b8 00 00 00 80 07 00 00 41 c7 85 bc 00 00 00 38 04 00 00 eb 3e f6 c4 04 74 18 41 c7 85 b8 00 00 00 40 06 00 00 41 c7 85 bc 00 00 00 84 03 00 00 eb 21 a8 02 74 0c 48 b8 00 05 00 00 d0 02 00 00 eb 0a 48 b8 80 07 00 00 38 04 00 00 49 89 85 b8 00 00 00 41 c7 85 f4" At="0x5d" />
            <Line Type="bytes" Address="0xdbd21d" Value="00050000" Pattern="c7 43 48 00 00 00 00 c7 83 c0 00 00 00 80 07 00 00 c7 83 c4 00 00 00 38 04 00 00 c7 83 f4 00 00 00 00 00 00 00" At="0xd" />
            <Line Type="bytes" Address="0xdbd227" Value="d0020000" Pattern="c7 43 48 00 00 00 00 c7 83 c0 00 00 00 80 07 00 00 c7 83 c4 00 00 00 38 04 00 00 c7 83 f4 00 00 00 00 00 00 00" At="0x17" />
            <Line Type="bytes" Address="0xdbd28a" Value="00050000" Pattern="c7 83 e8 00 00 00 00 00 80 3f c7 83 f0 00 00 00 00 00 00 00 44 89 73 20 c7 83 80 79 06 01 00 00 70 42 c7 83 b8 00 00 00 80 07 00 00 c7 83 bc 00 00 00 38 04 00 00" At="0x28" />
            <Line Type="bytes" Address="0xdbd294" Value="d0020000" Pattern="c7 83 e8 00 00 00 00 00 80 3f c7 83 f0 00 00 00 00 00 00 00 44 89 73 20 c7 83 80 79 06 01 00 00 70 42 c7 83 b8 00 00 00 80 07 00 00 c7 83 bc 00 00 00 38 04 00 00" At="0x32" />
        </PatchList>
    </Metadata>
    <Metadata Title="Sengoku Basara 4 Sumeragi" Name="Resolution Patch - 1440p" Note="Sets the back-buffer size the engine (Capcom's MT Framework, as in DMC4) picks at device setup and the device's 1920x1080 screen size (movies and other full-screen passes) to 2560x1440: the 720p patch's sites with 2560x1440 (bsr-android-reso1440). Experimental, for fast GPUs (Snapdragon 8 Gen 2 and up); the whole frame, UI included, renders at 2560x1440." Author="bsr-android-reso" PatchVer="1.0" AppVer="01.02" AppElf="eboot.bin" isEnabled="false" Validation="bsr-device-resolution">
        <PatchList>
            <Line Type="bytes" Address="0xdbc322" Value="000a0000" Pattern="41 c7 45 28 0b 00 00 00 41 8b 45 20 66 a9 06 04 74 65 a8 04 74 18 41 c7 85 b8 00 00 00 80 07 00 00 41 c7 85 bc 00 00 00 38 04 00 00 eb 3e f6 c4 04 74 18 41 c7 85 b8 00 00 00 40 06 00 00 41 c7 85 bc 00 00 00 84 03 00 00 eb 21 a8 02 74 0c 48 b8 00 05 00 00 d0 02 00 00 eb 0a 48 b8 80 07 00 00 38 04 00 00 49 89 85 b8 00 00 00 41 c7 85 f4" At="0x1d" />
            <Line Type="bytes" Address="0xdbc32d" Value="a0050000" Pattern="41 c7 45 28 0b 00 00 00 41 8b 45 20 66 a9 06 04 74 65 a8 04 74 18 41 c7 85 b8 00 00 00 80 07 00 00 41 c7 85 bc 00 00 00 38 04 00 00 eb 3e f6 c4 04 74 18 41 c7 85 b8 00 00 00 40 06 00 00 41 c7 85 bc 00 00 00 84 03 00 00 eb 21 a8 02 74 0c 48 b8 00 05 00 00 d0 02 00 00 eb 0a 48 b8 80 07 00 00 38 04 00 00 49 89 85 b8 00 00 00 41 c7 85 f4" At="0x28" />
            <Line Type="bytes" Address="0xdbc33f" Value="000a0000" Pattern="41 c7 45 28 0b 00 00 00 41 8b 45 20 66 a9 06 04 74 65 a8 04 74 18 41 c7 85 b8 00 00 00 80 07 00 00 41 c7 85 bc 00 00 00 38 04 00 00 eb 3e f6 c4 04 74 18 41 c7 85 b8 00 00 00 40 06 00 00 41 c7 85 bc 00 00 00 84 03 00 00 eb 21 a8 02 74 0c 48 b8 00 05 00 00 d0 02 00 00 eb 0a 48 b8 80 07 00 00 38 04 00 00 49 89 85 b8 00 00 00 41 c7 85 f4" At="0x3a" />
            <Line Type="bytes" Address="0xdbc34a" Value="a0050000" Pattern="41 c7 45 28 0b 00 00 00 41 8b 45 20 66 a9 06 04 74 65 a8 04 74 18 41 c7 85 b8 00 00 00 80 07 00 00 41 c7 85 bc 00 00 00 38 04 00 00 eb 3e f6 c4 04 74 18 41 c7 85 b8 00 00 00 40 06 00 00 41 c7 85 bc 00 00 00 84 03 00 00 eb 21 a8 02 74 0c 48 b8 00 05 00 00 d0 02 00 00 eb 0a 48 b8 80 07 00 00 38 04 00 00 49 89 85 b8 00 00 00 41 c7 85 f4" At="0x45" />
            <Line Type="bytes" Address="0xdbc356" Value="000a0000a0050000" Pattern="41 c7 45 28 0b 00 00 00 41 8b 45 20 66 a9 06 04 74 65 a8 04 74 18 41 c7 85 b8 00 00 00 80 07 00 00 41 c7 85 bc 00 00 00 38 04 00 00 eb 3e f6 c4 04 74 18 41 c7 85 b8 00 00 00 40 06 00 00 41 c7 85 bc 00 00 00 84 03 00 00 eb 21 a8 02 74 0c 48 b8 00 05 00 00 d0 02 00 00 eb 0a 48 b8 80 07 00 00 38 04 00 00 49 89 85 b8 00 00 00 41 c7 85 f4" At="0x51" />
            <Line Type="bytes" Address="0xdbc362" Value="000a0000a0050000" Pattern="41 c7 45 28 0b 00 00 00 41 8b 45 20 66 a9 06 04 74 65 a8 04 74 18 41 c7 85 b8 00 00 00 80 07 00 00 41 c7 85 bc 00 00 00 38 04 00 00 eb 3e f6 c4 04 74 18 41 c7 85 b8 00 00 00 40 06 00 00 41 c7 85 bc 00 00 00 84 03 00 00 eb 21 a8 02 74 0c 48 b8 00 05 00 00 d0 02 00 00 eb 0a 48 b8 80 07 00 00 38 04 00 00 49 89 85 b8 00 00 00 41 c7 85 f4" At="0x5d" />
            <Line Type="bytes" Address="0xdbd21d" Value="000a0000" Pattern="c7 43 48 00 00 00 00 c7 83 c0 00 00 00 80 07 00 00 c7 83 c4 00 00 00 38 04 00 00 c7 83 f4 00 00 00 00 00 00 00" At="0xd" />
            <Line Type="bytes" Address="0xdbd227" Value="a0050000" Pattern="c7 43 48 00 00 00 00 c7 83 c0 00 00 00 80 07 00 00 c7 83 c4 00 00 00 38 04 00 00 c7 83 f4 00 00 00 00 00 00 00" At="0x17" />
            <Line Type="bytes" Address="0xdbd28a" Value="000a0000" Pattern="c7 83 e8 00 00 00 00 00 80 3f c7 83 f0 00 00 00 00 00 00 00 44 89 73 20 c7 83 80 79 06 01 00 00 70 42 c7 83 b8 00 00 00 80 07 00 00 c7 83 bc 00 00 00 38 04 00 00" At="0x28" />
            <Line Type="bytes" Address="0xdbd294" Value="a0050000" Pattern="c7 83 e8 00 00 00 00 00 80 3f c7 83 f0 00 00 00 00 00 00 00 44 89 73 20 c7 83 80 79 06 01 00 00 70 42 c7 83 b8 00 00 00 80 07 00 00 c7 83 bc 00 00 00 38 04 00 00" At="0x32" />
        </PatchList>
    </Metadata>
    <Metadata Title="Sengoku Basara 4 Sumeragi" Name="Resolution Patch - 540p" Note="Sets the back-buffer size the engine (Capcom's MT Framework, as in DMC4) picks at device setup, the device's 1920x1080 screen size, the engine's 1280x720 default view sizes and its display-mode table to 960x540. Also gives the engine's screen viewport a 1280x720 size (0xdbeb86, 0xd9154d, 0xd91983, 0xd9099a), so the 2D layer (menus, HUD) is laid out as at 720p; the runtime fits the HUD and the full-screen copies to 960x540 and leaves out motion blur (bsr-android-540). The pause menu still sits a little left and up." Author="bsr-android-reso" PatchVer="1.0" AppVer="01.02" AppElf="eboot.bin" isEnabled="false" Validation="bsr-device-resolution">
        <PatchList>
            <Line Type="bytes" Address="0xdbc322" Value="c0030000" Pattern="41 c7 45 28 0b 00 00 00 41 8b 45 20 66 a9 06 04 74 65 a8 04 74 18 41 c7 85 b8 00 00 00 80 07 00 00 41 c7 85 bc 00 00 00 38 04 00 00 eb 3e f6 c4 04 74 18 41 c7 85 b8 00 00 00 40 06 00 00 41 c7 85 bc 00 00 00 84 03 00 00 eb 21 a8 02 74 0c 48 b8 00 05 00 00 d0 02 00 00 eb 0a 48 b8 80 07 00 00 38 04 00 00 49 89 85 b8 00 00 00 41 c7 85 f4" At="0x1d" />
            <Line Type="bytes" Address="0xdbc32d" Value="1c020000" Pattern="41 c7 45 28 0b 00 00 00 41 8b 45 20 66 a9 06 04 74 65 a8 04 74 18 41 c7 85 b8 00 00 00 80 07 00 00 41 c7 85 bc 00 00 00 38 04 00 00 eb 3e f6 c4 04 74 18 41 c7 85 b8 00 00 00 40 06 00 00 41 c7 85 bc 00 00 00 84 03 00 00 eb 21 a8 02 74 0c 48 b8 00 05 00 00 d0 02 00 00 eb 0a 48 b8 80 07 00 00 38 04 00 00 49 89 85 b8 00 00 00 41 c7 85 f4" At="0x28" />
            <Line Type="bytes" Address="0xdbc33f" Value="c0030000" Pattern="41 c7 45 28 0b 00 00 00 41 8b 45 20 66 a9 06 04 74 65 a8 04 74 18 41 c7 85 b8 00 00 00 80 07 00 00 41 c7 85 bc 00 00 00 38 04 00 00 eb 3e f6 c4 04 74 18 41 c7 85 b8 00 00 00 40 06 00 00 41 c7 85 bc 00 00 00 84 03 00 00 eb 21 a8 02 74 0c 48 b8 00 05 00 00 d0 02 00 00 eb 0a 48 b8 80 07 00 00 38 04 00 00 49 89 85 b8 00 00 00 41 c7 85 f4" At="0x3a" />
            <Line Type="bytes" Address="0xdbc34a" Value="1c020000" Pattern="41 c7 45 28 0b 00 00 00 41 8b 45 20 66 a9 06 04 74 65 a8 04 74 18 41 c7 85 b8 00 00 00 80 07 00 00 41 c7 85 bc 00 00 00 38 04 00 00 eb 3e f6 c4 04 74 18 41 c7 85 b8 00 00 00 40 06 00 00 41 c7 85 bc 00 00 00 84 03 00 00 eb 21 a8 02 74 0c 48 b8 00 05 00 00 d0 02 00 00 eb 0a 48 b8 80 07 00 00 38 04 00 00 49 89 85 b8 00 00 00 41 c7 85 f4" At="0x45" />
            <Line Type="bytes" Address="0xdbc356" Value="c00300001c020000" Pattern="41 c7 45 28 0b 00 00 00 41 8b 45 20 66 a9 06 04 74 65 a8 04 74 18 41 c7 85 b8 00 00 00 80 07 00 00 41 c7 85 bc 00 00 00 38 04 00 00 eb 3e f6 c4 04 74 18 41 c7 85 b8 00 00 00 40 06 00 00 41 c7 85 bc 00 00 00 84 03 00 00 eb 21 a8 02 74 0c 48 b8 00 05 00 00 d0 02 00 00 eb 0a 48 b8 80 07 00 00 38 04 00 00 49 89 85 b8 00 00 00 41 c7 85 f4" At="0x51" />
            <Line Type="bytes" Address="0xdbc362" Value="c00300001c020000" Pattern="41 c7 45 28 0b 00 00 00 41 8b 45 20 66 a9 06 04 74 65 a8 04 74 18 41 c7 85 b8 00 00 00 80 07 00 00 41 c7 85 bc 00 00 00 38 04 00 00 eb 3e f6 c4 04 74 18 41 c7 85 b8 00 00 00 40 06 00 00 41 c7 85 bc 00 00 00 84 03 00 00 eb 21 a8 02 74 0c 48 b8 00 05 00 00 d0 02 00 00 eb 0a 48 b8 80 07 00 00 38 04 00 00 49 89 85 b8 00 00 00 41 c7 85 f4" At="0x5d" />
            <Line Type="bytes" Address="0xdbd21d" Value="c0030000" Pattern="c7 43 48 00 00 00 00 c7 83 c0 00 00 00 80 07 00 00 c7 83 c4 00 00 00 38 04 00 00 c7 83 f4 00 00 00 00 00 00 00" At="0xd" />
            <Line Type="bytes" Address="0xdbd227" Value="1c020000" Pattern="c7 43 48 00 00 00 00 c7 83 c0 00 00 00 80 07 00 00 c7 83 c4 00 00 00 38 04 00 00 c7 83 f4 00 00 00 00 00 00 00" At="0x17" />
            <Line Type="bytes" Address="0xdbd28a" Value="c0030000" Pattern="c7 83 e8 00 00 00 00 00 80 3f c7 83 f0 00 00 00 00 00 00 00 44 89 73 20 c7 83 80 79 06 01 00 00 70 42 c7 83 b8 00 00 00 80 07 00 00 c7 83 bc 00 00 00 38 04 00 00" At="0x28" />
            <Line Type="bytes" Address="0xdbd294" Value="1c020000" Pattern="c7 83 e8 00 00 00 00 00 80 3f c7 83 f0 00 00 00 00 00 00 00 44 89 73 20 c7 83 80 79 06 01 00 00 70 42 c7 83 b8 00 00 00 80 07 00 00 c7 83 bc 00 00 00 38 04 00 00" At="0x32" />
            <Line Type="bytes" Address="0x1a89b" Value="c00300001c020000" Pattern="c7 83 1c 04 00 00 00 00 00 00 c7 83 20 04 00 00 00 00 80 3f c7 83 24 04 00 00 00 00 80 3f c7 83 28 04 00 00 00 00 80 3f c7 83 2c 04 00 00 00 00 00 00 c7 43 38 01 00 00 00 48 b8 00 05 00 00 d0 02 00 00 48 89 43 30 48 89" At="0x3b" />
            <Line Type="bytes" Address="0x1a9d1" Value="c00300001c020000" Pattern="c7 83 1c 04 00 00 00 00 00 00 c7 83 20 04 00 00 00 00 80 3f c7 83 24 04 00 00 00 00 80 3f c7 83 28 04 00 00 00 00 80 3f c7 83 2c 04 00 00 00 00 00 00 c7 43 38 01 00 00 00 48 b8 00 05 00 00 d0 02 00 00 48 89 43 30 48 83" At="0x3b" />
            <Line Type="bytes" Address="0xdb51d0" Value="c00300001c020000" Pattern="48 89 fb e8 38 a8 cb ff 48 8d 05 c1 47 63 00 48 83 c0 10 48 89 03 48 c7 43 14 00 00 00 00 48 b8 00 05 00 00 d0 02 00 00 48 89 43 1c c7 83" At="0x20" />
            <Line Type="bytes" Address="0xd97289" Value="c00300001c020000" Pattern="c7 43 28 00 00 70 42 c6 43 2c 00 48 8d 05 a7 aa 78 00 48 8b 00 48 85 c0 74 16 48 8b 80 b8 00 00 00 48 89 c1 48 c1 e9 20 89 43 30 89 4b 34 eb 0e 48 b8 00 05 00 00 d0 02 00 00 48 89 43 30 c7 43" At="0x32" />
            <Line Type="bytes" Address="0xdbcaff" Value="c0030000" Pattern="c7 83 30 07 08 01 01 00 00 00 4c 8d b3 30 ab 07 01 c7 83 80 ab 07 01 00 05 00 00 c7 83 84 ab 07 01 d0 02 00 00 c7 83 88 ab 07 01 48 e1 6f 42 48" At="0x17" />
            <Line Type="bytes" Address="0xdbcb09" Value="1c020000" Pattern="c7 83 30 07 08 01 01 00 00 00 4c 8d b3 30 ab 07 01 c7 83 80 ab 07 01 00 05 00 00 c7 83 84 ab 07 01 d0 02 00 00 c7 83 88 ab 07 01 48 e1 6f 42 48" At="0x21" />
            <Line Type="bytes" Address="0xdbcb7b" Value="c00300001c020000" Pattern="4c 6b e8 5c 4e 8d b4 2b 30 ab 07 01 48 b8 40 06 00 00 84 03 00 00 4a 89 84 2b 80 ab 07 01 42 c7 84 2b 88 ab 07 01" At="0xe" />
            <Line Type="bytes" Address="0xdbcbeb" Value="c00300001c020000" Pattern="4c 6b e8 5c 4e 8d b4 2b 30 ab 07 01 48 b8 80 07 00 00 38 04 00 00 4a 89 84 2b 80 ab 07 01 42 c7 84 2b 88 ab 07 01" At="0xe" />
            <Line Type="bytes" Address="0xdbeb86" Value="b9000500009085c97426bad002000090" Pattern="48 8b 00 48 85 c0 74 30 8b 8b b8 00 00 00 85 c9 74 26 8b 93 bc 00 00 00 85 d2 74 1c c5 f9 6e c2" At="0x8" />
            <Line Type="bytes" Address="0xd9154d" Value="b8000500009090b9d00200009090" Pattern="05 c6 07 79 00 48 8b 00 48 8b 80 b8 00 00 00 48 89 c1 48 c1 e9 20 c5 f9 6e c0 c5 f9 6e c9" At="0x8" />
            <Line Type="bytes" Address="0xd91983" Value="b8000500009090b9d00200009090" Pattern="05 90 03 79 00 48 8b 00 48 8b 80 b8 00 00 00 48 89 c1 48 c1 e9 20 c5 f9 6e c0 c5 f9 6e c9" At="0x8" />
            <Line Type="bytes" Address="0xd9099a" Value="b800050000909085c0740bb9d00200009090" Pattern="05 79 13 79 00 48 8b 00 48 8b 80 b8 00 00 00 85 c0 74 0b 48 89 c1 48 c1 e9 20 85 c9 75 14 48 8d 05 d9" At="0x8" />
        </PatchList>
    </Metadata>
    <Metadata Title="Sengoku Basara 4 Sumeragi" Name="Resolution Patch - 480p" Note="The 540p patch with 854x480 instead of 960x540 (bsr-android-reso2): back buffer, screen size, default view sizes and display-mode table at 854x480, the screen viewport at 1280x720 so the 2D layer is laid out as at 720p; the runtime fits the HUD and the full-screen copies and leaves out motion blur. Experimental: light on the GPU, the picture is soft; the intro movie keeps its render target (bsr-android-moviefix)." Author="bsr-android-reso" PatchVer="1.0" AppVer="01.02" AppElf="eboot.bin" isEnabled="false" Validation="bsr-device-resolution">
        <PatchList>
            <Line Type="bytes" Address="0xdbc322" Value="56030000" Pattern="41 c7 45 28 0b 00 00 00 41 8b 45 20 66 a9 06 04 74 65 a8 04 74 18 41 c7 85 b8 00 00 00 80 07 00 00 41 c7 85 bc 00 00 00 38 04 00 00 eb 3e f6 c4 04 74 18 41 c7 85 b8 00 00 00 40 06 00 00 41 c7 85 bc 00 00 00 84 03 00 00 eb 21 a8 02 74 0c 48 b8 00 05 00 00 d0 02 00 00 eb 0a 48 b8 80 07 00 00 38 04 00 00 49 89 85 b8 00 00 00 41 c7 85 f4" At="0x1d" />
            <Line Type="bytes" Address="0xdbc32d" Value="e0010000" Pattern="41 c7 45 28 0b 00 00 00 41 8b 45 20 66 a9 06 04 74 65 a8 04 74 18 41 c7 85 b8 00 00 00 80 07 00 00 41 c7 85 bc 00 00 00 38 04 00 00 eb 3e f6 c4 04 74 18 41 c7 85 b8 00 00 00 40 06 00 00 41 c7 85 bc 00 00 00 84 03 00 00 eb 21 a8 02 74 0c 48 b8 00 05 00 00 d0 02 00 00 eb 0a 48 b8 80 07 00 00 38 04 00 00 49 89 85 b8 00 00 00 41 c7 85 f4" At="0x28" />
            <Line Type="bytes" Address="0xdbc33f" Value="56030000" Pattern="41 c7 45 28 0b 00 00 00 41 8b 45 20 66 a9 06 04 74 65 a8 04 74 18 41 c7 85 b8 00 00 00 80 07 00 00 41 c7 85 bc 00 00 00 38 04 00 00 eb 3e f6 c4 04 74 18 41 c7 85 b8 00 00 00 40 06 00 00 41 c7 85 bc 00 00 00 84 03 00 00 eb 21 a8 02 74 0c 48 b8 00 05 00 00 d0 02 00 00 eb 0a 48 b8 80 07 00 00 38 04 00 00 49 89 85 b8 00 00 00 41 c7 85 f4" At="0x3a" />
            <Line Type="bytes" Address="0xdbc34a" Value="e0010000" Pattern="41 c7 45 28 0b 00 00 00 41 8b 45 20 66 a9 06 04 74 65 a8 04 74 18 41 c7 85 b8 00 00 00 80 07 00 00 41 c7 85 bc 00 00 00 38 04 00 00 eb 3e f6 c4 04 74 18 41 c7 85 b8 00 00 00 40 06 00 00 41 c7 85 bc 00 00 00 84 03 00 00 eb 21 a8 02 74 0c 48 b8 00 05 00 00 d0 02 00 00 eb 0a 48 b8 80 07 00 00 38 04 00 00 49 89 85 b8 00 00 00 41 c7 85 f4" At="0x45" />
            <Line Type="bytes" Address="0xdbc356" Value="56030000e0010000" Pattern="41 c7 45 28 0b 00 00 00 41 8b 45 20 66 a9 06 04 74 65 a8 04 74 18 41 c7 85 b8 00 00 00 80 07 00 00 41 c7 85 bc 00 00 00 38 04 00 00 eb 3e f6 c4 04 74 18 41 c7 85 b8 00 00 00 40 06 00 00 41 c7 85 bc 00 00 00 84 03 00 00 eb 21 a8 02 74 0c 48 b8 00 05 00 00 d0 02 00 00 eb 0a 48 b8 80 07 00 00 38 04 00 00 49 89 85 b8 00 00 00 41 c7 85 f4" At="0x51" />
            <Line Type="bytes" Address="0xdbc362" Value="56030000e0010000" Pattern="41 c7 45 28 0b 00 00 00 41 8b 45 20 66 a9 06 04 74 65 a8 04 74 18 41 c7 85 b8 00 00 00 80 07 00 00 41 c7 85 bc 00 00 00 38 04 00 00 eb 3e f6 c4 04 74 18 41 c7 85 b8 00 00 00 40 06 00 00 41 c7 85 bc 00 00 00 84 03 00 00 eb 21 a8 02 74 0c 48 b8 00 05 00 00 d0 02 00 00 eb 0a 48 b8 80 07 00 00 38 04 00 00 49 89 85 b8 00 00 00 41 c7 85 f4" At="0x5d" />
            <Line Type="bytes" Address="0xdbd21d" Value="56030000" Pattern="c7 43 48 00 00 00 00 c7 83 c0 00 00 00 80 07 00 00 c7 83 c4 00 00 00 38 04 00 00 c7 83 f4 00 00 00 00 00 00 00" At="0xd" />
            <Line Type="bytes" Address="0xdbd227" Value="e0010000" Pattern="c7 43 48 00 00 00 00 c7 83 c0 00 00 00 80 07 00 00 c7 83 c4 00 00 00 38 04 00 00 c7 83 f4 00 00 00 00 00 00 00" At="0x17" />
            <Line Type="bytes" Address="0xdbd28a" Value="56030000" Pattern="c7 83 e8 00 00 00 00 00 80 3f c7 83 f0 00 00 00 00 00 00 00 44 89 73 20 c7 83 80 79 06 01 00 00 70 42 c7 83 b8 00 00 00 80 07 00 00 c7 83 bc 00 00 00 38 04 00 00" At="0x28" />
            <Line Type="bytes" Address="0xdbd294" Value="e0010000" Pattern="c7 83 e8 00 00 00 00 00 80 3f c7 83 f0 00 00 00 00 00 00 00 44 89 73 20 c7 83 80 79 06 01 00 00 70 42 c7 83 b8 00 00 00 80 07 00 00 c7 83 bc 00 00 00 38 04 00 00" At="0x32" />
            <Line Type="bytes" Address="0x1a89b" Value="56030000e0010000" Pattern="c7 83 1c 04 00 00 00 00 00 00 c7 83 20 04 00 00 00 00 80 3f c7 83 24 04 00 00 00 00 80 3f c7 83 28 04 00 00 00 00 80 3f c7 83 2c 04 00 00 00 00 00 00 c7 43 38 01 00 00 00 48 b8 00 05 00 00 d0 02 00 00 48 89 43 30 48 89" At="0x3b" />
            <Line Type="bytes" Address="0x1a9d1" Value="56030000e0010000" Pattern="c7 83 1c 04 00 00 00 00 00 00 c7 83 20 04 00 00 00 00 80 3f c7 83 24 04 00 00 00 00 80 3f c7 83 28 04 00 00 00 00 80 3f c7 83 2c 04 00 00 00 00 00 00 c7 43 38 01 00 00 00 48 b8 00 05 00 00 d0 02 00 00 48 89 43 30 48 83" At="0x3b" />
            <Line Type="bytes" Address="0xdb51d0" Value="56030000e0010000" Pattern="48 89 fb e8 38 a8 cb ff 48 8d 05 c1 47 63 00 48 83 c0 10 48 89 03 48 c7 43 14 00 00 00 00 48 b8 00 05 00 00 d0 02 00 00 48 89 43 1c c7 83" At="0x20" />
            <Line Type="bytes" Address="0xd97289" Value="56030000e0010000" Pattern="c7 43 28 00 00 70 42 c6 43 2c 00 48 8d 05 a7 aa 78 00 48 8b 00 48 85 c0 74 16 48 8b 80 b8 00 00 00 48 89 c1 48 c1 e9 20 89 43 30 89 4b 34 eb 0e 48 b8 00 05 00 00 d0 02 00 00 48 89 43 30 c7 43" At="0x32" />
            <Line Type="bytes" Address="0xdbcaff" Value="56030000" Pattern="c7 83 30 07 08 01 01 00 00 00 4c 8d b3 30 ab 07 01 c7 83 80 ab 07 01 00 05 00 00 c7 83 84 ab 07 01 d0 02 00 00 c7 83 88 ab 07 01 48 e1 6f 42 48" At="0x17" />
            <Line Type="bytes" Address="0xdbcb09" Value="e0010000" Pattern="c7 83 30 07 08 01 01 00 00 00 4c 8d b3 30 ab 07 01 c7 83 80 ab 07 01 00 05 00 00 c7 83 84 ab 07 01 d0 02 00 00 c7 83 88 ab 07 01 48 e1 6f 42 48" At="0x21" />
            <Line Type="bytes" Address="0xdbcb7b" Value="56030000e0010000" Pattern="4c 6b e8 5c 4e 8d b4 2b 30 ab 07 01 48 b8 40 06 00 00 84 03 00 00 4a 89 84 2b 80 ab 07 01 42 c7 84 2b 88 ab 07 01" At="0xe" />
            <Line Type="bytes" Address="0xdbcbeb" Value="56030000e0010000" Pattern="4c 6b e8 5c 4e 8d b4 2b 30 ab 07 01 48 b8 80 07 00 00 38 04 00 00 4a 89 84 2b 80 ab 07 01 42 c7 84 2b 88 ab 07 01" At="0xe" />
            <Line Type="bytes" Address="0xdbeb86" Value="b9000500009085c97426bad002000090" Pattern="48 8b 00 48 85 c0 74 30 8b 8b b8 00 00 00 85 c9 74 26 8b 93 bc 00 00 00 85 d2 74 1c c5 f9 6e c2" At="0x8" />
            <Line Type="bytes" Address="0xd9154d" Value="b8000500009090b9d00200009090" Pattern="05 c6 07 79 00 48 8b 00 48 8b 80 b8 00 00 00 48 89 c1 48 c1 e9 20 c5 f9 6e c0 c5 f9 6e c9" At="0x8" />
            <Line Type="bytes" Address="0xd91983" Value="b8000500009090b9d00200009090" Pattern="05 90 03 79 00 48 8b 00 48 8b 80 b8 00 00 00 48 89 c1 48 c1 e9 20 c5 f9 6e c0 c5 f9 6e c9" At="0x8" />
            <Line Type="bytes" Address="0xd9099a" Value="b800050000909085c0740bb9d00200009090" Pattern="05 79 13 79 00 48 8b 00 48 8b 80 b8 00 00 00 85 c0 74 0b 48 89 c1 48 c1 e9 20 85 c9 75 14 48 8d 05 d9" At="0x8" />
            <!-- bsr-android-moviefix (from B4S-Android's 480p/360p patches, GPL-2.0-or-later): the size-fitting loop of a new render target skips targets whose flag byte has none of 0x3e, so the intro movie's target keeps its size below 540p instead of coming out empty (white) -->
            <Line Type="bytes" Address="0xd51736" Value="f645d83e745590909090" Pattern="49 b9 00 00 00 00 c0 ff 03 00 48 bf 00 00 00 00 00 00 f8 7f eb 3f 66 2e 0f 1f 84 00 00 00 00 00" At="0x16" />
            <Line Type="bytes" Address="0xd51784" Value="77b0" Pattern="dc 4c 89 45 d4 4c 89 c3 48 c1 eb 26 81 e3 ff 1f 00 00 39 cb 77 ba" At="0x14" />
            <Line Type="bytes" Address="0xd5178f" Value="77a5" Pattern="4c 89 c3 48 c1 eb 33 39 d3 77 af 44 89 c6 c1 ee 1c 4c" At="0x9" />
        </PatchList>
    </Metadata>
    <Metadata Title="Sengoku Basara 4 Sumeragi" Name="Resolution Patch - 360p" Note="The 540p patch with 640x360 instead of 960x540 (bsr-android-reso2): back buffer, screen size, default view sizes and display-mode table at 640x360, the screen viewport at 1280x720 so the 2D layer is laid out as at 720p; the runtime fits the HUD and the full-screen copies and leaves out motion blur. Super Low Resolution: the lightest on the GPU, the picture is very soft; the intro movie keeps its render target (bsr-android-moviefix)." Author="bsr-android-reso" PatchVer="1.0" AppVer="01.02" AppElf="eboot.bin" isEnabled="false" Validation="bsr-device-resolution">
        <PatchList>
            <Line Type="bytes" Address="0xdbc322" Value="80020000" Pattern="41 c7 45 28 0b 00 00 00 41 8b 45 20 66 a9 06 04 74 65 a8 04 74 18 41 c7 85 b8 00 00 00 80 07 00 00 41 c7 85 bc 00 00 00 38 04 00 00 eb 3e f6 c4 04 74 18 41 c7 85 b8 00 00 00 40 06 00 00 41 c7 85 bc 00 00 00 84 03 00 00 eb 21 a8 02 74 0c 48 b8 00 05 00 00 d0 02 00 00 eb 0a 48 b8 80 07 00 00 38 04 00 00 49 89 85 b8 00 00 00 41 c7 85 f4" At="0x1d" />
            <Line Type="bytes" Address="0xdbc32d" Value="68010000" Pattern="41 c7 45 28 0b 00 00 00 41 8b 45 20 66 a9 06 04 74 65 a8 04 74 18 41 c7 85 b8 00 00 00 80 07 00 00 41 c7 85 bc 00 00 00 38 04 00 00 eb 3e f6 c4 04 74 18 41 c7 85 b8 00 00 00 40 06 00 00 41 c7 85 bc 00 00 00 84 03 00 00 eb 21 a8 02 74 0c 48 b8 00 05 00 00 d0 02 00 00 eb 0a 48 b8 80 07 00 00 38 04 00 00 49 89 85 b8 00 00 00 41 c7 85 f4" At="0x28" />
            <Line Type="bytes" Address="0xdbc33f" Value="80020000" Pattern="41 c7 45 28 0b 00 00 00 41 8b 45 20 66 a9 06 04 74 65 a8 04 74 18 41 c7 85 b8 00 00 00 80 07 00 00 41 c7 85 bc 00 00 00 38 04 00 00 eb 3e f6 c4 04 74 18 41 c7 85 b8 00 00 00 40 06 00 00 41 c7 85 bc 00 00 00 84 03 00 00 eb 21 a8 02 74 0c 48 b8 00 05 00 00 d0 02 00 00 eb 0a 48 b8 80 07 00 00 38 04 00 00 49 89 85 b8 00 00 00 41 c7 85 f4" At="0x3a" />
            <Line Type="bytes" Address="0xdbc34a" Value="68010000" Pattern="41 c7 45 28 0b 00 00 00 41 8b 45 20 66 a9 06 04 74 65 a8 04 74 18 41 c7 85 b8 00 00 00 80 07 00 00 41 c7 85 bc 00 00 00 38 04 00 00 eb 3e f6 c4 04 74 18 41 c7 85 b8 00 00 00 40 06 00 00 41 c7 85 bc 00 00 00 84 03 00 00 eb 21 a8 02 74 0c 48 b8 00 05 00 00 d0 02 00 00 eb 0a 48 b8 80 07 00 00 38 04 00 00 49 89 85 b8 00 00 00 41 c7 85 f4" At="0x45" />
            <Line Type="bytes" Address="0xdbc356" Value="8002000068010000" Pattern="41 c7 45 28 0b 00 00 00 41 8b 45 20 66 a9 06 04 74 65 a8 04 74 18 41 c7 85 b8 00 00 00 80 07 00 00 41 c7 85 bc 00 00 00 38 04 00 00 eb 3e f6 c4 04 74 18 41 c7 85 b8 00 00 00 40 06 00 00 41 c7 85 bc 00 00 00 84 03 00 00 eb 21 a8 02 74 0c 48 b8 00 05 00 00 d0 02 00 00 eb 0a 48 b8 80 07 00 00 38 04 00 00 49 89 85 b8 00 00 00 41 c7 85 f4" At="0x51" />
            <Line Type="bytes" Address="0xdbc362" Value="8002000068010000" Pattern="41 c7 45 28 0b 00 00 00 41 8b 45 20 66 a9 06 04 74 65 a8 04 74 18 41 c7 85 b8 00 00 00 80 07 00 00 41 c7 85 bc 00 00 00 38 04 00 00 eb 3e f6 c4 04 74 18 41 c7 85 b8 00 00 00 40 06 00 00 41 c7 85 bc 00 00 00 84 03 00 00 eb 21 a8 02 74 0c 48 b8 00 05 00 00 d0 02 00 00 eb 0a 48 b8 80 07 00 00 38 04 00 00 49 89 85 b8 00 00 00 41 c7 85 f4" At="0x5d" />
            <Line Type="bytes" Address="0xdbd21d" Value="80020000" Pattern="c7 43 48 00 00 00 00 c7 83 c0 00 00 00 80 07 00 00 c7 83 c4 00 00 00 38 04 00 00 c7 83 f4 00 00 00 00 00 00 00" At="0xd" />
            <Line Type="bytes" Address="0xdbd227" Value="68010000" Pattern="c7 43 48 00 00 00 00 c7 83 c0 00 00 00 80 07 00 00 c7 83 c4 00 00 00 38 04 00 00 c7 83 f4 00 00 00 00 00 00 00" At="0x17" />
            <Line Type="bytes" Address="0xdbd28a" Value="80020000" Pattern="c7 83 e8 00 00 00 00 00 80 3f c7 83 f0 00 00 00 00 00 00 00 44 89 73 20 c7 83 80 79 06 01 00 00 70 42 c7 83 b8 00 00 00 80 07 00 00 c7 83 bc 00 00 00 38 04 00 00" At="0x28" />
            <Line Type="bytes" Address="0xdbd294" Value="68010000" Pattern="c7 83 e8 00 00 00 00 00 80 3f c7 83 f0 00 00 00 00 00 00 00 44 89 73 20 c7 83 80 79 06 01 00 00 70 42 c7 83 b8 00 00 00 80 07 00 00 c7 83 bc 00 00 00 38 04 00 00" At="0x32" />
            <Line Type="bytes" Address="0x1a89b" Value="8002000068010000" Pattern="c7 83 1c 04 00 00 00 00 00 00 c7 83 20 04 00 00 00 00 80 3f c7 83 24 04 00 00 00 00 80 3f c7 83 28 04 00 00 00 00 80 3f c7 83 2c 04 00 00 00 00 00 00 c7 43 38 01 00 00 00 48 b8 00 05 00 00 d0 02 00 00 48 89 43 30 48 89" At="0x3b" />
            <Line Type="bytes" Address="0x1a9d1" Value="8002000068010000" Pattern="c7 83 1c 04 00 00 00 00 00 00 c7 83 20 04 00 00 00 00 80 3f c7 83 24 04 00 00 00 00 80 3f c7 83 28 04 00 00 00 00 80 3f c7 83 2c 04 00 00 00 00 00 00 c7 43 38 01 00 00 00 48 b8 00 05 00 00 d0 02 00 00 48 89 43 30 48 83" At="0x3b" />
            <Line Type="bytes" Address="0xdb51d0" Value="8002000068010000" Pattern="48 89 fb e8 38 a8 cb ff 48 8d 05 c1 47 63 00 48 83 c0 10 48 89 03 48 c7 43 14 00 00 00 00 48 b8 00 05 00 00 d0 02 00 00 48 89 43 1c c7 83" At="0x20" />
            <Line Type="bytes" Address="0xd97289" Value="8002000068010000" Pattern="c7 43 28 00 00 70 42 c6 43 2c 00 48 8d 05 a7 aa 78 00 48 8b 00 48 85 c0 74 16 48 8b 80 b8 00 00 00 48 89 c1 48 c1 e9 20 89 43 30 89 4b 34 eb 0e 48 b8 00 05 00 00 d0 02 00 00 48 89 43 30 c7 43" At="0x32" />
            <Line Type="bytes" Address="0xdbcaff" Value="80020000" Pattern="c7 83 30 07 08 01 01 00 00 00 4c 8d b3 30 ab 07 01 c7 83 80 ab 07 01 00 05 00 00 c7 83 84 ab 07 01 d0 02 00 00 c7 83 88 ab 07 01 48 e1 6f 42 48" At="0x17" />
            <Line Type="bytes" Address="0xdbcb09" Value="68010000" Pattern="c7 83 30 07 08 01 01 00 00 00 4c 8d b3 30 ab 07 01 c7 83 80 ab 07 01 00 05 00 00 c7 83 84 ab 07 01 d0 02 00 00 c7 83 88 ab 07 01 48 e1 6f 42 48" At="0x21" />
            <Line Type="bytes" Address="0xdbcb7b" Value="8002000068010000" Pattern="4c 6b e8 5c 4e 8d b4 2b 30 ab 07 01 48 b8 40 06 00 00 84 03 00 00 4a 89 84 2b 80 ab 07 01 42 c7 84 2b 88 ab 07 01" At="0xe" />
            <Line Type="bytes" Address="0xdbcbeb" Value="8002000068010000" Pattern="4c 6b e8 5c 4e 8d b4 2b 30 ab 07 01 48 b8 80 07 00 00 38 04 00 00 4a 89 84 2b 80 ab 07 01 42 c7 84 2b 88 ab 07 01" At="0xe" />
            <Line Type="bytes" Address="0xdbeb86" Value="b9000500009085c97426bad002000090" Pattern="48 8b 00 48 85 c0 74 30 8b 8b b8 00 00 00 85 c9 74 26 8b 93 bc 00 00 00 85 d2 74 1c c5 f9 6e c2" At="0x8" />
            <Line Type="bytes" Address="0xd9154d" Value="b8000500009090b9d00200009090" Pattern="05 c6 07 79 00 48 8b 00 48 8b 80 b8 00 00 00 48 89 c1 48 c1 e9 20 c5 f9 6e c0 c5 f9 6e c9" At="0x8" />
            <Line Type="bytes" Address="0xd91983" Value="b8000500009090b9d00200009090" Pattern="05 90 03 79 00 48 8b 00 48 8b 80 b8 00 00 00 48 89 c1 48 c1 e9 20 c5 f9 6e c0 c5 f9 6e c9" At="0x8" />
            <Line Type="bytes" Address="0xd9099a" Value="b800050000909085c0740bb9d00200009090" Pattern="05 79 13 79 00 48 8b 00 48 8b 80 b8 00 00 00 85 c0 74 0b 48 89 c1 48 c1 e9 20 85 c9 75 14 48 8d 05 d9" At="0x8" />
            <!-- bsr-android-moviefix (from B4S-Android's 480p/360p patches, GPL-2.0-or-later): the size-fitting loop of a new render target skips targets whose flag byte has none of 0x3e, so the intro movie's target keeps its size below 540p instead of coming out empty (white) -->
            <Line Type="bytes" Address="0xd51736" Value="f645d83e745590909090" Pattern="49 b9 00 00 00 00 c0 ff 03 00 48 bf 00 00 00 00 00 00 f8 7f eb 3f 66 2e 0f 1f 84 00 00 00 00 00" At="0x16" />
            <Line Type="bytes" Address="0xd51784" Value="77b0" Pattern="dc 4c 89 45 d4 4c 89 c3 48 c1 eb 26 81 e3 ff 1f 00 00 39 cb 77 ba" At="0x14" />
            <Line Type="bytes" Address="0xd5178f" Value="77a5" Pattern="4c 89 c3 48 c1 eb 33 39 d3 77 af 44 89 c6 c1 ee 1c 4c" At="0x9" />
        </PatchList>
    </Metadata>
</Patch>
'''
ADAPTIVE = '''<?xml version="1.0" encoding="utf-8"?>
<!-- bsr-android: the game's icon over a blurred copy of itself (bsr_assets) -->
<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">
    <background android:drawable="@drawable/ic_bsr_background" />
    <foreground android:drawable="@drawable/ic_bsr_foreground" />
</adaptive-icon>
'''
AVATAR_OLD = re.compile(r'            Text\("[A-Z]", color = LauncherColors\.textPrimary, fontSize = 16\.sp, fontWeight = FontWeight\.Bold\)\n')
# gow3_android's own files (git HEAD) for the launcher layout and settings the DmC patch changed.
RESTORE = ['feature/home/HomeScreen.kt', 'ui/LauncherScreen.kt', 'ui/components/LauncherComponents.kt',
           'feature/firstrun/FirstRunScreen.kt', 'data/model/LaunchParams.kt', 'game/TouchControllerOverlay.java']
# GoW3's gold and parchment -> the DmC launcher's red and black (same map as dmc_android_patch.py).
THEME_HEX = {'c6ad76': 'e0463c', 'b8172b': 'a8141a', '8c0d1a': '7a0c10', 'e8dfc9': 'f1eeea', '8e9097': '8f8d96',
             '29120f': '1c0a0b', '0d0a07': '09080a', '12100d': '121116', '171411': '17161b'}
# bsr-android-theme: Sengoku Basara over the whole launcher (after the red map above): Date
# Masamune's gold for accents, the logo's red for highlights, deep night-sky navy for surfaces;
# every colour literal (0xAARRGGBB, #RRGGBB, #AARRGGBB) in the copied launcher's code and resources.
VERGIL_HEX = {'e0463c': 'e8b02a', 'c6ad76': 'e8b02a', 'e8b34c': 'f2c94c', 'a8141a': 'd81e2a', '6e0e1a': '1c2f6e',
              '7a0c10': '23408f', 'e38288': '8fb4f2', 'f1eeea': 'eef1fa', '8f8d96': '8f95ab', '8e9097': '8f95ab',
              'bdb2a8': 'b9c0d6', '8a8078': '7a8199', '1c0a0b': '0c0f24', '29120f': '0c0f24', '14100e': '090b1a',
              '09080a': '06070f', '0d0a07': '06070f', '121116': '10142e', '12100d': '10142e', '17161b': '161b3a',
              '171411': '161b3a'}
VERGIL_RE = re.compile(r'(0x[0-9A-Fa-f]{2}|#[0-9A-Fa-f]{2}(?=[0-9A-Fa-f]{6}\b)|#)([0-9A-Fa-f]{6})\b')


# bsr-android-dlccard: the DLC card on the patch page (feature/mods/DlcCard_bsr.kt).
DLC_CARD_KT = r'''package com.gow3.android.feature.mods

// bsr-android-dlccard: the DLC card on the patch page. "Update DLC" looks for DLC next to and
// inside the game folder (and in folders the player picked with "Choose DLC folder"), shows what
// it found and writes gow3data/dlc.env (GOW3_ADDCONT_DIR) for run-bionic.sh. The runtime loads
// them at the next start: extracted packages (sce_sys/param.sfo) and DLC data files merged into a
// folder. Nothing is downloaded and no licence is checked. Generated by bsr_launcher.py.

import android.content.Context
import android.net.Uri
import android.provider.DocumentsContract
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.layout.Row
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.gow3.android.core.settings.GamePrefs
import com.gow3.android.core.settings.Gow3Settings
import com.gow3.android.data.Gow3Data
import com.gow3.android.data.model.GameSfo
import com.gow3.android.ui.components.ActionButton
import com.gow3.android.ui.components.LauncherColors
import java.io.File
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

internal object BsrDlc {
    private const val TITLE = "CUSA01159"
    private const val KEY_DIRS = "bsr_dlc_dirs"

    /** DLC data files (one per DLC) that may sit merged in a folder, by entitlement label. */
    private val MERGED = listOf(
        "DLCXBGMXXXXXX000" to "dlc_bgm000.dlcp",
        "DLCXBGMXXXXXX001" to "dlc_bgm001.dlcp",
        "DLCXBGMXXXXXX002" to "dlc_bgm002.dlcp",
        "DLCXBGMXXXXXX003" to "dlc_bgm003.dlcp",
        "DLCXBGMXXXXXX004" to "dlc_bgm004.dlcp",
        "DLCXBGMXXXXXX005" to "dlc_bgm005.dlcp",
        "DLCXBGMXXXXXX006" to "dlc_bgm006.dlcp",
        "DLCXBGMXXXXXX007" to "dlc_bgm007.dlcp",
        "DLCXBGMXXXXXX008" to "dlc_bgm008.dlcp",
        "DLCXBGMXXXXXX009" to "dlc_bgm009.dlcp",
        "DLCXBGMXXXXXX010" to "dlc_bgm010.dlcp",
        "DLCXBGMXXXXXX011" to "dlc_bgm011.dlcp",
        "DLCXBGMXXXXXX012" to "dlc_bgm012.dlcp",
        "DLCXBGMXXXXXX013" to "dlc_bgm013.dlcp",
        "DLCXBGMXXXXXX014" to "dlc_bgm014.dlcp",
        "DLCXBGMXXXXXX015" to "dlc_bgm015.dlcp",
        "DLCXBGMXXXXXX016" to "dlc_bgm016.dlcp",
        "DLCXBGMXXXXXX017" to "dlc_bgm017.dlcp",
        "DLCXBGMXXXXXX018" to "dlc_bgm018.dlcp",
        "DLCXBGMXXXXXX019" to "dlc_bgm019.dlcp",
        "DLCXBGMXXXXXX020" to "dlc_bgm020.dlcp",
        "DLCXBGMXXXXXX021" to "dlc_bgm021.dlcp",
        "DLCXBGMXXXXXX022" to "dlc_bgm022.dlcp",
        "DLCXBGMXXXXXX024" to "dlc_bgm024.dlcp",
        "PLCOS00003XXX000" to "cos_pl000_03.dlcp",
        "PLCOS00004XXX007" to "cos_pl000_04.dlcp",
        "PLCOS00008XXX009" to "cos_pl000_08.dlcp",
        "PLCOS00103XXX001" to "cos_pl001_03.dlcp",
        "PLCOS00106XXX016" to "cos_pl001_06.dlcp",
        "PLCOS00203XXX002" to "cos_pl002_03.dlcp",
        "PLCOS00205XXX010" to "cos_pl002_05.dlcp",
        "PLCOS00303XXX003" to "cos_pl003_03.dlcp",
        "PLCOS00305XXX017" to "cos_pl003_05.dlcp",
        "PLCOS00306XXX026" to "cos_pl003_06.dlcp",
        "PLCOS00404XXX018" to "cos_pl004_04.dlcp",
        "PLCOS00604XXX021" to "cos_pl006_04.dlcp",
        "PLCOS00704XXX011" to "cos_pl007_04.dlcp",
        "PLCOS01603XXX008" to "cos_pl016_03.dlcp",
        "PLCOS02104XXX028" to "cos_pl021_04.dlcp",
        "PLCOS02305XXX019" to "cos_pl023_05.dlcp",
        "PLCOS02804XXX020" to "cos_pl028_04.dlcp",
        "PLCOS03004XXX014" to "cos_pl030_04.dlcp",
        "PLCOS03104XXX015" to "cos_pl031_04.dlcp",
        "PLCOS03303XXX004" to "cos_pl033_03.dlcp",
        "PLCOS03305XXX022" to "cos_pl033_05.dlcp",
        "PLCOS03403XXX005" to "cos_pl034_03.dlcp",
        "PLCOS03405XXX013" to "cos_pl034_05.dlcp",
        "PLCOS03504XXX023" to "cos_pl035_04.dlcp",
        "PLCOS03703XXX006" to "cos_pl037_03.dlcp",
        "PLCOS03706XXX024" to "cos_pl037_06.dlcp",
        "PLCOS03707XXX012" to "cos_pl037_07.dlcp",
        "PLCOS03804XXX025" to "cos_pl038_04.dlcp",
        "PLCOS03904XXX029" to "cos_pl039_04.dlcp",
        "PLCOS04104XXX027" to "cos_pl041_04.dlcp",
    )

    data class Found(val label: String, val folder: File)

    fun envFile(context: Context): File = File(Gow3Data.root(context), "dlc.env")

    fun pickedFolders(prefs: GamePrefs): List<File> =
        (prefs.raw.getString(KEY_DIRS, null) ?: "").split('\n').filter { it.isNotBlank() }.map(::File)

    private fun roots(prefs: GamePrefs, extra: File?): List<File> {
        if (extra != null) {
            val kept = (pickedFolders(prefs).map { it.path } + extra.path).distinct()
            prefs.raw.edit().putString(KEY_DIRS, kept.joinToString("\n")).apply()
        }
        val game = prefs.gameDir()?.takeIf { it.isNotBlank() }?.let(::File)
        val parent = game?.absoluteFile?.parentFile
        val list = listOfNotNull(parent?.let { File(it, "addcont") }, parent, game) + pickedFolders(prefs)
        return list.filter { it.isDirectory }.distinctBy { it.absolutePath }
    }

    private fun packages(dir: File, out: MutableMap<String, Found>) {
        dir.listFiles()?.filter { it.isDirectory }?.forEach { pkg ->
            val sfo = GameSfo.read(File(pkg, "sce_sys/param.sfo")) ?: return@forEach
            val cid = sfo["CONTENT_ID"] ?: return@forEach
            val category = sfo["CATEGORY"]
            if (category != null && !category.startsWith("ac")) return@forEach
            if (cid.length < 36) return@forEach
            val label = cid.substring(20, 36)
            if (!out.containsKey(label)) out[label] = Found(label, pkg)
        }
    }

    private fun scan(roots: List<File>): List<Found> {
        val out = LinkedHashMap<String, Found>()
        for (root in roots) {
            packages(root, out)
            packages(File(root, TITLE), out)
            for ((label, file) in MERGED) {
                if (out.containsKey(label)) continue
                when {
                    File(root, file).isFile -> out[label] = Found(label, root)
                    File(File(root, label), file).isFile -> out[label] = Found(label, File(root, label))
                }
            }
        }
        return out.values.toList()
    }

    /** Scans and writes gow3data/dlc.env; returns what the next start will load. */
    fun update(context: Context, prefs: GamePrefs, extra: File? = null): List<Found> {
        val roots = roots(prefs, extra)
        val found = scan(roots)
        val env = envFile(context)
        env.parentFile?.mkdirs()
        val dirs = roots.joinToString(":") { it.absolutePath }.replace("'", "'\\''")
        env.writeText("# Written by the launcher's DLC card (Update DLC): ${found.size} DLC found\n" +
            "GOW3_ADDCONT_DIR='$dirs'\n")
        return found
    }

    /** Tree URI from the folder picker -> its path on the phone's storage. */
    fun treePath(uri: Uri): File? {
        val id = runCatching { DocumentsContract.getTreeDocumentId(uri) }.getOrNull() ?: return null
        val volume = id.substringBefore(':')
        val path = id.substringAfter(':', "")
        val base = if (volume.equals("primary", ignoreCase = true)) "/storage/emulated/0" else "/storage/$volume"
        return File(if (path.isEmpty()) base else "$base/$path").takeIf { it.isDirectory }
    }
}

@Composable
internal fun BsrDlcCard() {
    val context = LocalContext.current
    val prefs = remember(context) { GamePrefs(context) }
    var found by remember { mutableStateOf<List<BsrDlc.Found>?>(null) }
    var busy by remember { mutableStateOf(false) }
    var message by remember { mutableStateOf<String?>(null) }
    val scope = rememberCoroutineScope()

    fun refresh(extra: File?) {
        busy = true
        scope.launch {
            val result = withContext(Dispatchers.IO) { runCatching { BsrDlc.update(context, prefs, extra) } }
            result.onSuccess {
                found = it
                message = if (it.isEmpty()) "No DLC found. Put the DLC folders in \"addcont\" next to the game " +
                    "folder, or merge the DLC files into the game folder, then tap Update DLC again."
                else "${it.size} DLC ready. They load the next time you start the game."
            }.onFailure { message = "DLC scan failed: ${it.message}" }
            busy = false
        }
    }
    val picker = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocumentTree()) { uri ->
        if (uri != null) {
            val dir = BsrDlc.treePath(uri)
            if (dir == null) message = "This folder can't be used. Pick a folder on the phone's storage or SD card."
            else refresh(dir)
        }
    }
    LaunchedEffect(Unit) { refresh(null) }

    Surface(color = LauncherColors.surface, shape = RoundedCornerShape(12.dp),
        border = BorderStroke(1.dp, LauncherColors.gold.copy(alpha = 0.35f))) {
        Column(Modifier.fillMaxWidth().padding(14.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Text("DLC", color = LauncherColors.gold, fontSize = 14.sp, fontWeight = FontWeight.SemiBold)
            val list = found
            Text(when {
                busy -> "Looking for DLC..."
                list == null -> "Not checked yet"
                list.isEmpty() -> "No DLC loaded"
                else -> "${list.size} DLC: " + list.joinToString(", ") { it.label }
            }, color = LauncherColors.textPrimary, fontSize = 12.sp, lineHeight = 17.sp)
            message?.let { Text(it, color = LauncherColors.textMuted, fontSize = 12.sp, lineHeight = 17.sp) }
            ActionButton("UPDATE DLC", primary = true) { if (!busy) refresh(null) }
            ActionButton("CHOOSE DLC FOLDER", primary = false) { if (!busy) picker.launch(null) }
        }
    }
}
// bsr-android-shadows3: switches on the patch page, kept in dmc.ini (default on). OFF: run-bionic.sh
// leaves out those draws (GOW3_SKIP_SHADERS); takes effect at the next start.
//   dmc_shadows      the shadow maps (bsr-android-shadows2)
//   bsr_motion_blur  the full-screen motion blur pass (bsr-android-mblur)
@Composable
internal fun BsrToggleCard(key: String, title: String, description: String, default: Boolean = true) {
    val context = LocalContext.current
    var on by remember { mutableStateOf(default) }
    var busy by remember { mutableStateOf(true) }
    var message by remember { mutableStateOf<String?>(null) }
    val scope = rememberCoroutineScope()
    LaunchedEffect(key) {
        on = withContext(Dispatchers.IO) {
            when (val v = Gow3Settings.read(Gow3Data.config(context))[key]) { null, "" -> default; else -> v != "0" }
        }
        busy = false
    }
    Surface(color = LauncherColors.surface, shape = RoundedCornerShape(12.dp),
        border = BorderStroke(1.dp, LauncherColors.gold.copy(alpha = 0.35f))) {
        Column(Modifier.fillMaxWidth().padding(14.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
            Text(title, color = LauncherColors.textPrimary, fontSize = 14.sp, fontWeight = FontWeight.SemiBold)
            Text(description, color = LauncherColors.textMuted, fontSize = 11.sp, lineHeight = 15.sp)
            // Two buttons, ON and OFF; the chosen one is highlighted.
            fun choose(value: Boolean) {
                if (busy || value == on) return
                busy = true
                scope.launch {
                    val ok = withContext(Dispatchers.IO) {
                        runCatching { Gow3Settings.update(Gow3Data.config(context), mapOf(key to if (value) "1" else "0")) }
                            .getOrDefault(false)
                    }
                    if (ok) { on = value; message = null } else message = "Could not save the setting."
                    busy = false
                }
            }
            Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                ActionButton(if (on) "● ON" else "ON", primary = on, modifier = Modifier.weight(1f)) { choose(true) }
                ActionButton(if (!on) "● OFF" else "OFF", primary = !on, modifier = Modifier.weight(1f)) { choose(false) }
            }
            message?.let { Text(it, color = LauncherColors.textMuted, fontSize = 12.sp) }
        }
    }
}

@Composable
internal fun BsrShadowCard() = BsrToggleCard("dmc_shadows", "Shadows",
    "OFF leaves out the shadows of characters, soldiers and the scenery: more speed on weaker phones. " +
        "Takes effect at the next start.")

@Composable
internal fun BsrMotionBlurCard() = BsrToggleCard("bsr_motion_blur", "Motion Blur",
    "OFF leaves out the blur of fast camera turns, dashes and special attacks: a sharper picture and a " +
        "little more speed. Takes effect at the next start.")

// bsr-android-widetoggle: dmc.ini bsr_widescreen=1 (off by default) turns on the widescreen of run-bionic.sh
// (bsr-android-widesize) and probe.c (bsr-android-wide); BSR_WIDE in bsr.env still wins.
@Composable
internal fun BsrWideCard() = BsrToggleCard("bsr_widescreen", "Widescreen",
    "ON fills a phone screen wider than 16:9: more of the battlefield at the sides, nothing stretched. " +
        "Costs about a quarter more GPU work. No effect on 16:9 or squarer screens (tablets). " +
        "Takes effect at the next start.", default = false)

// bsr-android-pad2: dmc.ini bsr_two_pads=1 (off by default): the second gamepad is player 2 (GameActivity, runtime_pad.c).
@Composable
internal fun BsrPad2Card() = BsrToggleCard("bsr_two_pads", "2 Players (2 Gamepads)",
    "ON makes the second connected gamepad player 2 for co-op. Leave OFF when you play alone, so every gamepad " +
        "stays player 1. Two players need more GPU power (split screen). Takes effect at the next start.", default = false)
'''

# bsr-android-violet: the launcher in violet, applied last (also over bsr_launcher_custom/): the
# Basara gold accents become light violet, the red highlights violet, the navy surfaces deep
# purple-black. Remove this map (or empty it) to go back to the gold/red/navy theme.
VIOLET_HEX = {'e8b02a': 'c4a1ff', 'f2c94c': 'dcc8ff', 'd81e2a': '8b3dff', '1c2f6e': '3a1f7a', '23408f': '5b2bb5',
              '8fb4f2': 'c9b4ff', 'eef1fa': 'f3effb', '8f95ab': '9d93b5', 'b9c0d6': 'c8bfdc', '7a8199': '857b9e',
              '0c0f24': '140b26', '090b1a': '0e0820', '06070f': '08050f', '10142e': '1a1033', '161b3a': '221545'}


def violet(text):
    def sub(m):
        new = VIOLET_HEX.get(m.group(2).lower())
        if not new:
            return m.group(0)
        return m.group(1) + (new.upper() if m.group(2).isupper() else new)
    return VERGIL_RE.sub(sub, text)


def vergil(text):
    def sub(m):
        new = VERGIL_HEX.get(m.group(2).lower())
        if not new:
            return m.group(0)
        return m.group(1) + (new.upper() if m.group(2).isupper() else new)
    return VERGIL_RE.sub(sub, text)


# bsr-android-about: the About box (AboutScreen.kt).
BSR_ABOUT_CARD = '''
/** bsr-android-about: the app, its version and the credits (GPL-2.0-or-later attribution). */
@Composable
private fun BsrAboutCard() {
    androidx.compose.foundation.layout.Column(
        modifier = Modifier
            .fillMaxWidth()
            .clip(androidx.compose.foundation.shape.RoundedCornerShape(14.dp))
            .background(LauncherColors.surface)
            .border(androidx.compose.foundation.BorderStroke(1.dp, LauncherColors.gold.copy(alpha = 0.5f)),
                androidx.compose.foundation.shape.RoundedCornerShape(14.dp))
            .padding(16.dp),
        verticalArrangement = androidx.compose.foundation.layout.Arrangement.spacedBy(8.dp),
    ) {
        Text("ABOUT", color = LauncherColors.gold, fontSize = 13.sp, fontWeight = FontWeight.Bold, letterSpacing = 1.sp)
        Text("Sengoku Basara 4 Sumeragi for Android", color = LauncherColors.textPrimary, fontSize = 15.sp, fontWeight = FontWeight.SemiBold)
        Text("Version ${BuildConfig.VERSION_NAME} (${BuildConfig.VERSION_CODE}) · by Quina", color = LauncherColors.textMuted, fontSize = 13.sp)
        Spacer(Modifier.height(4.dp))
        Text("CREDITS", color = LauncherColors.gold, fontSize = 13.sp, fontWeight = FontWeight.Bold, letterSpacing = 1.sp)
        for (line in listOf(
            "gow3_android by zFitness, the base of this launcher and runtime (GPL-2.0-or-later): https://github.com/zFitness/gow3_android",
            "B4S-Android by PotatoRecomp / DeZer04 (GPL-2.0-or-later): the .pkg reader, cheats, widescreen layer, shadow size and pacing",
            "krixsan (Basara-4-Sumeragi-Native-PC) and Q8Despair: cheat hooks (GPL-2.0-or-later)",
            "Razz (basara4-native-pc), Felipe Prado (SpartanPort) and the bloodborne_pc line (GPL-2.0-or-later)",
            "shadPS4 (GPL-2.0-or-later) and FEX-Emu (MIT)",
            "Bebas Neue font by Dharma Type (SIL Open Font License)",
        )) Text("• " + line, color = LauncherColors.textMuted, fontSize = 12.sp, lineHeight = 17.sp)
        Text("Free software under the GPL-2.0-or-later. No game files are included: play your own dump.",
            color = LauncherColors.textMuted, fontSize = 11.sp, lineHeight = 16.sp)
    }
}

/**
 * bsr-android-donate: support for Quina's work on the launcher and runtime patches (the same three ways as the
 * release notes). Donations buy nothing: no game, no game files, no feature. The links open in the browser;
 * the Solana address is only shown and copied.
 */
@Composable
private fun BsrDonateCard() {
    val context = LocalContext.current
    val sol = "9xAs88mShwMJ1WykfyN7Yyma8Q9ryK9zcvJe9C8ewpks"
    fun open(url: String) {
        try {
            context.startActivity(android.content.Intent(android.content.Intent.ACTION_VIEW, android.net.Uri.parse(url))
                .addFlags(android.content.Intent.FLAG_ACTIVITY_NEW_TASK))
        } catch (_: Exception) {
            Toast.makeText(context, url, Toast.LENGTH_LONG).show()
        }
    }
    androidx.compose.foundation.layout.Column(
        modifier = Modifier
            .fillMaxWidth()
            .clip(androidx.compose.foundation.shape.RoundedCornerShape(14.dp))
            .background(LauncherColors.surface)
            .border(androidx.compose.foundation.BorderStroke(1.dp, LauncherColors.gold.copy(alpha = 0.5f)),
                androidx.compose.foundation.shape.RoundedCornerShape(14.dp))
            .padding(16.dp),
        verticalArrangement = androidx.compose.foundation.layout.Arrangement.spacedBy(10.dp),
    ) {
        Text("DONATE", color = LauncherColors.gold, fontSize = 13.sp, fontWeight = FontWeight.Bold, letterSpacing = 1.sp)
        Text("If this port helps you, you can support Quina's work on the launcher and runtime patches. " +
            "Donations don't buy the game, any game files or any feature.",
            color = LauncherColors.textMuted, fontSize = 12.sp, lineHeight = 17.sp)
        BsrDonateButton("Saweria", "QRIS, GoPay, OVO, DANA (Indonesia)") { open("https://saweria.co/quinaport") }
        BsrDonateButton("PayPal", "paypal.me/anisadanial") { open("https://paypal.me/anisadanial") }
        androidx.compose.foundation.layout.Column(
            modifier = Modifier
                .fillMaxWidth()
                .clip(androidx.compose.foundation.shape.RoundedCornerShape(10.dp))
                .background(LauncherColors.navSurface)
                .padding(horizontal = 14.dp, vertical = 12.dp),
            verticalArrangement = androidx.compose.foundation.layout.Arrangement.spacedBy(6.dp),
        ) {
            Text("SOL Address", color = LauncherColors.textPrimary, fontSize = 14.sp, fontWeight = FontWeight.Bold)
            Text("USDT on Solana (SPL): send on the Solana network only.", color = LauncherColors.textMuted, fontSize = 11.sp)
            Text(sol, color = LauncherColors.textPrimary, fontSize = 12.sp, fontFamily = FontFamily.Monospace, lineHeight = 17.sp)
            Text("COPY", color = LauncherColors.gold, fontSize = 12.sp, fontWeight = FontWeight.Bold, letterSpacing = 0.8.sp,
                modifier = Modifier
                    .clip(androidx.compose.foundation.shape.RoundedCornerShape(8.dp))
                    .border(androidx.compose.foundation.BorderStroke(1.dp, LauncherColors.gold.copy(alpha = 0.5f)),
                        androidx.compose.foundation.shape.RoundedCornerShape(8.dp))
                    .clickable {
                        val clip = context.getSystemService(android.content.Context.CLIPBOARD_SERVICE) as android.content.ClipboardManager
                        clip.setPrimaryClip(android.content.ClipData.newPlainText("SOL address", sol))
                        Toast.makeText(context, "SOL address copied", Toast.LENGTH_SHORT).show()
                    }
                    .padding(horizontal = 14.dp, vertical = 8.dp))
        }
    }
}

@Composable
private fun BsrDonateButton(title: String, detail: String, onClick: () -> Unit) {
    androidx.compose.foundation.layout.Row(
        modifier = Modifier
            .fillMaxWidth()
            .clip(androidx.compose.foundation.shape.RoundedCornerShape(10.dp))
            .background(androidx.compose.ui.graphics.Brush.horizontalGradient(
                listOf(androidx.compose.ui.graphics.Color(0xFF9B4DFF), androidx.compose.ui.graphics.Color(0xFF5B21B6))))
            .clickable(onClick = onClick)
            .padding(horizontal = 14.dp, vertical = 12.dp),
        verticalAlignment = androidx.compose.ui.Alignment.CenterVertically,
    ) {
        androidx.compose.foundation.layout.Column(Modifier.weight(1f)) {
            Text(title, color = androidx.compose.ui.graphics.Color.White, fontSize = 15.sp, fontWeight = FontWeight.Bold)
            Text(detail, color = androidx.compose.ui.graphics.Color.White.copy(alpha = 0.8f), fontSize = 11.sp)
        }
        Text("›", color = androidx.compose.ui.graphics.Color.White, fontSize = 22.sp)
    }
}
'''

# bsr-android-pkgread: Settings > GENERAL, a box of its own for .pkg files (PkgImport_bsr.kt): the game and its
# update read straight from their packages, add-ons (DLC) unpacked next to the game.
BSR_PKG_BOX = '''
/** bsr-android-pkgread: Game PKG, Update PKG and DLC PKG (PkgImport_bsr.kt; results come back through MainActivity). */
@Composable
private fun BsrPkgBox() {
    val activity = LocalContext.current as? android.app.Activity ?: return
    val pkg = remember(activity) { com.gow3.android.data.session.PkgImport(activity) }
    Column(
        modifier = Modifier
            .fillMaxWidth()
            .clip(RoundedCornerShape(14.dp))
            .background(LauncherColors.surface)
            .border(BorderStroke(1.dp, LauncherColors.gold.copy(alpha = 0.5f)), RoundedCornerShape(14.dp))
            .padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(10.dp),
    ) {
        com.gow3.android.ui.components.SectionLabel("LOAD PKG")
        Text(
            "Play straight from fake-signed .pkg files: the game and its update are read from the files, nothing is unpacked. " +
                "DLC packages are unpacked next to the game (they are small).",
            color = LauncherColors.textMuted, fontSize = 12.sp, lineHeight = 17.sp,
        )
        Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            BsrPkgButton("GAME PKG", Modifier.weight(1f)) { pkg.chooseGamePkg() }
            BsrPkgButton("UPDATE PKG", Modifier.weight(1f)) { pkg.chooseUpdatePkg() }
            BsrPkgButton("DLC PKG", Modifier.weight(1f)) { pkg.chooseDlcPkg() }
        }
    }
}

@Composable
private fun BsrPkgButton(text: String, modifier: Modifier, onClick: () -> Unit) {
    Text(
        text,
        color = LauncherColors.textPrimary, fontSize = 12.sp, fontWeight = FontWeight.Bold, letterSpacing = 0.5.sp,
        textAlign = TextAlign.Center, maxLines = 1,
        modifier = modifier
            .clip(RoundedCornerShape(10.dp))
            .background(LauncherColors.navSurface)
            .border(BorderStroke(1.dp, LauncherColors.gold.copy(alpha = 0.45f)), RoundedCornerShape(10.dp))
            .clickable(onClick = onClick)
            .padding(vertical = 12.dp),
    )
}
'''

# bsr-android-pkg: the Load Folder / Load PKG switch at the top of the first-run page.
FIRST_RUN_SWITCH = '''
/** bsr-android-pkg: which way the game is loaded (a folder, or read straight from the .pkg). */
@Composable
private fun SourceSwitch(pkg: Boolean, onChange: (Boolean) -> Unit) {
    Row(
        modifier = Modifier
            .fillMaxWidth()
            .clip(RoundedCornerShape(12.dp))
            .background(LauncherColors.navSurface)
            .border(BorderStroke(1.dp, LauncherColors.gold.copy(alpha = 0.35f)), RoundedCornerShape(12.dp))
            .padding(4.dp),
        horizontalArrangement = Arrangement.spacedBy(4.dp),
    ) {
        SourcePill("Load Folder", !pkg, Modifier.weight(1f)) { onChange(false) }
        SourcePill("Load PKG", pkg, Modifier.weight(1f)) { onChange(true) }
    }
}

@Composable
private fun SourcePill(text: String, selected: Boolean, modifier: Modifier, onClick: () -> Unit) {
    Box(
        modifier = modifier
            .clip(RoundedCornerShape(9.dp))
            .background(if (selected) LauncherColors.gold.copy(alpha = 0.22f) else Color.Transparent)
            .clickable(onClick = onClick)
            .padding(vertical = 10.dp),
        contentAlignment = Alignment.Center,
    ) {
        Text(
            text,
            color = if (selected) LauncherColors.gold else LauncherColors.textMuted,
            fontSize = 14.sp, fontWeight = FontWeight.Bold, letterSpacing = 0.6.sp,
        )
    }
}
'''
AVATAR_NEW = ('            Image( // bsr-android: Masamune\n'
              '                painter = painterResource(R.drawable.ic_profile_bsr),\n'
              '                contentDescription = null,\n'
              '                contentScale = ContentScale.Crop,\n'
              '                modifier = Modifier.fillMaxSize().clip(RoundedCornerShape(20.dp)),\n'
              '            )\n')
AVATAR_IMPORTS = ['import androidx.compose.foundation.Image', 'import androidx.compose.ui.res.painterResource',
                  'import androidx.compose.ui.layout.ContentScale']


def edit(path, fn):
    raw = path.read_bytes()
    text = raw.decode('utf-8')
    crlf = '\r\n' in text
    new = fn(text.replace('\r\n', '\n'))
    if crlf:
        new = new.replace('\n', '\r\n')
    if new.encode('utf-8') != raw:
        path.write_bytes(new.encode('utf-8'))


def once(text, old, new, what):
    if text.count(old) != 1:
        sys.exit(f'STOP: {what}: found {text.count(old)}x (expected 1). Launcher changed? Run dmc_android_patch.py first.')
    return text.replace(old, new)


def rename(text, serial=False):
    """Every visible DmC / God of War name -> Sengoku Basara 4 Sumeragi. The code keeps
    CUSA01022 (DmC-only behaviour is keyed on it); texts name CUSA01159 as the example folder."""
    for old in ('DmC Devil May Cry: Definitive Edition', 'DmC Definitive Edition', 'God of War III Remastered',
                'God of War III', '战神 III'):
        text = text.replace(old, APP_NAME if 'Definitive' in old or 'Remastered' in old else SHORT)
    text = text.replace('"DmC-', f'"{FILE_TAG}-')   # file and thread names: no spaces
    text = text.replace('DmC', SHORT)
    return text.replace('CUSA01022', SERIAL) if serial else text.replace('e.g. CUSA01022', f'e.g. {SERIAL}')


def strings(zh):
    def fn(text):
        text, n = re.subn(r'<string name="app_name">[^<]*</string>(<!--[^>]*-->)?',
                          f'<string name="app_name">{APP_NAME}</string><!-- bsr-android -->', text)
        if n != 1:
            sys.exit('STOP: app_name not found once in strings.xml')
        text = re.sub(r'<string name="title_god_of_war_iii">[^<]*</string>',
                      '<string name="title_god_of_war_iii">SENGOKU BASARA 4</string>', text)
        text = re.sub(r'<string name="title_remastered">[^<]*</string>',
                      '<string name="title_remastered">' + ('皇' if zh else 'SUMERAGI') + '</string>', text)
        text = re.sub(r'<string name="param_option_native">[^<]*</string>',  # the game's own size
                      '<string name="param_option_native">1080p</string>', text)
        text = re.sub(r'<string name="param_option_1440p">[^<]*</string>',  # bsr-android-ui6: 2560x1440 is "2K"
                      '<string name="param_option_1440p">2K</string>', text)
        # bsr-android-reso3: 540p is Beta (no motion blur), 480p Experimental and 360p "Super Low
        # Resolution" (the intro movie: bsr-android-moviefix); said wherever they are offered.
        text = re.sub(r'<string name="param_option_540p">[^<]*</string>',
                      '<string name="param_option_540p">960×540 ' + ('(测试版)' if zh else '(Beta)') + '</string>',
                      text)
        text = re.sub(r'<string name="param_option_480p">[^<]*</string>',
                      '<string name="param_option_480p">854×480 ' + ('(实验性)' if zh else '(Experimental)') + '</string>',
                      text)
        if 'name="param_option_480p"' in text and 'name="param_option_360p"' not in text:
            text = once(text, '    <string name="param_option_480p">',
                        '    <string name="param_option_360p">640×360 ' + ('(超低分辨率)' if zh else '(Super Low Resolution)')
                        + '</string>\n    <string name="param_option_480p">', 'strings 360p option')
        text = re.sub(r'<string name="mobile_preset_light">[^<]*</string>',
                      '<string name="mobile_preset_light">540p ' + ('(测试版) · 轻量省资源' if zh else '(Beta) · Lower GPU load')
                      + '</string>', text)
        # bsr-android-launcher-simple: Home's profile row is the resolution; credits on About.
        text = re.sub(r'<string name="mobile_preset_title">[^<]*</string>',
                      '<string name="mobile_preset_title">' + ('分辨率' if zh else 'RESOLUTION') + '</string>', text)
        text = re.sub(r'<string name="mobile_preset_balanced">[^<]*</string>',
                      '<string name="mobile_preset_balanced">720p · ' + ('更清晰，更吃 GPU' if zh else 'Sharper, heavier on the GPU') + '</string>', text)
        text = re.sub(r'<string name="about_description">[^<]*</string>',
                      '<string name="about_description">' + (
                          '在 Android 上通过模拟运行战国 BASARA 4 皇的社区启动器。基于 zFitness/gow3_android（GPL-2.0-or-later）。'
                          '另含 krixsan（Basara-4-Sumeragi-Native-PC）、Razz（basara4-native-pc）、dezer04（B4S-Android）、'
                          'SpartanPort（Felipe Prado）与 bloodborne_pc 一系的成果，均为 GPL-2.0-or-later。' if zh else
                          'A community launcher bringing Sengoku Basara 4 Sumeragi to Android via emulation. Based on '
                          'zFitness/gow3_android (GPL-2.0-or-later). Also uses work by krixsan (Basara-4-Sumeragi-Native-PC), '
                          'Razz (basara4-native-pc), dezer04 (B4S-Android), Felipe Prado (SpartanPort) and the bloodborne_pc '
                          'line, all GPL-2.0-or-later.') + '</string>', text)
        text = re.sub(r'<string name="mobile_preset_480p">[^<]*</string>',
                      '<string name="mobile_preset_480p">480p ' + ('(实验性) · 极速省资源' if zh else '(Experimental) · Lowest GPU load')
                      + '</string>', text)
        text = re.sub(r'<string name="user_zone_default_name">[^<]*</string>',
                      '<string name="user_zone_default_name">Masamune</string>', text)
        return rename(text, serial=True)
    return fn


# bsr-android-port: what differs between the ports that share apply_pkg / apply_ui (reo_launcher.py uses them too).
def bsr_ui3_mods(t):
    """Sengoku Basara's Patch page: Widescreen is on Home; resolution (Home) and frame rate (Settings) are chosen there."""
    if 'bsr-android-ui3' in t:
        return t
    t = once(t, '                BsrWideCard() // bsr-android-widetoggle\n',
             '                // bsr-android-ui3: Widescreen is on Home.\n', 'Patches widescreen card')
    return once(t, '                for (group in PatchGroup.entries) {\n',
                '                // bsr-android-ui3: resolution (Home) and frame rate (Settings, PERFORMANCE) are chosen there.\n'
                '                for (group in PatchGroup.entries.filter { it != PatchGroup.RESOLUTION && it != PatchGroup.FRAME_RATE }) {\n',
                'Patches groups')


BSR_CREDITS = [
    'gow3_android by zFitness, the base of this launcher and runtime (GPL-2.0-or-later): https://github.com/zFitness/gow3_android',
    'B4S-Android by PotatoRecomp / DeZer04 (GPL-2.0-or-later): the .pkg reader, cheats, widescreen layer, shadow size and pacing',
    'krixsan (Basara-4-Sumeragi-Native-PC) and Q8Despair: cheat hooks (GPL-2.0-or-later)',
    'Razz (basara4-native-pc), Felipe Prado (SpartanPort) and the bloodborne_pc line (GPL-2.0-or-later)',
    'shadPS4 (GPL-2.0-or-later) and FEX-Emu (MIT)',
    'Bebas Neue font by Dharma Type (SIL Open Font License)',
]
BSR_GAME = {
    'tag': 'Sengoku Basara launcher',
    'name': 'Sengoku Basara 4 Sumeragi',
    'region': 'Japan',
    'title_id': 'CUSA01159',
    'app_ver': '01.02',             # the version the port is made for
    'update_required': True,        # the base game (01.00) alone is refused until the 01.02 update is in
    'small': ['eboot.bin', 'sce_module', 'sce_sys'],  # read by path: copied out of the .pkg
    'dlc': True,
    'widescreen': True,
    'profile': 'ic_profile_bsr',
    'mods': bsr_ui3_mods,
    'credits': BSR_CREDITS,
}


def pkg_import_for(game, text):
    """bsr_pkg_import.kt for one game (title, version, files copied out of the .pkg)."""
    small = 'listOf(' + ', '.join('"%s"' % s for s in game['small']) + ')'
    pairs = [('const val TITLE_ID = "CUSA01159"', 'const val TITLE_ID = "%s"' % game['title_id']),
             ('const val APP_VER = "01.02"', 'const val APP_VER = "%s"' % game['app_ver']),
             ('private val SMALL = listOf("eboot.bin", "sce_module", "sce_sys")', 'private val SMALL = ' + small),
             ('Sengoku Basara 4 Sumeragi (Japan, $TITLE_ID) is needed.', '%s (%s, $TITLE_ID) is needed.' % (game['name'], game['region'])),
             ('"Sengoku Basara 4 Sumeragi needs update v$APP_VER', '"%s needs update v$APP_VER' % game['name'])]
    for old, new in pairs:
        if text.count(old) != 1:
            sys.exit(f'STOP: bsr_pkg_import.kt: {old!r} found {text.count(old)}x')
        text = text.replace(old, new)
    if not game['update_required']: # nothing to ask for: the base game is the version the port is made for
        text = text.replace('missingUpdate = info.appVersion != APP_VER', 'missingUpdate = false // bsr-android-port: no update needed')
        text = text.replace('    fun requireUpdateIfMissing() {\n        main.post { if (updateMissing()) requireUpdate() }\n',
                            '    fun requireUpdateIfMissing() {\n        return // bsr-android-port: no update needed\n')
    return text


def about_card_for(game):
    """The About box with the game's name and credits."""
    text = BSR_ABOUT_CARD.replace('"Sengoku Basara 4 Sumeragi for Android"', '"%s for Android"' % game['name'])
    start = text.index('        for (line in listOf(\n')
    end = text.index('        )) Text("• " + line', start)
    lines = ''.join('            "%s",\n' % c.replace('"', '\\"') for c in game['credits'])
    return text[:start] + '        for (line in listOf(\n' + lines + text[end:]


def hud_race(t):
    """bsr-android-hudrace: the stats panel's sampler thread could call postDelayed on the handler release() had just
    cleared (NullPointerException in PerfHudOverlay.tick, the app killed when leaving the game). Also for older copies
    (bsr_launcher_custom/)."""
    if 'bsr-android-hudrace' in t or '        if (running && samplerHandler != null) {\n' not in t:
        return t
    return (t.replace('        if (running && samplerHandler != null) {\n',
                      '        final Handler h = samplerHandler; // bsr-android-hudrace: release() may clear it meanwhile (crash on exit)\n'
                      '        if (running && h != null) {\n', 1)
             .replace('            samplerHandler.postDelayed(this::tick, TICK_MS);\n',
                      '            if (running) h.postDelayed(this::tick, TICK_MS);\n', 1))


def apply_hud(main_, java):
    """bsr-android-port: the stats panel (bsr_hud3.java) and the frame-time ring it reads."""
    # bsr-android-hud3: the performance overlay as a stats panel (bsr_hud3.java next to this script) with a
    # graph of the last frames' times. libgow3present.so notes when each frame arrives (a ring of 256) and
    # Gow3Present.nativeFrameTimes hands their intervals to the panel.
    hud3 = Path(__file__).resolve().parent / 'bsr_hud3.java'
    if not hud3.is_file():
        sys.exit(f'STOP: missing {hud3}')
    shutil.copyfile(hud3, java / 'game/PerfHudOverlay.java')
    edit(java / 'game/PerfHudOverlay.java', hud_race) # bsr-android-hudrace
    edit(java / 'game/Gow3Present.java', lambda t: t if 'nativeFrameTimes' in t else
         t[:t.rindex('}')] + '    /** bsr-android-hud3: the last frame intervals in ms, oldest first; returns how many. */\n'
         '    static native int nativeFrameTimes(float[] out);\n}\n')
    def present_ring(t):
        if 'bsr-android-hud3' in t:
            return t
        t = once(t, '#include <sys/un.h>\n', '#include <sys/un.h>\n#include <time.h>\n', 'gow3present.c time.h')
        t = once(t, 'static void present_frame(const gow3_present_msg* m, int acquire_fd) {\n',
                 '/* bsr-android-hud3: when each frame arrived (CLOCK_MONOTONIC ns), for the stats panel\'s graph. */\n'
                 '#define HUD_RING 256\n'
                 'static atomic_ullong hud_ns[HUD_RING];\n'
                 'static atomic_uint hud_next;\n'
                 'static void hud_note_frame(void) {\n'
                 '    struct timespec ts;\n'
                 '    clock_gettime(CLOCK_MONOTONIC, &ts);\n'
                 '    unsigned i = atomic_fetch_add(&hud_next, 1u);\n'
                 '    atomic_store(&hud_ns[i % HUD_RING], (unsigned long long)ts.tv_sec * 1000000000ull + (unsigned long long)ts.tv_nsec);\n'
                 '}\n\n'
                 'static void present_frame(const gow3_present_msg* m, int acquire_fd) {\n',
                 'gow3present.c frame ring')
        t = once(t, '    atomic_fetch_add(&S.frames, 1);\n',
                 '    atomic_fetch_add(&S.frames, 1);\n    hud_note_frame(); /* bsr-android-hud3 */\n',
                 'gow3present.c note frame')
        t = once(t, 'JNIEXPORT void JNICALL Java_com_gow3_android_game_Gow3Present_nativeShutdown(',
                 '/* bsr-android-hud3: the intervals between the last frames, in ms, oldest first. */\n'
                 'JNIEXPORT jint JNICALL Java_com_gow3_android_game_Gow3Present_nativeFrameTimes(JNIEnv* env, jclass cls,\n'
                 '                                                                            jfloatArray out) {\n'
                 '    (void)cls;\n'
                 '    if (!out) return 0;\n'
                 '    jsize cap = (*env)->GetArrayLength(env, out);\n'
                 '    unsigned next = atomic_load(&hud_next);\n'
                 '    unsigned have = next < HUD_RING ? next : HUD_RING;\n'
                 '    if (have < 2 || cap <= 0) return 0;\n'
                 '    unsigned n = have - 1;\n'
                 '    if (n > (unsigned)cap) n = (unsigned)cap;\n'
                 '    float ms[HUD_RING];\n'
                 '    for (unsigned k = 0; k < n; ++k) {\n'
                 '        unsigned newer = next - n + k;\n'
                 '        unsigned long long a = atomic_load(&hud_ns[(newer - 1u) % HUD_RING]);\n'
                 '        unsigned long long b = atomic_load(&hud_ns[newer % HUD_RING]);\n'
                 '        ms[k] = b > a ? (float)((double)(b - a) / 1e6) : 0.0f;\n'
                 '    }\n'
                 '    (*env)->SetFloatArrayRegion(env, out, 0, (jsize)n, ms);\n'
                 '    return (jint)n;\n'
                 '}\n\n'
                 'JNIEXPORT void JNICALL Java_com_gow3_android_game_Gow3Present_nativeShutdown(',
                 'gow3present.c frame times')
        return t
    edit(main_ / 'cpp/gow3present/gow3present.c', present_ring)


def apply_pad2(java):
    """bsr-android-pad2: with the 2 Players switch on (dmc.ini bsr_two_pads=1, off by default) a second physical gamepad
    is player 2 (two-player co-op). PadBridge writes it to android-pad2.state (GOW3_PAD2_FILE, runtime_pad.c), and only
    while that pad is connected."""
    def bridge(t):
        if 'bsr-android-pad2' in t:
            return t
        t = once(t, '    private void write() {\n',
                 '    /* bsr-android-pad2: the player 2 bridge writes nothing (and has no file) while there is no second pad. */\n'
                 '    private boolean detached;\n'
                 '    void detach() { detached=true; keys.clear(); axisKeys=new LinkedHashSet<>(); lx=ly=rx=ry=128; l2=r2=hatX=hatY=0; state.delete(); }\n'
                 '    void attach() { if (!detached) return; detached=false; write(); }\n'
                 '    private void write() {\n'
                 '        if (detached) return; // bsr-android-pad2\n',
                 'PadBridge detach')
        return t
    edit(java / 'game/PadBridge.java', bridge)

    def activity(t):
        if 'bsr-android-pad2' in t:
            return t
        t = once(t, '        pad.startRumble(this,new File(BASE,"android-pad.rumble"));\n',
                 '        pad.startRumble(this,new File(BASE,"android-pad.rumble"));\n'
                 '        // bsr-android-pad2: player 2 = the gamepad with the second-lowest controller number.\n'
                 '        pad2=new PadBridge(new File(BASE,"android-pad2.state"), prefs.padMapping());\n'
                 '        pad2.detach();\n'
                 '        String twoPads=Gow3Settings.read(configIni(), "bsr_two_pads"); // the launcher\'s 2 Players switch\n'
                 '        pad2On=twoPads!=null && twoPads.trim().equals("1");\n'
                 '        pad2Watch=new android.hardware.input.InputManager.InputDeviceListener() {\n'
                 '            @Override public void onInputDeviceAdded(int id) { refreshPads(); }\n'
                 '            @Override public void onInputDeviceRemoved(int id) { refreshPads(); }\n'
                 '            @Override public void onInputDeviceChanged(int id) { refreshPads(); }\n'
                 '        };\n'
                 '        getSystemService(android.hardware.input.InputManager.class).registerInputDeviceListener(pad2Watch,null);\n'
                 '        refreshPads();\n',
                 'GameActivity player 2 bridge')
        t = once(t, '    @Override public boolean dispatchGenericMotionEvent(MotionEvent e) {\n',
                 '    // ---- bsr-android-pad2: two gamepads ----\n'
                 '    private PadBridge pad2;\n'
                 '    private int pad2Id=-1;\n'
                 '    private boolean pad2On;\n'
                 '    private android.hardware.input.InputManager.InputDeviceListener pad2Watch;\n'
                 '    private static boolean isGamepad(android.view.InputDevice d) {\n'
                 '        if (d==null || d.isVirtual() || d.getControllerNumber()<=0) return false;\n'
                 '        int s=d.getSources();\n'
                 '        return (s & android.view.InputDevice.SOURCE_GAMEPAD)==android.view.InputDevice.SOURCE_GAMEPAD\n'
                 '            || (s & android.view.InputDevice.SOURCE_JOYSTICK)==android.view.InputDevice.SOURCE_JOYSTICK;\n'
                 '    }\n'
                 '    /** Player 1 keeps the pad with the lowest controller number (and the touch controls); the next one is player 2. */\n'
                 '    private void refreshPads() {\n'
                 '        if (pad2==null) return;\n'
                 '        int first=-1, firstN=Integer.MAX_VALUE, second=-1, secondN=Integer.MAX_VALUE;\n'
                 '        for (int id:android.view.InputDevice.getDeviceIds()) {\n'
                 '            android.view.InputDevice d=android.view.InputDevice.getDevice(id);\n'
                 '            if (!isGamepad(d)) continue;\n'
                 '            int n=d.getControllerNumber();\n'
                 '            if (n<firstN) { second=first; secondN=firstN; first=id; firstN=n; }\n'
                 '            else if (n<secondN) { second=id; secondN=n; }\n'
                 '        }\n'
                 '        if (!pad2On) second=-1; // 2 Players off: every gamepad is player 1\n'
                 '        if (second==pad2Id) return;\n'
                 '        pad2Id=second;\n'
                 '        if (second<0) { pad2.detach(); android.util.Log.i("BSR","player 2 gamepad gone"); }\n'
                 '        else { pad2.detach(); pad2.attach(); android.view.InputDevice d2=android.view.InputDevice.getDevice(second); android.util.Log.i("BSR","player 2 gamepad: "+(d2!=null ? d2.getName() : "?")); }\n'
                 '    }\n'
                 '    private boolean fromPad2(android.view.InputDevice d) { return d!=null && pad2Id>=0 && d.getId()==pad2Id; }\n'
                 '\n'
                 '    @Override public boolean dispatchGenericMotionEvent(MotionEvent e) {\n'
                 '        if (fromPad2(e.getDevice()) && !drawer.isOpen()) return pad2.motion(e) || super.dispatchGenericMotionEvent(e); // bsr-android-pad2\n',
                 'GameActivity player 2 motion')
        t = once(t, '        if (pad.key(e)) return true;\n',
                 '        if (fromPad2(e.getDevice())) { if (pad2.key(e)) return true; return super.dispatchKeyEvent(e); } // bsr-android-pad2\n'
                 '        if (pad.key(e)) return true;\n',
                 'GameActivity player 2 keys')
        t = once(t, '        if (pad!=null) { pad.reset(); pad.stopRumble(); }\n',
                 '        if (pad!=null) { pad.reset(); pad.stopRumble(); }\n'
                 '        if (pad2!=null && pad2Id>=0) pad2.reset(); // bsr-android-pad2\n',
                 'GameActivity player 2 pause')
        t = once(t, '        destroyed=true; pad.reset();',
                 '        if (pad2Watch!=null) getSystemService(android.hardware.input.InputManager.class).unregisterInputDeviceListener(pad2Watch);\n'
                 '        if (pad2!=null) pad2.detach(); // bsr-android-pad2\n'
                 '        destroyed=true; pad.reset();',
                 'GameActivity player 2 destroy')
        return t
    edit(java / 'game/GameActivity.java', activity)


def apply_quina(java):
    """bsr-android-quina: QuinaRecomp installs the recomp module a personal APK carries (assets/quina, put there by
    bsr_android_apk.sh only with BSR_PERSONAL=1) into files/quina_b4s before the game starts."""
    src = Path(__file__).resolve().parent / 'bsr_quina_recomp.java'
    if not src.is_file():
        sys.exit(f'STOP: missing {src}')
    shutil.copyfile(src, java / 'game/QuinaRecomp.java')
    edit(java / 'game/GameActivity.java', lambda t: t if 'QuinaRecomp' in t else once(t,
         '            boolean installed=RuntimeInstaller.ensure(this, new File(FILES), message -> main.post(() -> status.setText(message)));\n',
         '            boolean installed=RuntimeInstaller.ensure(this, new File(FILES), message -> main.post(() -> status.setText(message)));\n'
         '            QuinaRecomp.ensure(this, new File(FILES), message -> main.post(() -> status.setText(message))); // bsr-android-quina\n',
         'GameActivity personal recomp module'))

def apply_pkg(main_, java, game):
    """bsr-android-port: Load Folder / Load PKG (the .pkg read straight from the files) and the status bar fix."""
    here = Path(__file__).resolve().parent
    # bsr-android-pkg: "Load Folder" or "Load PKG" on the first-run page. B4S-Android's package reader and
    # extractor (io.github.dezer04.b4s.pkg, PotatoRecomp/DeZer04, GPL-2.0-or-later) are copied unchanged from
    # B4S-Android/ next to this script; PkgImport_bsr.kt (from bsr_pkg_import.kt) picks the .pkg, checks it
    # (fPKG of CUSA01159 only), writes B4S's index and a small game folder, and the game is then read straight
    # from the .pkg files (bsr-android-pkgread: B4S's pkgfs.c in the runtime, bsr_android_patch.py).
    b4s_pkg = here / 'B4S-Android/app/src/main/java/io/github/dezer04/b4s/pkg'
    pkg_dst = main_ / 'java/io/github/dezer04/b4s/pkg'
    pkg_dst.mkdir(parents=True, exist_ok=True)
    for name in ('OverlayFs', 'PkgCrypto', 'PkgEntryNames', 'PkgException', 'PkgExtractor', 'PkgFileSystem', 'PkgFs',
                 'PkgHeader', 'PkgIndex', 'PkgInfo', 'PkgInstaller', 'PkgNode', 'PkgProgress', 'PkgReader', 'Sfo', 'Xts'):
        if not (b4s_pkg / f'{name}.java').is_file():
            sys.exit(f'STOP: missing {b4s_pkg / name}.java (B4S-Android)')
        shutil.copyfile(b4s_pkg / f'{name}.java', pkg_dst / f'{name}.java')
    if not (here / 'bsr_pkg_import.kt').is_file():
        sys.exit(f'STOP: missing {here / "bsr_pkg_import.kt"}')
    (java / 'data/session/PkgImport_bsr.kt').write_text(pkg_import_for(game, (here / 'bsr_pkg_import.kt').read_text(encoding='utf-8')),
                                                        encoding='utf-8')
    def first_run_pkg(t):
        if 'bsr-android-pkg' in t:
            return t
        t = once(t, '    onChooseUpdate: () -> Unit,\n    onConfirm: () -> Unit,\n) {\n',
                 '    onChooseUpdate: () -> Unit,\n    onConfirm: () -> Unit,\n'
                 '    onChoosePkgGame: () -> Unit = {}, // bsr-android-pkg\n    onChoosePkgUpdate: () -> Unit = {},\n) {\n',
                 'FirstRunScreen parameters')
        t = once(t, '    val prefs = remember(context) { GamePrefs(context) }\n',
                 '    val prefs = remember(context) { GamePrefs(context) }\n'
                 '    var pkgMode by remember { mutableStateOf(prefs.raw.getString("bsr_source_mode", "folder") == "pkg") } // bsr-android-pkg\n',
                 'FirstRunScreen pkg mode')
        t = once(t, '            EntryCard(\n                title = stringResource(R.string.first_run_game_folder),\n',
                 '            SourceSwitch(pkgMode) { pkg -> // bsr-android-pkg: Load Folder / Load PKG\n'
                 '                pkgMode = pkg\n'
                 '                prefs.raw.edit().putString("bsr_source_mode", if (pkg) "pkg" else "folder").apply()\n'
                 '            }\n'
                 '            EntryCard(\n                title = if (pkgMode) "Game PKG" else stringResource(R.string.first_run_game_folder),\n',
                 'FirstRunScreen game card title')
        t = once(t, '                desc = null,\n                identity = identity,\n                onClick = onChooseGame,\n',
                 '                desc = if (pkgMode) "The game\'s .pkg (fake-signed, ' + game['title_id'] + '), played straight from the file: nothing is unpacked." else null,\n'
                 '                identity = identity,\n                onClick = if (pkgMode) onChoosePkgGame else onChooseGame,\n',
                 'FirstRunScreen game card')
        t = once(t, '                title = stringResource(R.string.first_run_update_folder),\n',
                 '                title = if (pkgMode) "Update PKG" else stringResource(R.string.first_run_update_folder),\n',
                 'FirstRunScreen update card title')
        t = once(t, '                desc = stringResource(R.string.first_run_update_desc),\n                identity = null,\n                onClick = onChooseUpdate,\n',
                 '                desc = if (pkgMode) "Optional: the update\'s .pkg' + (' (' + game['app_ver'] + ')' if game['update_required'] else '') + ', read together with the game\'s .pkg." else stringResource(R.string.first_run_update_desc),\n'
                 '                identity = null,\n                onClick = if (pkgMode) onChoosePkgUpdate else onChooseUpdate,\n',
                 'FirstRunScreen update card')
        return t.rstrip('\n') + '\n' + FIRST_RUN_SWITCH
    edit(java / 'feature/firstrun/FirstRunScreen.kt', first_run_pkg)
    def main_activity_pkg(t):
        if 'PkgImport' in t:
            return t
        t = once(t, 'import com.gow3.android.data.session.GameFolderManager\n',
                 'import com.gow3.android.data.session.GameFolderManager\nimport com.gow3.android.data.session.PkgImport\n',
                 'MainActivity import')
        t = once(t, '    private lateinit var logManager: LogManager\n',
                 '    private lateinit var logManager: LogManager\n    private lateinit var pkgImport: PkgImport // bsr-android-pkg\n',
                 'MainActivity field')
        t = once(t, '        logManager = LogManager(this)\n',
                 '        logManager = LogManager(this)\n        pkgImport = PkgImport(this)\n'
                 '        pkgImport.requireUpdateIfMissing() // bsr-android-pkgupdate: a base .pkg without its update blocks the launcher\n', 'MainActivity init')
        t = once(t, '                        onChooseUpdate = { gameFolderManager.chooseUpdateFolder() },\n                        onConfirm = { showFirstRun = false },\n',
                 '                        onChooseUpdate = { gameFolderManager.chooseUpdateFolder() },\n                        onConfirm = { showFirstRun = false },\n'
                 '                        onChoosePkgGame = { pkgImport.chooseGamePkg() },\n'
                 '                        onChoosePkgUpdate = { pkgImport.chooseUpdatePkg() },\n',
                 'MainActivity first-run pkg callbacks')
        t = once(t, '        gameFolderManager.onPermissionResult(requestCode, grantResults)\n',
                 '        if (pkgImport.onPermissionResult(requestCode, grantResults)) return\n'
                 '        gameFolderManager.onPermissionResult(requestCode, grantResults)\n', 'MainActivity permissions')
        return once(t, '        gameFolderManager.onFolderResult(requestCode, resultCode, data)\n',
                    '        if (pkgImport.onActivityResult(requestCode, resultCode, data)) return\n'
                    '        gameFolderManager.onFolderResult(requestCode, resultCode, data)\n', 'MainActivity results')
    edit(java / 'MainActivity.kt', main_activity_pkg)

    # bsr-android-statusbar: the strip behind the status bar stayed black above the violet gradient
    # (Pixel 7 Pro); the status bar and the window background get the gradient's top colour.
    def main_activity_statusbar(t):
        if 'bsr-android-statusbar' in t:
            return t
        m = re.search(r'^( *)window\.statusBarColor = (.+)\n', t, re.M)
        if not m:
            print('bsr-android-statusbar: window.statusBarColor not found in MainActivity.kt; status bar left as it was')
            return t
        # A fixed colour: LauncherColors can still hold the theme's start values (black) in onCreate,
        # before setContent; 0xFF321167 is the gradient's colour right under the status bar.
        ind = m.group(1)
        return (t[:m.start()]
                + f'{ind}window.statusBarColor = 0xFF321167.toInt() // bsr-android-statusbar: the gradient\'s top\n'
                + f'{ind}window.setBackgroundDrawable(android.graphics.drawable.ColorDrawable(0xFF321167.toInt()))\n'
                # The launcher runs with the status bar hidden; with targetSdk 28 the strip of the
                # camera cutout then stays black (letterboxed). Short edges: the window covers it.
                + f'{ind}if (android.os.Build.VERSION.SDK_INT >= 28) window.attributes = window.attributes.apply {{\n'
                + f'{ind}    layoutInDisplayCutoutMode = android.view.WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_SHORT_EDGES\n'
                + f'{ind}}}\n'
                + t[m.end():])
    edit(java / 'MainActivity.kt', main_activity_statusbar)


def apply_ui(dst, main_, java, game):
    """bsr-android-port: the redesigned launcher (Home, Settings, About, violet), applied last."""
    # bsr-android-ui2: the launcher as redesigned on the canvas (Home from bsr_home_ui2.kt, over
    # bsr_launcher_custom's), Bebas Neue (SIL OFL 1.1) for Home's labels and the tab names,
    # Settings without the GRAPHICS tab (its settings show under GENERAL) and without Lossless.dll
    # (on Home now).
    here2 = Path(__file__).resolve().parent
    for name in ('bsr_home_ui2.kt', 'bsr_bebas_neue.ttf'):
        if not (here2 / name).is_file():
            sys.exit(f'STOP: missing {here2 / name}')
    home = (here2 / 'bsr_home_ui2.kt').read_text(encoding='utf-8').replace('R.drawable.ic_profile_bsr', 'R.drawable.' + game['profile'])
    if not game['widescreen']: # bsr-android-port: the Widescreen switch only where the runtime widens the game
        home = home.replace('private const val BSR_WIDESCREEN = true', 'private const val BSR_WIDESCREEN = false')
    (java / 'feature/home/HomeScreen.kt').write_text(home, encoding='utf-8')
    (main_ / 'res/font').mkdir(parents=True, exist_ok=True)
    shutil.copyfile(here2 / 'bsr_bebas_neue.ttf', main_ / 'res/font/bebas_neue.ttf')
    def ui2_components(t):
        if 'LocalSectionLabelStyle' in t:
            return t
        return once(t, 'internal fun SectionLabel(label: String) {\n    Text(label, color = LauncherColors.gold, fontFamily = FontFamily.Serif, fontSize = 11.sp,\n',
                    '/** bsr-android-ui2: a screen can give its section labels another style (Home: Bebas Neue). */\n'
                    'internal val LocalSectionLabelStyle = androidx.compose.runtime.staticCompositionLocalOf<androidx.compose.ui.text.TextStyle?> { null }\n\n'
                    '@Composable\n'
                    'internal fun SectionLabel(label: String) {\n'
                    '    LocalSectionLabelStyle.current?.let { Text(label, style = it); return }\n'
                    '    Text(label, color = LauncherColors.gold, fontFamily = FontFamily.Serif, fontSize = 11.sp,\n',
                    'SectionLabel').replace('@Composable\n/** bsr-android-ui2', '/** bsr-android-ui2')
    edit(java / 'ui/components/LauncherComponents.kt', ui2_components)
    def ui2_nav(t):
        if 'NavBebas' in t:
            return t
        label = ('Text(label, color = if (selected) LauncherColors.textPrimary else LauncherColors.textMuted, fontSize = 9.sp, '
                 'fontWeight = if (selected) FontWeight.Bold else FontWeight.Medium, letterSpacing = 0.3.sp, maxLines = 1)')
        if t.count(label) < 1:
            sys.exit('STOP: tab label (LauncherScreen.kt) not found')
        t = t.replace(label, 'Text(label.uppercase(), color = if (selected) LauncherColors.textPrimary else LauncherColors.textMuted, '
                             'fontFamily = NavBebas, fontSize = 15.sp, letterSpacing = 0.6.sp, maxLines = 1)')
        t = once(t, '            .weight(1f)\n            .height(48.dp)\n            .clip(RoundedCornerShape(26.dp))\n',
                 '            .weight(1f)\n            .height(56.dp)\n            .clip(RoundedCornerShape(28.dp))\n', 'tab height')
        return t.rstrip('\n') + '\n\n/** bsr-android-ui2: tab names in Bebas Neue. */\n' \
            'private val NavBebas = androidx.compose.ui.text.font.FontFamily(androidx.compose.ui.text.font.Font(R.font.bebas_neue))\n'
    edit(java / 'ui/LauncherScreen.kt', ui2_nav)
    # bsr-android-ui7: the phone layout's Scaffold keeps only the navigation bar's inset: the status bar is hidden,
    # and Home leaves room for the camera cutout itself (bsr_home_ui2.kt), so the screens sit higher.
    def ui7_insets(t):
        if 'bsr-android-ui7' in t:
            return t
        t = once(t, '            Scaffold(\n                containerColor = Color.Transparent,\n',
                 '            Scaffold(\n                containerColor = Color.Transparent,\n'
                 '                contentWindowInsets = androidx.compose.foundation.layout.WindowInsets.navigationBars, // bsr-android-ui7\n',
                 'LauncherScreen Scaffold insets')
        i = t.index('\nimport ') + 1
        return t[:i] + 'import androidx.compose.foundation.layout.navigationBars // bsr-android-ui7\n' + t[i:]
    edit(java / 'ui/LauncherScreen.kt', ui7_insets)
    def ui2_settings(t):
        if 'bsr-android-ui4' in t:
            return t
        t = once(t, '        LaunchParams.categories().forEach { category ->\n',
                 '        LaunchParams.categories().filter { it != LaunchCategory.AUDIO && it != LaunchCategory.GRAPHICS }.forEach { category -> // bsr-android-ui4: no AUDIO, no GRAPHICS tab (DRIVER keeps its own tab)\n',
                 'Settings tabs')
        # Resolution and FPS limit are chosen on Home only; GRAPHICS' other settings come under GENERAL.
        t = once(t, '        val entries = settingsEntries(selected, LaunchParams.forCatalog(catalog))\n',
                 '        // bsr-android-ui4: resolution and FPS limit are on Home; AUDIO has nothing. bsr-android-ui5:\n'
                 '        // GRAPHICS\' settings (anisotropy, sharpening, picture fit) are left out; their defaults stay.\n'
                 '        val shownCategory = if (selected == LaunchCategory.AUDIO || selected == LaunchCategory.GRAPHICS) LaunchCategory.GENERAL else selected\n'
                 '        val shownParams = LaunchParams.forCatalog(catalog).filter { it.key != "render_resolution" && it.key != "fps_limit" }\n'
                 '        val entries = settingsEntries(shownCategory, shownParams)\n',
                 'Settings entries')
        # bsr-android-pkgread: GENERAL shows the LOAD PKG box under the folders box (the GPU driver has its DRIVER tab).
        t = once(t, '        Text(stringResource(R.string.launch_parameters_footer)',
                 '        if (shownCategory == LaunchCategory.GENERAL) BsrPkgBox() // bsr-android-pkgread: Game / Update / DLC from .pkg files\n'
                 '        Text(stringResource(R.string.launch_parameters_footer)',
                 'Settings pkg box')
        box = BSR_PKG_BOX if game['dlc'] else BSR_PKG_BOX.replace(
            '            BsrPkgButton("DLC PKG", Modifier.weight(1f)) { pkg.chooseDlcPkg() }\n', '').replace(
            'The game and its update are read from the files, nothing is unpacked. " +\n                "DLC packages are unpacked next to the game (they are small).',
            'The game and its update are read from the files, nothing is unpacked.')
        t = t.rstrip('\n') + '\n' + box
        # bsr-android-ui5: no Language row (the launcher follows the system language).
        t = once(t, '                            if (entry.slotId == "language") {\n',
                 '                            if (false && entry.slotId == "language") { // bsr-android-ui5: no Language row\n',
                 'Settings language row')
        t = once(t, '                if (selected == LaunchCategory.GENERAL) {\n                    LosslessImportRow(\n',
                 '                if (false) { // bsr-android-ui4: Lossless.dll is on Home\n                    LosslessImportRow(\n',
                 'Settings Lossless row')
        return once(t, 'private fun LosslessImportRow(', 'internal fun LosslessImportRow(', 'LosslessImportRow visibility')
    edit(java / 'feature/settings/SettingsScreen.kt', ui2_settings)
    # bsr-android-about: About without the GitHub card (it pointed at the DmC port's repository): an About box
    # with the app's version and the credits (the GPL attribution stays), and "Special Thanks to PotatoRecomp"
    # at the bottom. The launcher's own name for its maker is Quina.
    def about(t):
        if 'bsr-android-about' in t:
            return t
        t = once(t, '        Text(stringResource(R.string.about_version_fmt, BuildConfig.VERSION_NAME), color = LauncherColors.gold, fontSize = 13.sp, fontWeight = FontWeight.SemiBold)\n',
                 '', 'About version line')
        t = once(t, '        Text(stringResource(R.string.about_description), color = LauncherColors.textMuted, fontSize = 13.sp, lineHeight = 19.sp)\n',
                 '', 'About description line')
        t = once(t, '        GitHubCard()\n', '        BsrAboutCard() // bsr-android-about: version and credits instead of GitHub\n'
                 '        BsrDonateCard() // bsr-android-donate: Saweria, PayPal, USDT on Solana\n', 'About GitHub card')
        i = t.index('        // 第三方许可入口暂隐藏')
        t = t[:i] + ('        Text("Special Thanks to PotatoRecomp", color = LauncherColors.gold, fontSize = 14.sp, fontWeight = FontWeight.Bold,\n'
                     '            modifier = Modifier.fillMaxWidth().padding(top = 8.dp, bottom = 16.dp),\n'
                     '            textAlign = androidx.compose.ui.text.style.TextAlign.Center) // bsr-android-about\n') + t[i:]
        if 'import androidx.compose.foundation.clickable\n' not in t:
            t = once(t, 'import androidx.compose.foundation.border\n',
                     'import androidx.compose.foundation.border\nimport androidx.compose.foundation.clickable\n', 'About import clickable')
        if 'import androidx.compose.foundation.layout.fillMaxWidth\n' not in t:
            t = once(t, 'import androidx.compose.foundation.layout.padding\n',
                     'import androidx.compose.foundation.layout.padding\nimport androidx.compose.foundation.layout.fillMaxWidth\n', 'About import')
        return t.rstrip('\n') + '\n' + about_card_for(game)
    edit(java / 'feature/about/AboutScreen.kt', about)
    # bsr-android-about: "lxnis" in what the launcher shows becomes "Quina" (the app id stays com.lxnis.basara4:
    # changing it would install a second app beside this one, without its saves and settings).
    if (java / 'data/model/ProjectRepo.kt').is_file():
        edit(java / 'data/model/ProjectRepo.kt', lambda t: t.replace('const val OWNER = "lxnis"', 'const val OWNER = "quina"'))
    # bsr-android-ui4: 1080p (the game's own size, "native") as the last resolution profile.
    edit(java / 'data/model/MobilePresets.kt', lambda t: t if 'bsr-android-ui4' in t else once(t,
         '        MobilePreset("720p", R.string.mobile_preset_balanced),\n',
         '        MobilePreset("720p", R.string.mobile_preset_balanced),\n'
         '        MobilePreset("native", R.string.param_option_native), // bsr-android-ui4: 1080p, no resolution patch\n'
         '        MobilePreset("1440p", R.string.param_option_1440p), // bsr-android-reso1440: 2K, for fast GPUs\n',
         'MobilePresets 1080p'))
    edit(java / 'feature/mods/ModsScreen.kt', game['mods']) # bsr-android-ui3: the Patch page, per game

    # bsr-android-violet: violet over every colour, own files included.
    tinted = 0
    for path in [p for p in main_.rglob('*') if p.is_file() and p.suffix in ('.xml', '.kt', '.java')]:
        text = path.read_text(encoding='utf-8')
        new = violet(text)
        if new != text:
            path.write_text(new, encoding='utf-8')
            tinted += 1
    print(f"{game['tag']}: violet in {tinted} files")

    # bsr-android-ui3: violet into dark purple. Background from violet at the top to dark purple,
    # darker purple cards, primary buttons as a violet gradient.
    def ui3_colors(t):
        if 'bsr-android-ui3' in t:
            return t
        t = once(t, '    val backgroundTop = Color(0xFF140B26)\n', '    val backgroundTop = Color(0xFF3A1478) // bsr-android-ui3\n', 'backgroundTop')
        t = once(t, '    val backgroundBottom = Color(0xFF08050F)\n', '    val backgroundBottom = Color(0xFF0C0518)\n', 'backgroundBottom')
        t = once(t, '    val surface = Color(0xFF1a1033)\n', '    val surface = Color(0xFF1E0F3D)\n', 'surface')
        t = once(t, '    val navSurface = Color(0xFF221545)\n', '    val navSurface = Color(0xFF2A1656)\n', 'navSurface')
        return once(t, '            .background(if (primary) LauncherColors.crimson else LauncherColors.navSurface)\n',
                    '            .background(if (primary) androidx.compose.ui.graphics.Brush.linearGradient(listOf(Color(0xFF9B4DFF), Color(0xFF5B21B6)))\n'
                    '                else androidx.compose.ui.graphics.SolidColor(LauncherColors.navSurface))\n', 'ActionButton')
    edit(java / 'ui/components/LauncherComponents.kt', ui3_colors)
    def ui3_background(t):
        if 'bsr-android-ui3' in t:
            return t
        return once(t, '.background(Brush.radialGradient(listOf(LauncherColors.backgroundTop.copy(alpha = 0.55f), LauncherColors.backgroundBottom.copy(alpha = 0.85f)), radius = 950f)),',
                    '.background(Brush.verticalGradient(listOf(LauncherColors.backgroundTop.copy(alpha = 0.82f), LauncherColors.backgroundBottom.copy(alpha = 0.95f)))), // bsr-android-ui3',
                    'launcher background')
    edit(java / 'ui/LauncherScreen.kt', ui3_background)
    apply_hudpick(main_, java) # bsr-android-hudpick: Settings > HUD
    apply_saveimport(java) # bsr-android-b4ssave: B4S-Android save zips in the Save card


def apply_hudpick(main_, java):
    """bsr-android-hudpick: a HUD tab in Settings, where each item of the in-game performance panel (bsr_hud3.java) is
    ticked on or off (HudPickCard_bsr.kt from bsr_hudpick.kt; gow3data/hud.state). Run after apply_ui's Settings edits."""
    src = Path(__file__).resolve().parent / 'bsr_hudpick.kt'
    if not src.is_file():
        sys.exit(f'STOP: missing {src}')
    shutil.copyfile(src, java / 'feature/settings/HudPickCard_bsr.kt')
    # The ports copy bsr_launcher_custom/'s PerfHudOverlay.java (an older copy of bsr_hud3.java) after apply_hud; the
    # panel that reads hud.state is bsr_hud3.java, so it goes in again here, last.
    shutil.copyfile(Path(__file__).resolve().parent / 'bsr_hud3.java', java / 'game/PerfHudOverlay.java')
    edit(java / 'game/PerfHudOverlay.java', hud_race)
    edit(java / 'data/model/LaunchParams.kt', lambda t: t if 'bsr-android-hudpick' in t else once(t,
         '    DRIVER(R.string.param_category_driver),\n',
         '    DRIVER(R.string.param_category_driver),\n    HUD(R.string.bsr_param_category_hud), // bsr-android-hudpick\n',
         'LaunchCategory HUD'))
    edit(java / 'feature/settings/SettingsEntry.kt', lambda t: t if 'bsr-android-hudpick' in t else once(t,
         '    LaunchCategory.DRIVER to listOf("driver_manager"),\n',
         '    LaunchCategory.DRIVER to listOf("driver_manager"),\n    LaunchCategory.HUD to listOf("hud_pick"), // bsr-android-hudpick\n',
         'SettingsEntry HUD card'))
    edit(java / 'feature/settings/SettingsScreen.kt', lambda t: t if 'bsr-android-hudpick' in t else once(t,
         '                            if (entry.slotId == "pad_mapping") {\n                                PadMappingCard()\n                            }\n',
         '                            if (entry.slotId == "pad_mapping") {\n                                PadMappingCard()\n                            }\n'
         '                            if (entry.slotId == "hud_pick") { // bsr-android-hudpick\n'
         '                                HudPickCard()\n'
         '                            }\n',
         'SettingsScreen HUD card'))
    for values in ('values', 'values-zh-rCN'):
        path = main_ / 'res' / values / 'strings.xml'
        if path.is_file():
            edit(path, lambda t: t if 'bsr_param_category_hud' in t else once(t, '</resources>',
                 '    <string name="bsr_param_category_hud">HUD</string> <!-- bsr-android-hudpick -->\n</resources>',
                 'strings.xml HUD tab'))


def apply_saveimport(java):
    """bsr-android-b4ssave: the Save card also takes B4S-Android's save zips (B4S-save-<time>.zip). They use the same
    savedata/<user>/<title>/<dir>, <dir>.sce_sys/ layout as this runtime (runtime_savedata.c), plus a top-level
    b4s-save-manifest.json, which failed the layout check (WrongLayout). A file at the top level, beside savedata/,
    is now skipped when checking and unpacking."""
    def fix(t):
        if 'bsr-android-b4ssave' in t:
            return t
        t = once(t, '                    val name = entry.name\n                    val problem = validateEntry(name, seen, expectedTitle)\n',
                 '                    val name = entry.name\n'
                 '                    if (isForeignTopLevel(name)) continue // bsr-android-b4ssave: B4S-Android\'s manifest\n'
                 '                    val problem = validateEntry(name, seen, expectedTitle)\n', 'SaveArchive validate')
        t = once(t, '                if (name == ROOT || name == "$ROOT/") continue\n',
                 '                if (name == ROOT || name == "$ROOT/") continue\n'
                 '                if (isForeignTopLevel(name)) continue // bsr-android-b4ssave\n', 'SaveArchive extract')
        return once(t, '    /** 拒绝绝对路径、`..` 和空段（zip-slip 防护）。 */\n',
                    '    /** bsr-android-b4ssave: a file beside savedata/ (B4S-Android\'s b4s-save-manifest.json), not a save. */\n'
                    '    private fun isForeignTopLevel(name: String): Boolean = !name.contains(\'/\') && name != ROOT\n\n'
                    '    /** 拒绝绝对路径、`..` 和空段（zip-slip 防护）。 */\n', 'SaveArchive helper')
    edit(java / 'data/archive/SaveArchive.kt', fix)


def main():
    repo, assets = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    src, dst = repo / 'android-launcher', repo / 'android-launcher-bsr'
    if 'com.lxnis.dmc' not in (src / 'app/build.gradle.kts').read_text(encoding='utf-8'):
        sys.exit('STOP: android-launcher is not the DmC launcher (run dmc_android_patch.py first)')
    needed = ['bg_wallpaper.jpeg', 'icon.webp', 'ic_bsr_background.webp', 'ic_bsr_foreground.webp',
              'ic_profile_bsr.webp'] + \
             [f'ic_launcher{r}-{d}.webp' for r in ('', '_round') for d in ('mdpi', 'hdpi', 'xhdpi', 'xxhdpi', 'xxxhdpi')]
    missing = [n for n in needed if not (assets / n).is_file()]
    if missing:
        sys.exit(f'STOP: missing in {assets}: {", ".join(missing)}')

    # Fresh copy of the sources (Gradle caches in android-launcher-bsr are kept).
    shutil.copytree(src, dst, ignore=SKIP, dirs_exist_ok=True)
    keep = {'build', '.gradle', '.kotlin', '.cxx', 'local.properties'}
    for path in sorted(dst.rglob('*'), reverse=True):
        rel = path.relative_to(dst)
        if keep & set(rel.parts) or '_bsr' in path.name:
            continue
        if not (src / rel).exists():
            shutil.rmtree(path) if path.is_dir() else path.unlink()

    app = dst / 'app'
    main_ = app / 'src/main'
    java = main_ / 'java/com/gow3/android'
    edit(app / 'build.gradle.kts', lambda t: re.sub(r'versionName = "[^"]*"',  # bsr-android-version: build time, so logs tell builds apart
                                                  # bsr-android-release: BSR_VERSION (bsr_android_apk.sh) names a release build
                                                  'versionName = "' + (os.environ.get('BSR_VERSION') or '1.0-bsr-' + time.strftime('%Y%m%d.%H%M')) + '"',
         once(t, 'applicationId = "com.lxnis.dmc"', f'applicationId = "{APP_ID}"', 'applicationId')))
    edit(main_ / 'res/values/strings.xml', strings(False))
    # bsr-android-ui5: the Settings subtitle without graphics and audio (both tabs are gone).
    edit(main_ / 'res/values/strings.xml', lambda t: re.sub(r'<string name="settings_subtitle">[^<]*</string>',
         '<string name="settings_subtitle">Game folders, GPU driver, performance and controls.</string>', t))
    edit(main_ / 'res/values-zh-rCN/strings.xml', strings(True))
    edit(app / 'src/debug/res/values/strings.xml', strings(False))
    edit(java / 'game/GameActivity.java', lambda t: once(t,
         '"CUSA01022"}; // dmc-android', f'"CUSA01022","{SERIAL}"}}; // dmc-android bsr-android', 'GameActivity serials'))
    edit(java / 'data/session/GameFolderManager.kt', lambda t: once(t,
         '"CUSA01022") // dmc-android', f'"CUSA01022", "{SERIAL}") // dmc-android bsr-android', 'folder serials'))
    edit(java / 'data/PatchCatalog.kt', lambda t: once(t,
         '            "CUSA01022" to setOf("01.00", "01.03"),',
         f'            "{SERIAL}" to setOf("01.00", "01.02"), // bsr-android: Sengoku Basara 4 Sumeragi\n'
         '            "CUSA01022" to setOf("01.00", "01.03"),',
         'catalog versions'))
    edit(java / 'data/PatchCatalog.kt', lambda t: t if 'bsr-android-reso3' in t else once(once(t,
         '            "540p" -> "960×540"\n', '            "540p" -> "960×540 (Beta)" // bsr-android-reso3\n',
         'PatchCatalog 540p label'),
         '            "480p" -> "854×480"\n',
         '            "360p" -> "640×360 (Super Low Resolution)" // bsr-android-reso3\n'
         '            "480p" -> "854×480 (Experimental)" // bsr-android-reso3\n',
         'PatchCatalog 480p/360p labels'))
    catalog = repo / f'patches/God_of_War_III_Remastered_{SERIAL}.xml'
    if not catalog.is_file() or catalog.read_text(encoding='utf-8') != PATCH_XML:
        catalog.write_text(PATCH_XML, encoding='utf-8')
    # The shared runtime payload (out/bionic) carries DmC's app id in its manifest: accept it here.
    edit(java / 'game/RuntimeInstaller.java', lambda t: once(t,
         '!text.contains("\\"application_id\\": \\"" + manifestId + "\\"") ||',
         '!(text.contains("\\"application_id\\": \\"" + manifestId + "\\"") || // bsr-android: or the shared\n'
         '                  text.contains("\\"application_id\\": \\"com.lxnis.dmc\\"")) ||   // DmC payload',
         'runtime manifest identity'))

    # bsr-android-dlccard: "Update DLC" / "Choose DLC folder" on the patch page.
    (java / 'feature/mods/DlcCard_bsr.kt').write_text(DLC_CARD_KT, encoding='utf-8')
    edit(java / 'feature/mods/ModsScreen.kt', lambda t: t if 'BsrMotionBlurCard()' in t else once(t,
         '                for (group in PatchGroup.entries) {\n',
         '                BsrShadowCard() // bsr-android-shadows3\n                BsrMotionBlurCard() // bsr-android-mblur\n                BsrWideCard() // bsr-android-widetoggle\n                BsrDlcCard() // bsr-android-dlccard\n                for (group in PatchGroup.entries) {\n',
         'ModsScreen DLC card'))
    edit(java / 'feature/mods/ModsScreen.kt', lambda t: t if 'BsrPad2Card()' in t else once(t,
         '                BsrDlcCard() // bsr-android-dlccard\n',
         '                BsrPad2Card() // bsr-android-pad2\n                BsrDlcCard() // bsr-android-dlccard\n',
         'ModsScreen 2 players card'))

    # bsr-android-wide: the screen's size for the game (BSR_SCREEN_W/H; not GOW3_SCREEN_W/H, which run-bionic.sh
    # already sets from the display mode: the runtime sizes its output from those, so the app must not set them): with BSR_WIDE=1 the runtime widens the
    # render size to the screen's shape (bsr_android_patch.py, bsr-android-wide).
    edit(java / 'game/GameActivity.java', lambda t: t if 'BSR_SCREEN_W' in t else once(t,
         'env.put("FXD_FILES",FILES); env.put("GOW3_ANDROID_INPUT","1");\n',
         'env.put("FXD_FILES",FILES); env.put("GOW3_ANDROID_INPUT","1");\n'
         '            { android.util.DisplayMetrics bsrDm=new android.util.DisplayMetrics(); // bsr-android-wide\n'
         '              getWindowManager().getDefaultDisplay().getRealMetrics(bsrDm);\n'
         '              env.put("BSR_SCREEN_W",String.valueOf(bsrDm.widthPixels));\n'
         '              env.put("BSR_SCREEN_H",String.valueOf(bsrDm.heightPixels)); }\n',
         'GameActivity screen size'))
    # With BSR_WIDE in bsr.env the frame has (nearly) the screen's shape: display_stretch 0 becomes 1 for it, so the
    # surface fills the screen and the frame fills the surface (its width is rounded to 20 px: within 1 % of the
    # screen's shape, no visible stretch). Without it nothing changes (16:9 surface, bars around it).
    edit(java / 'game/GameActivity.java', lambda t: t if 'bsrWide()' in t else once(t,
         '    private int displayMode() {\n',
         '    private int displayMode() { // bsr-android-wide\n'
         '        int m = displayModeIni();\n'
         '        return m == 0 && bsrWide() ? 1 : m;\n'
         '    }\n'
         '    /** bsr-android-wide: BSR_WIDE (not 0) in gow3data/bsr.env, read once. */\n'
         '    private Boolean bsrWideOn;\n'
         '    private boolean bsrWide() {\n'
         '        if (bsrWideOn == null) {\n'
         '            bsrWideOn = false;\n'
         '            String ini = Gow3Settings.read(configIni(), "bsr_widescreen"); // the launcher\'s Widescreen switch\n'
         '            bsrWideOn = ini != null && ini.trim().equals("1");\n'
         '            try {\n'
         '                for (String l : java.nio.file.Files.readAllLines(new File(FILES + "/gow3data/bsr.env").toPath())) {\n'
         '                    l = l.trim();\n'
         '                    if (l.startsWith("BSR_WIDE=")) bsrWideOn = l.length() > 9 && l.charAt(9) != \'0\';\n'
         '                }\n'
         '            } catch (Exception ignored) {}\n'
         '            // Only a screen wider than 16:9 gets a wide frame (run-bionic.sh: bsr-android-widesize).\n'
         '            android.util.DisplayMetrics dm = new android.util.DisplayMetrics();\n'
         '            getWindowManager().getDefaultDisplay().getRealMetrics(dm);\n'
         '            int lo = Math.min(dm.widthPixels, dm.heightPixels), hi = Math.max(dm.widthPixels, dm.heightPixels);\n'
         '            if (lo <= 0 || hi * 9L <= lo * 16L + lo / 20) bsrWideOn = false;\n'
         '        }\n'
         '        return bsrWideOn;\n'
         '    }\n'
         '    private int displayModeIni() {\n',
         'GameActivity wide display mode'))

    apply_hud(main_, java) # bsr-android-port: shared with the other ports (reo_launcher.py)
    apply_pad2(java) # bsr-android-pad2: two gamepads (the 2 Players switch on the Patch page)
    apply_quina(java) # bsr-android-quina: a personal APK's own recomp module (BSR_PERSONAL=1)

    # Layout and settings back to gow3_android's (git HEAD), in the red theme (themed below).
    pattern = re.compile('|'.join(THEME_HEX), re.IGNORECASE)
    for rel in RESTORE:
        source = subprocess.run(['git', '-C', str(repo), 'show', f'HEAD:android-launcher/app/src/main/java/com/gow3/android/{rel}'],
                                capture_output=True, text=True)
        if source.returncode != 0:
            sys.exit(f'STOP: git show HEAD:{rel} failed: {source.stderr.strip()}')
        text = pattern.sub(lambda m: THEME_HEX[m.group(0).lower()] if m.group(0).islower()
                           else THEME_HEX[m.group(0).lower()].upper(), source.stdout)
        (java / rel).write_text(text, encoding='utf-8')

    # bsr-android-reso3: the 360p resolution patch as a render_resolution option (shown only
    # because the catalog has "Resolution Patch - 360p").
    edit(java / 'data/model/LaunchParams.kt', lambda t: t if '"360p"' in t else once(t,
         '                LaunchOption("480p", R.string.param_option_480p),\n',
         '                LaunchOption("360p", R.string.param_option_360p), // bsr-android-reso3\n'
         '                LaunchOption("480p", R.string.param_option_480p),\n',
         'LaunchParams 360p option'))

    # bsr-android-fps30: Basara starts at 30 FPS when fps_limit is not saved (run-bionic.sh: anything
    # but 60 is 30), so the launcher shows 30 too; it used to show 60 while the game ran at 30, and
    # picking the shown 60 saved nothing.
    edit(java / 'data/model/LaunchParams.kt', lambda t: t if 'bsr-android-fps30' in t else once(t,
         '            defaultValue = "60",\n        ),\n        LaunchParam(\n            key = "engine_fps"',
         '            defaultValue = "30", // bsr-android-fps30: what run-bionic.sh uses when nothing is saved\n'
         '        ),\n        LaunchParam(\n            key = "engine_fps"',
         'LaunchParams fps_limit default 30'))

    # bsr-android-cheats: the Cheat tab in the launcher (CheatScreen_bsr.kt from bsr_cheats_tab.kt) and in the in-game
    # menu (CheatPane_bsr.java from bsr_cheats_pane.java), after the RESTORE above (LauncherScreen.kt is gow3_android's).
    here = Path(__file__).resolve().parent
    for src_name, dst_rel in (('bsr_cheats_tab.kt', 'feature/mods/CheatScreen_bsr.kt'),
                              ('bsr_cheats_pane.java', 'game/drawer/CheatPane_bsr.java'),
                              ('bsr_cheats_badge.java', 'game/CheatBadgeOverlay_bsr.java')):
        if not (here / src_name).is_file():
            sys.exit(f'STOP: missing {here / src_name}')
        shutil.copyfile(here / src_name, java / dst_rel)
    def cheat_tab(t):
        if 'LauncherTab.CHEAT' in t:
            return t
        t = once(t, 'private enum class LauncherTab { HOME, SETTINGS, MODS, ABOUT }',
                 'private enum class LauncherTab { HOME, SETTINGS, MODS, CHEAT, ABOUT } // bsr-android-cheats', 'LauncherTab')
        t = once(t, 'import com.gow3.android.feature.mods.ModsScreen\n',
                 'import com.gow3.android.feature.mods.ModsScreen\nimport com.gow3.android.feature.mods.CheatScreen\n',
                 'LauncherScreen import')
        t = once(t, '        LauncherTab.MODS -> ModsScreen()\n',
                 '        LauncherTab.MODS -> ModsScreen()\n        LauncherTab.CHEAT -> CheatScreen() // bsr-android-cheats\n',
                 'LauncherScreen tab content')
        t = once(t, '            NavItem(LauncherTab.MODS, selectedTab == LauncherTab.MODS, stringResource(R.string.nav_mods), "☰", onTabSelected)\n',
                 '            NavItem(LauncherTab.MODS, selectedTab == LauncherTab.MODS, stringResource(R.string.nav_mods), "☰", onTabSelected)\n'
                 '            NavItem(LauncherTab.CHEAT, selectedTab == LauncherTab.CHEAT, "Cheat", "⚔", onTabSelected)\n',
                 'LauncherScreen bottom item')
        t = once(t, '        RailItem(LauncherTab.MODS, selectedTab == LauncherTab.MODS, stringResource(R.string.nav_mods), "☰", onTabSelected)\n',
                 '        RailItem(LauncherTab.MODS, selectedTab == LauncherTab.MODS, stringResource(R.string.nav_mods), "☰", onTabSelected)\n'
                 '        Spacer(Modifier.height(10.dp))\n'
                 '        RailItem(LauncherTab.CHEAT, selectedTab == LauncherTab.CHEAT, "Cheat", "⚔", onTabSelected)\n',
                 'LauncherScreen rail item')
        return t
    edit(java / 'ui/LauncherScreen.kt', cheat_tab)
    edit(java / 'game/drawer/DrawerTab.java', lambda t: t if 'CHEAT' in t else once(t,
         '    GRAPHICS,\n    CONTROLS\n', '    GRAPHICS,\n    CONTROLS,\n    CHEAT // bsr-android-cheats\n', 'DrawerTab'))
    edit(java / 'game/drawer/DrawerTabSpec.java', lambda t: t if 'case CHEAT' in t else once(t,
         '            case CONTROLS: return new DrawerTabSpec(R.string.drawer_tab_controls, R.drawable.ic_gamepad);\n',
         '            case CONTROLS: return new DrawerTabSpec(R.string.drawer_tab_controls, R.drawable.ic_gamepad);\n'
         '            case CHEAT: return new DrawerTabSpec(R.string.bsr_drawer_tab_cheat, R.drawable.ic_cheats); // bsr-android-cheats\n',
         'DrawerTabSpec'))
    def drawer(t):
        if 'CheatPane' in t:
            return t
        t = once(t, '        registerPane(new ControlsPane(ctx, callbacks));\n',
                 '        registerPane(new ControlsPane(ctx, callbacks));\n        registerPane(new CheatPane(ctx)); // bsr-android-cheats\n',
                 'GameDrawer pane')
        return once(t, '        if (pane instanceof ControlsPane) return DrawerTab.CONTROLS;\n',
                    '        if (pane instanceof ControlsPane) return DrawerTab.CONTROLS;\n'
                    '        if (pane instanceof CheatPane) return DrawerTab.CHEAT; // bsr-android-cheats\n', 'GameDrawer tabOf')
    edit(java / 'game/drawer/GameDrawer.java', drawer)
    # bsr-android-drawercenter: the in-game menu as a centred panel (wider, so the tab names fit on one line),
    # fading in and out instead of sliding from the left edge.
    def drawer_center(t):
        if 'bsr-android-drawercenter' in t:
            return t
        t = once(t, '        drawer.setTranslationX(-dp(DRAWER_WIDTH_DP));\n'
                    '        drawer.setVisibility(View.VISIBLE);\n'
                    '        drawer.animate().translationX(0).setDuration(220).start();\n',
                 '        centerPanel(); // bsr-android-drawercenter\n'
                 '        drawer.setTranslationX(0);\n'
                 '        drawer.setAlpha(0); drawer.setScaleX(0.96f); drawer.setScaleY(0.96f);\n'
                 '        drawer.setVisibility(View.VISIBLE);\n'
                 '        drawer.animate().alpha(1).scaleX(1).scaleY(1).setDuration(200).start();\n',
                 'GameDrawer open (centre)')
        t = once(t, '        drawer.animate().translationX(-dp(DRAWER_WIDTH_DP)).setDuration(200)\n',
                 '        drawer.animate().alpha(0).scaleX(0.96f).scaleY(0.96f).setDuration(180) // bsr-android-drawercenter\n',
                 'GameDrawer close (centre)')
        return once(t, '    private int dp(float n) {',
                    '    /** bsr-android-drawercenter: a box in the middle of the screen: 560 dp wide and 440 dp high at most. */\n'
                    '    private void centerPanel() {\n'
                    '        android.view.ViewGroup.LayoutParams lp = drawer.getLayoutParams();\n'
                    '        if (!(lp instanceof FrameLayout.LayoutParams)) return;\n'
                    '        android.util.DisplayMetrics m = ctx.getResources().getDisplayMetrics();\n'
                    '        FrameLayout.LayoutParams f = (FrameLayout.LayoutParams) lp;\n'
                    '        f.gravity = Gravity.CENTER;\n'
                    '        f.width = Math.min(dp(560), Math.round(m.widthPixels * 0.92f));\n'
                    '        f.height = Math.min(dp(440), Math.round(m.heightPixels * 0.8f)); // a box, not the full height\n'
                    '        f.leftMargin = 0; f.topMargin = 0; f.rightMargin = 0; f.bottomMargin = 0;\n'
                    '        drawer.setLayoutParams(f);\n'
                    '        if (drawer.getBackground() instanceof GradientDrawable)\n'
                    '            ((GradientDrawable) drawer.getBackground().mutate()).setCornerRadius(dp(18));\n'
                    '        drawer.setClipToOutline(true);\n'
                    '    }\n\n'
                    '    private int dp(float n) {', 'GameDrawer centerPanel')
    edit(java / 'game/drawer/GameDrawer.java', drawer_center)
    # The cheats that are on, top right over the game (CheatBadgeOverlay_bsr.java), above the performance panel.
    edit(java / 'game/GameActivity.java', lambda t: t if 'CheatBadgeOverlay' in t else once(t,
         '        screen.addView(perfHud,frame(-1,-1,Gravity.CENTER));\n',
         '        screen.addView(perfHud,frame(-1,-1,Gravity.CENTER));\n'
         '        screen.addView(new CheatBadgeOverlay(this),frame(-1,-1,Gravity.CENTER)); // bsr-android-cheats\n',
         'GameActivity cheat badge'))
    cheat_strings = ('    <!-- bsr-android-cheats -->\n'
                     '    <string name="bsr_drawer_tab_cheat">Cheat</string>\n'
                     '    <string name="bsr_cheat_onehit">1 Hit Kill</string>\n'
                     '    <string name="bsr_cheat_basara">BASARA gauge</string>\n'
                     '    <string name="bsr_cheat_drive">Sengoku Drive gauge</string>\n'
                     '    <string name="bsr_cheat_highjump">High Jump</string>\n')
    edit(main_ / 'res/values/strings.xml', lambda t: t if 'bsr_drawer_tab_cheat' in t else once(t,
         '</resources>', cheat_strings + '</resources>', 'strings.xml cheats'))
    edit(main_ / 'res/values/strings.xml', lambda t: t if 'bsr_cheat_godmode' in t else once(t, # bsr-android-cheats2
         '</resources>', '    <string name="bsr_cheat_godmode">God Mode</string>\n'
         '    <string name="bsr_cheat_gold">Max Gold</string>\n</resources>', 'strings.xml God Mode / Max Gold'))

    apply_pkg(main_, java, BSR_GAME) # bsr-android-port: shared with the other ports (reo_launcher.py)

    # Profile picture: Masamune's portrait instead of the initial.
    def avatar(t):
        if len(AVATAR_OLD.findall(t)) != 1:
            sys.exit('STOP: profile initial (HomeScreen.kt) not found once')
        t = AVATAR_OLD.sub(lambda m: AVATAR_NEW, t)
        missing_imports = [i for i in AVATAR_IMPORTS if i + '\n' not in t]
        first = t.index('\nimport ') + 1
        return t[:first] + ''.join(i + '\n' for i in missing_imports) + t[first:]
    edit(java / 'feature/home/HomeScreen.kt', avatar)

    # Every visible name in the launcher's code (dialogs, status lines, export file names).
    renamed = 0
    for path in list((main_ / 'java').rglob('*.kt')) + list((main_ / 'java').rglob('*.java')):
        before = path.read_bytes()
        edit(path, rename)
        renamed += path.read_bytes() != before

    # Images.
    res = main_ / 'res'
    (res / 'drawable-nodpi').mkdir(exist_ok=True)
    copies = [('bg_wallpaper.jpeg', 'drawable/bg_wallpaper.jpeg'), ('icon.webp', 'drawable/icon.webp'),
              ('ic_profile_bsr.webp', 'drawable-nodpi/ic_profile_bsr.webp'),
              ('ic_bsr_background.webp', 'drawable-nodpi/ic_bsr_background.webp'),
              ('ic_bsr_foreground.webp', 'drawable-nodpi/ic_bsr_foreground.webp')]
    for d in ('mdpi', 'hdpi', 'xhdpi', 'xxhdpi', 'xxxhdpi'):
        copies += [(f'ic_launcher-{d}.webp', f'mipmap-{d}/ic_launcher.webp'),
                   (f'ic_launcher_round-{d}.webp', f'mipmap-{d}/ic_launcher_round.webp')]
    for name, target in copies:
        shutil.copyfile(assets / name, res / target)
    for name in ('ic_launcher.xml', 'ic_launcher_round.xml'):
        (res / 'mipmap-anydpi' / name).write_text(ADAPTIVE, encoding='utf-8')

    # Sengoku Basara theme over every colour in the launcher.
    themed = 0
    for path in [p for p in main_.rglob('*') if p.is_file() and p.suffix in ('.xml', '.kt', '.java')]:
        text = path.read_text(encoding='utf-8')
        new = vergil(text)
        if new != text:
            path.write_text(new, encoding='utf-8')
            themed += 1
    print(f'Sengoku Basara launcher: theme in {themed} files')

    left = [str(p.relative_to(dst)) for p in main_.rglob('*') if p.is_file() and p.suffix in ('.xml', '.kt', '.java')
            and re.search(r'DmC|God of War|战神', p.read_text(encoding='utf-8', errors='replace'))]
    print(f'Sengoku Basara launcher: {dst} (app id {APP_ID}, "{APP_NAME}", gow3_android layout, {renamed} code files renamed, '
          f'{len(copies)} images)')
    if left:
        print('  still mentioning DmC/God of War: ' + ', '.join(left))

    # bsr-android-custom: your own launcher files. Everything in bsr_launcher_custom/ (next to this
    # script) is copied over android-launcher-bsr last, with the same relative path, e.g.
    #   bsr_launcher_custom/app/src/main/java/com/gow3/android/LaunchParameters.kt
    # so your layout edits survive every build (the rest of the launcher is made fresh each time).
    custom = Path(__file__).resolve().parent / 'bsr_launcher_custom'
    if custom.is_dir():
        files = [f for f in custom.rglob('*') if f.is_file()]
        for f in files:
            target = dst / f.relative_to(custom)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(f, target)
        print(f'Sengoku Basara launcher: {len(files)} own files from {custom}')
        if (java / 'game/PerfHudOverlay.java').is_file():
            edit(java / 'game/PerfHudOverlay.java', hud_race) # bsr-android-hudrace
        for f in files:
            print('  ' + str(f.relative_to(custom)))

    apply_ui(dst, main_, java, BSR_GAME) # bsr-android-port: shared with the other ports (reo_launcher.py)


if __name__ == '__main__':
    main()
