#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Dynasty Warriors 8: Xtreme Legends Complete Edition launcher for Android: a copy of dmc_android's
launcher (android-launcher, as dmc_android_patch.py left it) in android-launcher-dw8, with
  - app id com.lxnis.dw8xl (installs next to the other ports), name "Dynasty Warriors 8: Xtreme Legends";
  - CUSA00365 accepted as a game folder, every DmC / God of War text renamed (dw8_android_patch.py
    and run-bionic.sh carry the game's runtime work and settings);
  - Sengoku Basara's launcher work (bsr_launcher.py): Load Folder / Load PKG (B4S-Android's .pkg
    reader: the game played straight from the .pkg), the redesigned Home / Settings / About, the
    stats panel, the violet theme, the in-game menu as a centred box, and a personal APK's own recomp
    module (dw8_android_apk.sh: debug builds only, never shared);
  - icon, adaptive icon, wallpaper and profile picture from dw8_assets_violet/ (the launcher's own
    art, make_dw8_assets.py: no game images).
The DmC launcher is not touched. Every run copies it again and redoes all of this.
Based on gow3_android by zFitness (https://github.com/zFitness/gow3_android), GPL-2.0-or-later.
    python3 dw8_launcher.py /path/to/dmc_android /path/to/dw8_assets_violet
"""
import os
import re
import shutil
import time
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bsr_launcher as B  # dw8-android-port: Sengoku Basara's launcher work (Load PKG, the redesign, About)

APP_ID = 'com.lxnis.dw8xl'
APP_NAME = 'Dynasty Warriors 8: Xtreme Legends'
SHORT = 'Dynasty Warriors 8 XL'
FILE_TAG = 'DW8'
SERIAL = 'CUSA00365'
SKIP = shutil.ignore_patterns('build', '.gradle', '.kotlin', '.cxx', 'local.properties')
PATCH_XML_RESO = f'''<?xml version='1.0' encoding='utf-8'?>
<Patch>
    <TitleID>
        <ID>{SERIAL}</ID>
    </TitleID>
    <!-- dw8-android-reso: Dynasty Warriors 8: Xtreme Legends Complete Edition (CUSA00365, eboot 01.03). The KTGL engine keeps
         its screen size in the graphics device, copied at device creation from the configuration the game fills at
         0x921085 (1920x1080 and a second size); the post-process chain sizes its targets from it. Other screen-sized
         targets carry the size as immediates: the display buffers, the G-buffer and three more. Found by DW8XL PC Port
         (worrycloud23, patches/DW8XL.xml, GPL-2.0) for CUSA00159; the same sites here, found by their code.
         dw8-android-reso2: 1.0 left the picture cut (the scene drawn at 1920x1080 into the smaller targets):
         also the two view setups (width, height, 0, 0, 0, 1.0 to 0xb3b840) and the default viewport table.
         dw8-android-reso3: 1.1 still showed the 3D scene's top-left part: the cameras' and passes' float screen
         sizes (DW8XL PC Port's camera_aspect sites, widened there for ultrawide; here width and height) and the
         viewport rectangles in the data (full screen and the two-player halves). -->
    <Metadata Title="Dynasty Warriors 8: Xtreme Legends" Name="Resolution Patch - 360p" Note="Renders the game at 640x360 (UI included) and scales it to the screen: the KTGL engine's screen size (configuration, eboot 0x921085), the display buffers, the G-buffer and three more targets (DW8XL PC Port's sites), the view setups and viewport tables, and the cameras' and passes' float screen sizes (DW8XL PC Port's ultrawide sites, here width and height). Experimental." Author="dw8-android-reso" PatchVer="1.2" AppVer="01.00" AppElf="eboot.bin" isEnabled="false">
        <PatchList>
            <Line Type="bytes" Address="0x92108b" Value="80020000" Pattern="06 00 4c 8d 75 88 c7 85 30 ff ff ff 80 07 00 00 c7 85 34 ff" At="0xc" />
            <Line Type="bytes" Address="0x921095" Value="68010000" Pattern="ff ff 80 07 00 00 c7 85 34 ff ff ff 38 04 00 00 c7 85 38 ff" At="0xc" />
            <Line Type="bytes" Address="0x9210db" Value="80020000" Pattern="ff ff 00 00 00 00 c7 85 50 ff ff ff 80 07 00 00 c7 85 54 ff" At="0xc" />
            <Line Type="bytes" Address="0x9210e5" Value="68010000" Pattern="ff ff 80 07 00 00 c7 85 54 ff ff ff 38 04 00 00 c7 85 58 ff" At="0xc" />
            <Line Type="bytes" Address="0x6a329a" Value="80020000" Pattern="00 49 8b 3e c7 04 24 00 00 00 00 be 80 07 00 00 ba 38 04 00" At="0xc" />
            <Line Type="bytes" Address="0x6a329f" Value="68010000" Pattern="04 24 00 00 00 00 be 80 07 00 00 ba 38 04 00 00 b9 01 00 00" At="0xc" />
            <Line Type="bytes" Address="0x6a32dc" Value="80020000" Pattern="8d 7b 28 e8 94 c4 fe ff e8 cf 4e 37 00 49 8b 3e c7 04 24 01 00 00 00 be 80 07 00 00 ba 38" At="0x18" />
            <Line Type="bytes" Address="0x6a32e1" Value="68010000" Pattern="c4 fe ff e8 cf 4e 37 00 49 8b 3e c7 04 24 01 00 00 00 be 80 07 00 00 ba 38 04 00 00 b9 01" At="0x18" />
            <Line Type="bytes" Address="0x6a331f" Value="80020000" Pattern="8d 7b 50 e8 51 c4 fe ff e8 8c 4e 37 00 49 8b 3e c7 04 24 01 00 00 00 be 80 07 00 00 ba 38" At="0x18" />
            <Line Type="bytes" Address="0x6a3324" Value="68010000" Pattern="c4 fe ff e8 8c 4e 37 00 49 8b 3e c7 04 24 01 00 00 00 be 80 07 00 00 ba 38 04 00 00 b9 01" At="0x18" />
            <Line Type="bytes" Address="0x6e7afd" Value="80020000" Pattern="02 00 00 e8 c7 06 33 00 48 89 df be 80 07 00 00 ba 38 04 00" At="0xc" />
            <Line Type="bytes" Address="0x6e7b02" Value="68010000" Pattern="06 33 00 48 89 df be 80 07 00 00 ba 38 04 00 00 e8 15 32 00" At="0xc" />
            <Line Type="bytes" Address="0x97fcf7" Value="80020000" Pattern="85 c0 0f 84 b6 00 00 00 48 89 df be 80 07 00 00 ba 38 04 00" At="0xc" />
            <Line Type="bytes" Address="0x97fcfc" Value="68010000" Pattern="00 00 00 48 89 df be 80 07 00 00 ba 38 04 00 00 e8 4b b9 fd" At="0xc" />
            <Line Type="bytes" Address="0x557ae4" Value="80020000" Pattern="c3 41 39 df 0f 85 fe fe ff ff 48 b8 80 07 00 00 38 04 00 00" At="0xc" />
            <Line Type="bytes" Address="0x557ae8" Value="68010000" Pattern="0f 85 fe fe ff ff 48 b8 80 07 00 00 38 04 00 00 48 89 45 b8" At="0xc" />
            <Line Type="bytes" Address="0x5593fd" Value="80020000" Pattern="48 8d 05 08 93 f3 00 48 8b 18 48 b8 80 07 00 00 38 04 00 00" At="0xc" />
            <Line Type="bytes" Address="0x559401" Value="68010000" Pattern="93 f3 00 48 8b 18 48 b8 80 07 00 00 38 04 00 00 48 89 45 c8" At="0xc" />
            <Line Type="bytes" Address="0xdeedf8" Value="80020000" Pattern="00 00 00 00 00 00 00 00 00 00 00 00 80 07 00 00 38 04 00 00" At="0xc" />
            <Line Type="bytes" Address="0xdeedfc" Value="68010000" Pattern="00 00 00 00 40 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 80 07 00 00 38 04 00 00 00 00" At="0x18" />
            <Line Type="bytes" Address="0xdeee18" Value="80020000" Pattern="00 00 80 3f 00 00 00 00 00 00 00 00 80 07 00 00 38 04 00 00" At="0xc" />
            <Line Type="bytes" Address="0xdeee1c" Value="68010000" Pattern="00 00 00 00 00 00 80 3f 00 00 80 3f 00 00 00 00 00 00 00 00 80 07 00 00 38 04 00 00 00 00" At="0x18" />
            <Line Type="bytes" Address="0x4175b5" Value="00002044" Pattern="00 00 00 48 01 c6 c7 85 48 af ff ff 00 00 f0 44 c7 85 4c af ff ff 00 00 87 44 49 8b 94 24" At="0xc" />
            <Line Type="bytes" Address="0x4175bf" Value="0000b443" Pattern="ff ff 00 00 f0 44 c7 85 4c af ff ff 00 00 87 44 49 8b 94 24" At="0xc" />
            <Line Type="bytes" Address="0x4188e0" Value="00002044" Pattern="80 49 8d b4 84 a4 00 00 00 c7 45 c8 00 00 f0 44 c7 45 cc 00 00 87 44 49 8b 96" At="0xc" />
            <Line Type="bytes" Address="0x4188e7" Value="0000b443" Pattern="00 00 c7 45 c8 00 00 f0 44 c7 45 cc 00 00 87 44 49 8b 96 80" At="0xc" />
            <Line Type="bytes" Address="0x422ab5" Value="00002044" Pattern="00 00 00 48 01 c6 c7 85 48 af ff ff 00 00 f0 44 c7 85 4c af ff ff 00 00 87 44 49 8b 54 24" At="0xc" />
            <Line Type="bytes" Address="0x422abf" Value="0000b443" Pattern="ff ff 00 00 f0 44 c7 85 4c af ff ff 00 00 87 44 49 8b 54 24" At="0xc" />
            <Line Type="bytes" Address="0x423bd0" Value="00002044" Pattern="80 49 8d b4 84 a4 00 00 00 c7 45 c8 00 00 f0 44 c7 45 cc 00 00 87 44 49 8b 56" At="0xc" />
            <Line Type="bytes" Address="0x423bd7" Value="0000b443" Pattern="00 00 c7 45 c8 00 00 f0 44 c7 45 cc 00 00 87 44 49 8b 56 08" At="0xc" />
            <Line Type="bytes" Address="0x78ddc0" Value="00002044" Pattern="00 00 c7 46 34 00 00 00 00 c7 46 38 00 00 f0 44 c7 46 3c 00" At="0xc" />
            <Line Type="bytes" Address="0x78ddc7" Value="0000b443" Pattern="00 00 c7 46 38 00 00 f0 44 c7 46 3c 00 00 87 44 89 46 08 c3" At="0xc" />
            <Line Type="bytes" Address="0x852432" Value="00002044" Pattern="00 00 00 00 00 00 c7 81 d0 00 00 00 00 00 f0 44 c7 81 d4 00" At="0xc" />
            <Line Type="bytes" Address="0x85243c" Value="0000b443" Pattern="00 00 00 00 f0 44 c7 81 d4 00 00 00 00 00 87 44 c6 81 c0 00" At="0xc" />
            <Line Type="bytes" Address="0x866a1a" Value="00002044" Pattern="00 00 00 00 00 00 c7 87 c8 00 00 00 00 00 f0 44 c7 87 cc 00" At="0xc" />
            <Line Type="bytes" Address="0x866a24" Value="0000b443" Pattern="00 00 00 00 f0 44 c7 87 cc 00 00 00 00 00 87 44 25 ff 00 ff" At="0xc" />
            <Line Type="bytes" Address="0x918135" Value="00002044" Pattern="00 00 00 00 00 00 c7 83 30 8d 00 00 00 00 f0 44 c7 83 34 8d" At="0xc" />
            <Line Type="bytes" Address="0x91813f" Value="0000b443" Pattern="00 00 00 00 f0 44 c7 83 34 8d 00 00 00 00 87 44 c6 83 01 8d" At="0xc" />
            <Line Type="bytes" Address="0x978ae2" Value="00002044" Pattern="00 00 00 00 00 00 c7 83 68 02 00 00 00 00 f0 44 c7 83 6c 02 00 00 00 00 87 44 c5 f8 29 8b" At="0xc" />
            <Line Type="bytes" Address="0x978aec" Value="0000b443" Pattern="00 00 00 00 f0 44 c7 83 6c 02 00 00 00 00 87 44 c5 f8 29 8b" At="0xc" />
            <Line Type="bytes" Address="0x978ccc" Value="00002044" Pattern="00 00 00 00 00 00 c7 83 68 02 00 00 00 00 f0 44 c7 83 6c 02 00 00 00 00 87 44 c5 f8 29 83 30 02 00 00 c5 f8 29 93 40 02 00 00 c5 f8 29 8b 50 02 00 00 c7 83 70 02 00 00 00 00 00 00 c7 83 74 02 00 00 00 00 20 42 c7 83 78 02 00 00 00 00 00 00 c7 83 7c 02 00 00 00 00 00 00 66 c7 83 80 02 00 00 01 00 41" At="0xc" />
            <Line Type="bytes" Address="0x978cd6" Value="0000b443" Pattern="00 00 00 00 f0 44 c7 83 6c 02 00 00 00 00 87 44 c5 f8 29 83 30 02 00 00 c5 f8 29 93 40 02 00 00 c5 f8 29 8b 50 02 00 00 c7 83 70 02 00 00 00 00 00 00 c7 83 74 02 00 00 00 00 20 42 c7 83 78 02 00 00 00 00 00 00 c7 83 7c 02 00 00 00 00 00 00 66 c7 83 80 02 00 00 01 00 41" At="0xc" />
            <Line Type="bytes" Address="0x9791f7" Value="00002044" Pattern="00 00 00 00 00 00 c7 83 68 02 00 00 00 00 f0 44 c7 83 6c 02 00 00 00 00 87 44 c5 f8 29 83 30 02 00 00 c5 f8 29 93 40 02 00 00 c5 f8 29 8b 50 02 00 00 c7 83 70 02 00 00 00 00 00 00 c7 83 74 02 00 00 00 00 20 42 c7 83 78 02 00 00 00 00 00 00 c7 83 7c 02 00 00 00 00 00 00 66 c7 83 80 02 00 00 01 00 49" At="0xc" />
            <Line Type="bytes" Address="0x979201" Value="0000b443" Pattern="00 00 00 00 f0 44 c7 83 6c 02 00 00 00 00 87 44 c5 f8 29 83 30 02 00 00 c5 f8 29 93 40 02 00 00 c5 f8 29 8b 50 02 00 00 c7 83 70 02 00 00 00 00 00 00 c7 83 74 02 00 00 00 00 20 42 c7 83 78 02 00 00 00 00 00 00 c7 83 7c 02 00 00 00 00 00 00 66 c7 83 80 02 00 00 01 00 49" At="0xc" />
            <Line Type="bytes" Address="0xdf8ec4" Value="00002044" Pattern="00 40 9c 47 00 00 00 00 00 00 00 00 00 00 f0 44 00 00 07 44" At="0xc" />
            <Line Type="bytes" Address="0xdf8ec8" Value="00003443" Pattern="00 00 00 00 00 00 00 00 00 00 f0 44 00 00 07 44 00 00 20 42" At="0xc" />
            <Line Type="bytes" Address="0xdf8edc" Value="00003443" Pattern="00 00 80 42 00 40 9c 47 00 00 00 00 00 00 07 44 00 00 f0 44" At="0xc" />
            <Line Type="bytes" Address="0xdf8ee0" Value="00002044" Pattern="00 40 9c 47 00 00 00 00 00 00 07 44 00 00 f0 44 00 00 07 44" At="0xc" />
            <Line Type="bytes" Address="0xdf8ee4" Value="00003443" Pattern="00 00 00 00 00 00 07 44 00 00 f0 44 00 00 07 44 00 00 00 00" At="0xc" />
            <Line Type="bytes" Address="0xdf8f04" Value="00002044" Pattern="00 40 9c 47 00 00 00 00 00 00 00 00 00 00 f0 44 00 00 87 44 00 00 20 42" At="0xc" />
            <Line Type="bytes" Address="0xdf8f08" Value="0000b443" Pattern="00 00 00 00 00 00 00 00 00 00 f0 44 00 00 87 44 00 00 20 42" At="0xc" />
            <Line Type="bytes" Address="0xdf8f20" Value="00002044" Pattern="00 40 9c 47 00 00 00 00 00 00 00 00 00 00 f0 44 00 00 87 44 00 00 00 00" At="0xc" />
            <Line Type="bytes" Address="0xdf8f24" Value="0000b443" Pattern="00 00 00 00 00 00 00 00 00 00 f0 44 00 00 87 44 00 00 00 00" At="0xc" />
            <Line Type="bytes" Address="0xdf8f74" Value="00002044" Pattern="00 40 9c 47 00 00 00 00 00 00 00 00 00 00 f0 44 00 00 87 44 00 00 8c 42" At="0xc" />
            <Line Type="bytes" Address="0xdf8f78" Value="0000b443" Pattern="00 00 00 00 00 00 00 00 00 00 f0 44 00 00 87 44 00 00 8c 42" At="0xc" />
        </PatchList>
    </Metadata>
    <Metadata Title="Dynasty Warriors 8: Xtreme Legends" Name="Resolution Patch - 480p" Note="Renders the game at 854x480 (UI included) and scales it to the screen: the KTGL engine's screen size (configuration, eboot 0x921085), the display buffers, the G-buffer and three more targets (DW8XL PC Port's sites), the view setups and viewport tables, and the cameras' and passes' float screen sizes (DW8XL PC Port's ultrawide sites, here width and height). Experimental." Author="dw8-android-reso" PatchVer="1.2" AppVer="01.00" AppElf="eboot.bin" isEnabled="false">
        <PatchList>
            <Line Type="bytes" Address="0x92108b" Value="56030000" Pattern="06 00 4c 8d 75 88 c7 85 30 ff ff ff 80 07 00 00 c7 85 34 ff" At="0xc" />
            <Line Type="bytes" Address="0x921095" Value="e0010000" Pattern="ff ff 80 07 00 00 c7 85 34 ff ff ff 38 04 00 00 c7 85 38 ff" At="0xc" />
            <Line Type="bytes" Address="0x9210db" Value="56030000" Pattern="ff ff 00 00 00 00 c7 85 50 ff ff ff 80 07 00 00 c7 85 54 ff" At="0xc" />
            <Line Type="bytes" Address="0x9210e5" Value="e0010000" Pattern="ff ff 80 07 00 00 c7 85 54 ff ff ff 38 04 00 00 c7 85 58 ff" At="0xc" />
            <Line Type="bytes" Address="0x6a329a" Value="56030000" Pattern="00 49 8b 3e c7 04 24 00 00 00 00 be 80 07 00 00 ba 38 04 00" At="0xc" />
            <Line Type="bytes" Address="0x6a329f" Value="e0010000" Pattern="04 24 00 00 00 00 be 80 07 00 00 ba 38 04 00 00 b9 01 00 00" At="0xc" />
            <Line Type="bytes" Address="0x6a32dc" Value="56030000" Pattern="8d 7b 28 e8 94 c4 fe ff e8 cf 4e 37 00 49 8b 3e c7 04 24 01 00 00 00 be 80 07 00 00 ba 38" At="0x18" />
            <Line Type="bytes" Address="0x6a32e1" Value="e0010000" Pattern="c4 fe ff e8 cf 4e 37 00 49 8b 3e c7 04 24 01 00 00 00 be 80 07 00 00 ba 38 04 00 00 b9 01" At="0x18" />
            <Line Type="bytes" Address="0x6a331f" Value="56030000" Pattern="8d 7b 50 e8 51 c4 fe ff e8 8c 4e 37 00 49 8b 3e c7 04 24 01 00 00 00 be 80 07 00 00 ba 38" At="0x18" />
            <Line Type="bytes" Address="0x6a3324" Value="e0010000" Pattern="c4 fe ff e8 8c 4e 37 00 49 8b 3e c7 04 24 01 00 00 00 be 80 07 00 00 ba 38 04 00 00 b9 01" At="0x18" />
            <Line Type="bytes" Address="0x6e7afd" Value="56030000" Pattern="02 00 00 e8 c7 06 33 00 48 89 df be 80 07 00 00 ba 38 04 00" At="0xc" />
            <Line Type="bytes" Address="0x6e7b02" Value="e0010000" Pattern="06 33 00 48 89 df be 80 07 00 00 ba 38 04 00 00 e8 15 32 00" At="0xc" />
            <Line Type="bytes" Address="0x97fcf7" Value="56030000" Pattern="85 c0 0f 84 b6 00 00 00 48 89 df be 80 07 00 00 ba 38 04 00" At="0xc" />
            <Line Type="bytes" Address="0x97fcfc" Value="e0010000" Pattern="00 00 00 48 89 df be 80 07 00 00 ba 38 04 00 00 e8 4b b9 fd" At="0xc" />
            <Line Type="bytes" Address="0x557ae4" Value="56030000" Pattern="c3 41 39 df 0f 85 fe fe ff ff 48 b8 80 07 00 00 38 04 00 00" At="0xc" />
            <Line Type="bytes" Address="0x557ae8" Value="e0010000" Pattern="0f 85 fe fe ff ff 48 b8 80 07 00 00 38 04 00 00 48 89 45 b8" At="0xc" />
            <Line Type="bytes" Address="0x5593fd" Value="56030000" Pattern="48 8d 05 08 93 f3 00 48 8b 18 48 b8 80 07 00 00 38 04 00 00" At="0xc" />
            <Line Type="bytes" Address="0x559401" Value="e0010000" Pattern="93 f3 00 48 8b 18 48 b8 80 07 00 00 38 04 00 00 48 89 45 c8" At="0xc" />
            <Line Type="bytes" Address="0xdeedf8" Value="56030000" Pattern="00 00 00 00 00 00 00 00 00 00 00 00 80 07 00 00 38 04 00 00" At="0xc" />
            <Line Type="bytes" Address="0xdeedfc" Value="e0010000" Pattern="00 00 00 00 40 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 80 07 00 00 38 04 00 00 00 00" At="0x18" />
            <Line Type="bytes" Address="0xdeee18" Value="56030000" Pattern="00 00 80 3f 00 00 00 00 00 00 00 00 80 07 00 00 38 04 00 00" At="0xc" />
            <Line Type="bytes" Address="0xdeee1c" Value="e0010000" Pattern="00 00 00 00 00 00 80 3f 00 00 80 3f 00 00 00 00 00 00 00 00 80 07 00 00 38 04 00 00 00 00" At="0x18" />
            <Line Type="bytes" Address="0x4175b5" Value="00805544" Pattern="00 00 00 48 01 c6 c7 85 48 af ff ff 00 00 f0 44 c7 85 4c af ff ff 00 00 87 44 49 8b 94 24" At="0xc" />
            <Line Type="bytes" Address="0x4175bf" Value="0000f043" Pattern="ff ff 00 00 f0 44 c7 85 4c af ff ff 00 00 87 44 49 8b 94 24" At="0xc" />
            <Line Type="bytes" Address="0x4188e0" Value="00805544" Pattern="80 49 8d b4 84 a4 00 00 00 c7 45 c8 00 00 f0 44 c7 45 cc 00 00 87 44 49 8b 96" At="0xc" />
            <Line Type="bytes" Address="0x4188e7" Value="0000f043" Pattern="00 00 c7 45 c8 00 00 f0 44 c7 45 cc 00 00 87 44 49 8b 96 80" At="0xc" />
            <Line Type="bytes" Address="0x422ab5" Value="00805544" Pattern="00 00 00 48 01 c6 c7 85 48 af ff ff 00 00 f0 44 c7 85 4c af ff ff 00 00 87 44 49 8b 54 24" At="0xc" />
            <Line Type="bytes" Address="0x422abf" Value="0000f043" Pattern="ff ff 00 00 f0 44 c7 85 4c af ff ff 00 00 87 44 49 8b 54 24" At="0xc" />
            <Line Type="bytes" Address="0x423bd0" Value="00805544" Pattern="80 49 8d b4 84 a4 00 00 00 c7 45 c8 00 00 f0 44 c7 45 cc 00 00 87 44 49 8b 56" At="0xc" />
            <Line Type="bytes" Address="0x423bd7" Value="0000f043" Pattern="00 00 c7 45 c8 00 00 f0 44 c7 45 cc 00 00 87 44 49 8b 56 08" At="0xc" />
            <Line Type="bytes" Address="0x78ddc0" Value="00805544" Pattern="00 00 c7 46 34 00 00 00 00 c7 46 38 00 00 f0 44 c7 46 3c 00" At="0xc" />
            <Line Type="bytes" Address="0x78ddc7" Value="0000f043" Pattern="00 00 c7 46 38 00 00 f0 44 c7 46 3c 00 00 87 44 89 46 08 c3" At="0xc" />
            <Line Type="bytes" Address="0x852432" Value="00805544" Pattern="00 00 00 00 00 00 c7 81 d0 00 00 00 00 00 f0 44 c7 81 d4 00" At="0xc" />
            <Line Type="bytes" Address="0x85243c" Value="0000f043" Pattern="00 00 00 00 f0 44 c7 81 d4 00 00 00 00 00 87 44 c6 81 c0 00" At="0xc" />
            <Line Type="bytes" Address="0x866a1a" Value="00805544" Pattern="00 00 00 00 00 00 c7 87 c8 00 00 00 00 00 f0 44 c7 87 cc 00" At="0xc" />
            <Line Type="bytes" Address="0x866a24" Value="0000f043" Pattern="00 00 00 00 f0 44 c7 87 cc 00 00 00 00 00 87 44 25 ff 00 ff" At="0xc" />
            <Line Type="bytes" Address="0x918135" Value="00805544" Pattern="00 00 00 00 00 00 c7 83 30 8d 00 00 00 00 f0 44 c7 83 34 8d" At="0xc" />
            <Line Type="bytes" Address="0x91813f" Value="0000f043" Pattern="00 00 00 00 f0 44 c7 83 34 8d 00 00 00 00 87 44 c6 83 01 8d" At="0xc" />
            <Line Type="bytes" Address="0x978ae2" Value="00805544" Pattern="00 00 00 00 00 00 c7 83 68 02 00 00 00 00 f0 44 c7 83 6c 02 00 00 00 00 87 44 c5 f8 29 8b" At="0xc" />
            <Line Type="bytes" Address="0x978aec" Value="0000f043" Pattern="00 00 00 00 f0 44 c7 83 6c 02 00 00 00 00 87 44 c5 f8 29 8b" At="0xc" />
            <Line Type="bytes" Address="0x978ccc" Value="00805544" Pattern="00 00 00 00 00 00 c7 83 68 02 00 00 00 00 f0 44 c7 83 6c 02 00 00 00 00 87 44 c5 f8 29 83 30 02 00 00 c5 f8 29 93 40 02 00 00 c5 f8 29 8b 50 02 00 00 c7 83 70 02 00 00 00 00 00 00 c7 83 74 02 00 00 00 00 20 42 c7 83 78 02 00 00 00 00 00 00 c7 83 7c 02 00 00 00 00 00 00 66 c7 83 80 02 00 00 01 00 41" At="0xc" />
            <Line Type="bytes" Address="0x978cd6" Value="0000f043" Pattern="00 00 00 00 f0 44 c7 83 6c 02 00 00 00 00 87 44 c5 f8 29 83 30 02 00 00 c5 f8 29 93 40 02 00 00 c5 f8 29 8b 50 02 00 00 c7 83 70 02 00 00 00 00 00 00 c7 83 74 02 00 00 00 00 20 42 c7 83 78 02 00 00 00 00 00 00 c7 83 7c 02 00 00 00 00 00 00 66 c7 83 80 02 00 00 01 00 41" At="0xc" />
            <Line Type="bytes" Address="0x9791f7" Value="00805544" Pattern="00 00 00 00 00 00 c7 83 68 02 00 00 00 00 f0 44 c7 83 6c 02 00 00 00 00 87 44 c5 f8 29 83 30 02 00 00 c5 f8 29 93 40 02 00 00 c5 f8 29 8b 50 02 00 00 c7 83 70 02 00 00 00 00 00 00 c7 83 74 02 00 00 00 00 20 42 c7 83 78 02 00 00 00 00 00 00 c7 83 7c 02 00 00 00 00 00 00 66 c7 83 80 02 00 00 01 00 49" At="0xc" />
            <Line Type="bytes" Address="0x979201" Value="0000f043" Pattern="00 00 00 00 f0 44 c7 83 6c 02 00 00 00 00 87 44 c5 f8 29 83 30 02 00 00 c5 f8 29 93 40 02 00 00 c5 f8 29 8b 50 02 00 00 c7 83 70 02 00 00 00 00 00 00 c7 83 74 02 00 00 00 00 20 42 c7 83 78 02 00 00 00 00 00 00 c7 83 7c 02 00 00 00 00 00 00 66 c7 83 80 02 00 00 01 00 49" At="0xc" />
            <Line Type="bytes" Address="0xdf8ec4" Value="00805544" Pattern="00 40 9c 47 00 00 00 00 00 00 00 00 00 00 f0 44 00 00 07 44" At="0xc" />
            <Line Type="bytes" Address="0xdf8ec8" Value="00007043" Pattern="00 00 00 00 00 00 00 00 00 00 f0 44 00 00 07 44 00 00 20 42" At="0xc" />
            <Line Type="bytes" Address="0xdf8edc" Value="00007043" Pattern="00 00 80 42 00 40 9c 47 00 00 00 00 00 00 07 44 00 00 f0 44" At="0xc" />
            <Line Type="bytes" Address="0xdf8ee0" Value="00805544" Pattern="00 40 9c 47 00 00 00 00 00 00 07 44 00 00 f0 44 00 00 07 44" At="0xc" />
            <Line Type="bytes" Address="0xdf8ee4" Value="00007043" Pattern="00 00 00 00 00 00 07 44 00 00 f0 44 00 00 07 44 00 00 00 00" At="0xc" />
            <Line Type="bytes" Address="0xdf8f04" Value="00805544" Pattern="00 40 9c 47 00 00 00 00 00 00 00 00 00 00 f0 44 00 00 87 44 00 00 20 42" At="0xc" />
            <Line Type="bytes" Address="0xdf8f08" Value="0000f043" Pattern="00 00 00 00 00 00 00 00 00 00 f0 44 00 00 87 44 00 00 20 42" At="0xc" />
            <Line Type="bytes" Address="0xdf8f20" Value="00805544" Pattern="00 40 9c 47 00 00 00 00 00 00 00 00 00 00 f0 44 00 00 87 44 00 00 00 00" At="0xc" />
            <Line Type="bytes" Address="0xdf8f24" Value="0000f043" Pattern="00 00 00 00 00 00 00 00 00 00 f0 44 00 00 87 44 00 00 00 00" At="0xc" />
            <Line Type="bytes" Address="0xdf8f74" Value="00805544" Pattern="00 40 9c 47 00 00 00 00 00 00 00 00 00 00 f0 44 00 00 87 44 00 00 8c 42" At="0xc" />
            <Line Type="bytes" Address="0xdf8f78" Value="0000f043" Pattern="00 00 00 00 00 00 00 00 00 00 f0 44 00 00 87 44 00 00 8c 42" At="0xc" />
        </PatchList>
    </Metadata>
    <Metadata Title="Dynasty Warriors 8: Xtreme Legends" Name="Resolution Patch - 540p" Note="Renders the game at 960x540 (UI included) and scales it to the screen: the KTGL engine's screen size (configuration, eboot 0x921085), the display buffers, the G-buffer and three more targets (DW8XL PC Port's sites), the view setups and viewport tables, and the cameras' and passes' float screen sizes (DW8XL PC Port's ultrawide sites, here width and height). Experimental." Author="dw8-android-reso" PatchVer="1.2" AppVer="01.00" AppElf="eboot.bin" isEnabled="false">
        <PatchList>
            <Line Type="bytes" Address="0x92108b" Value="c0030000" Pattern="06 00 4c 8d 75 88 c7 85 30 ff ff ff 80 07 00 00 c7 85 34 ff" At="0xc" />
            <Line Type="bytes" Address="0x921095" Value="1c020000" Pattern="ff ff 80 07 00 00 c7 85 34 ff ff ff 38 04 00 00 c7 85 38 ff" At="0xc" />
            <Line Type="bytes" Address="0x9210db" Value="c0030000" Pattern="ff ff 00 00 00 00 c7 85 50 ff ff ff 80 07 00 00 c7 85 54 ff" At="0xc" />
            <Line Type="bytes" Address="0x9210e5" Value="1c020000" Pattern="ff ff 80 07 00 00 c7 85 54 ff ff ff 38 04 00 00 c7 85 58 ff" At="0xc" />
            <Line Type="bytes" Address="0x6a329a" Value="c0030000" Pattern="00 49 8b 3e c7 04 24 00 00 00 00 be 80 07 00 00 ba 38 04 00" At="0xc" />
            <Line Type="bytes" Address="0x6a329f" Value="1c020000" Pattern="04 24 00 00 00 00 be 80 07 00 00 ba 38 04 00 00 b9 01 00 00" At="0xc" />
            <Line Type="bytes" Address="0x6a32dc" Value="c0030000" Pattern="8d 7b 28 e8 94 c4 fe ff e8 cf 4e 37 00 49 8b 3e c7 04 24 01 00 00 00 be 80 07 00 00 ba 38" At="0x18" />
            <Line Type="bytes" Address="0x6a32e1" Value="1c020000" Pattern="c4 fe ff e8 cf 4e 37 00 49 8b 3e c7 04 24 01 00 00 00 be 80 07 00 00 ba 38 04 00 00 b9 01" At="0x18" />
            <Line Type="bytes" Address="0x6a331f" Value="c0030000" Pattern="8d 7b 50 e8 51 c4 fe ff e8 8c 4e 37 00 49 8b 3e c7 04 24 01 00 00 00 be 80 07 00 00 ba 38" At="0x18" />
            <Line Type="bytes" Address="0x6a3324" Value="1c020000" Pattern="c4 fe ff e8 8c 4e 37 00 49 8b 3e c7 04 24 01 00 00 00 be 80 07 00 00 ba 38 04 00 00 b9 01" At="0x18" />
            <Line Type="bytes" Address="0x6e7afd" Value="c0030000" Pattern="02 00 00 e8 c7 06 33 00 48 89 df be 80 07 00 00 ba 38 04 00" At="0xc" />
            <Line Type="bytes" Address="0x6e7b02" Value="1c020000" Pattern="06 33 00 48 89 df be 80 07 00 00 ba 38 04 00 00 e8 15 32 00" At="0xc" />
            <Line Type="bytes" Address="0x97fcf7" Value="c0030000" Pattern="85 c0 0f 84 b6 00 00 00 48 89 df be 80 07 00 00 ba 38 04 00" At="0xc" />
            <Line Type="bytes" Address="0x97fcfc" Value="1c020000" Pattern="00 00 00 48 89 df be 80 07 00 00 ba 38 04 00 00 e8 4b b9 fd" At="0xc" />
            <Line Type="bytes" Address="0x557ae4" Value="c0030000" Pattern="c3 41 39 df 0f 85 fe fe ff ff 48 b8 80 07 00 00 38 04 00 00" At="0xc" />
            <Line Type="bytes" Address="0x557ae8" Value="1c020000" Pattern="0f 85 fe fe ff ff 48 b8 80 07 00 00 38 04 00 00 48 89 45 b8" At="0xc" />
            <Line Type="bytes" Address="0x5593fd" Value="c0030000" Pattern="48 8d 05 08 93 f3 00 48 8b 18 48 b8 80 07 00 00 38 04 00 00" At="0xc" />
            <Line Type="bytes" Address="0x559401" Value="1c020000" Pattern="93 f3 00 48 8b 18 48 b8 80 07 00 00 38 04 00 00 48 89 45 c8" At="0xc" />
            <Line Type="bytes" Address="0xdeedf8" Value="c0030000" Pattern="00 00 00 00 00 00 00 00 00 00 00 00 80 07 00 00 38 04 00 00" At="0xc" />
            <Line Type="bytes" Address="0xdeedfc" Value="1c020000" Pattern="00 00 00 00 40 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 80 07 00 00 38 04 00 00 00 00" At="0x18" />
            <Line Type="bytes" Address="0xdeee18" Value="c0030000" Pattern="00 00 80 3f 00 00 00 00 00 00 00 00 80 07 00 00 38 04 00 00" At="0xc" />
            <Line Type="bytes" Address="0xdeee1c" Value="1c020000" Pattern="00 00 00 00 00 00 80 3f 00 00 80 3f 00 00 00 00 00 00 00 00 80 07 00 00 38 04 00 00 00 00" At="0x18" />
            <Line Type="bytes" Address="0x4175b5" Value="00007044" Pattern="00 00 00 48 01 c6 c7 85 48 af ff ff 00 00 f0 44 c7 85 4c af ff ff 00 00 87 44 49 8b 94 24" At="0xc" />
            <Line Type="bytes" Address="0x4175bf" Value="00000744" Pattern="ff ff 00 00 f0 44 c7 85 4c af ff ff 00 00 87 44 49 8b 94 24" At="0xc" />
            <Line Type="bytes" Address="0x4188e0" Value="00007044" Pattern="80 49 8d b4 84 a4 00 00 00 c7 45 c8 00 00 f0 44 c7 45 cc 00 00 87 44 49 8b 96" At="0xc" />
            <Line Type="bytes" Address="0x4188e7" Value="00000744" Pattern="00 00 c7 45 c8 00 00 f0 44 c7 45 cc 00 00 87 44 49 8b 96 80" At="0xc" />
            <Line Type="bytes" Address="0x422ab5" Value="00007044" Pattern="00 00 00 48 01 c6 c7 85 48 af ff ff 00 00 f0 44 c7 85 4c af ff ff 00 00 87 44 49 8b 54 24" At="0xc" />
            <Line Type="bytes" Address="0x422abf" Value="00000744" Pattern="ff ff 00 00 f0 44 c7 85 4c af ff ff 00 00 87 44 49 8b 54 24" At="0xc" />
            <Line Type="bytes" Address="0x423bd0" Value="00007044" Pattern="80 49 8d b4 84 a4 00 00 00 c7 45 c8 00 00 f0 44 c7 45 cc 00 00 87 44 49 8b 56" At="0xc" />
            <Line Type="bytes" Address="0x423bd7" Value="00000744" Pattern="00 00 c7 45 c8 00 00 f0 44 c7 45 cc 00 00 87 44 49 8b 56 08" At="0xc" />
            <Line Type="bytes" Address="0x78ddc0" Value="00007044" Pattern="00 00 c7 46 34 00 00 00 00 c7 46 38 00 00 f0 44 c7 46 3c 00" At="0xc" />
            <Line Type="bytes" Address="0x78ddc7" Value="00000744" Pattern="00 00 c7 46 38 00 00 f0 44 c7 46 3c 00 00 87 44 89 46 08 c3" At="0xc" />
            <Line Type="bytes" Address="0x852432" Value="00007044" Pattern="00 00 00 00 00 00 c7 81 d0 00 00 00 00 00 f0 44 c7 81 d4 00" At="0xc" />
            <Line Type="bytes" Address="0x85243c" Value="00000744" Pattern="00 00 00 00 f0 44 c7 81 d4 00 00 00 00 00 87 44 c6 81 c0 00" At="0xc" />
            <Line Type="bytes" Address="0x866a1a" Value="00007044" Pattern="00 00 00 00 00 00 c7 87 c8 00 00 00 00 00 f0 44 c7 87 cc 00" At="0xc" />
            <Line Type="bytes" Address="0x866a24" Value="00000744" Pattern="00 00 00 00 f0 44 c7 87 cc 00 00 00 00 00 87 44 25 ff 00 ff" At="0xc" />
            <Line Type="bytes" Address="0x918135" Value="00007044" Pattern="00 00 00 00 00 00 c7 83 30 8d 00 00 00 00 f0 44 c7 83 34 8d" At="0xc" />
            <Line Type="bytes" Address="0x91813f" Value="00000744" Pattern="00 00 00 00 f0 44 c7 83 34 8d 00 00 00 00 87 44 c6 83 01 8d" At="0xc" />
            <Line Type="bytes" Address="0x978ae2" Value="00007044" Pattern="00 00 00 00 00 00 c7 83 68 02 00 00 00 00 f0 44 c7 83 6c 02 00 00 00 00 87 44 c5 f8 29 8b" At="0xc" />
            <Line Type="bytes" Address="0x978aec" Value="00000744" Pattern="00 00 00 00 f0 44 c7 83 6c 02 00 00 00 00 87 44 c5 f8 29 8b" At="0xc" />
            <Line Type="bytes" Address="0x978ccc" Value="00007044" Pattern="00 00 00 00 00 00 c7 83 68 02 00 00 00 00 f0 44 c7 83 6c 02 00 00 00 00 87 44 c5 f8 29 83 30 02 00 00 c5 f8 29 93 40 02 00 00 c5 f8 29 8b 50 02 00 00 c7 83 70 02 00 00 00 00 00 00 c7 83 74 02 00 00 00 00 20 42 c7 83 78 02 00 00 00 00 00 00 c7 83 7c 02 00 00 00 00 00 00 66 c7 83 80 02 00 00 01 00 41" At="0xc" />
            <Line Type="bytes" Address="0x978cd6" Value="00000744" Pattern="00 00 00 00 f0 44 c7 83 6c 02 00 00 00 00 87 44 c5 f8 29 83 30 02 00 00 c5 f8 29 93 40 02 00 00 c5 f8 29 8b 50 02 00 00 c7 83 70 02 00 00 00 00 00 00 c7 83 74 02 00 00 00 00 20 42 c7 83 78 02 00 00 00 00 00 00 c7 83 7c 02 00 00 00 00 00 00 66 c7 83 80 02 00 00 01 00 41" At="0xc" />
            <Line Type="bytes" Address="0x9791f7" Value="00007044" Pattern="00 00 00 00 00 00 c7 83 68 02 00 00 00 00 f0 44 c7 83 6c 02 00 00 00 00 87 44 c5 f8 29 83 30 02 00 00 c5 f8 29 93 40 02 00 00 c5 f8 29 8b 50 02 00 00 c7 83 70 02 00 00 00 00 00 00 c7 83 74 02 00 00 00 00 20 42 c7 83 78 02 00 00 00 00 00 00 c7 83 7c 02 00 00 00 00 00 00 66 c7 83 80 02 00 00 01 00 49" At="0xc" />
            <Line Type="bytes" Address="0x979201" Value="00000744" Pattern="00 00 00 00 f0 44 c7 83 6c 02 00 00 00 00 87 44 c5 f8 29 83 30 02 00 00 c5 f8 29 93 40 02 00 00 c5 f8 29 8b 50 02 00 00 c7 83 70 02 00 00 00 00 00 00 c7 83 74 02 00 00 00 00 20 42 c7 83 78 02 00 00 00 00 00 00 c7 83 7c 02 00 00 00 00 00 00 66 c7 83 80 02 00 00 01 00 49" At="0xc" />
            <Line Type="bytes" Address="0xdf8ec4" Value="00007044" Pattern="00 40 9c 47 00 00 00 00 00 00 00 00 00 00 f0 44 00 00 07 44" At="0xc" />
            <Line Type="bytes" Address="0xdf8ec8" Value="00008743" Pattern="00 00 00 00 00 00 00 00 00 00 f0 44 00 00 07 44 00 00 20 42" At="0xc" />
            <Line Type="bytes" Address="0xdf8edc" Value="00008743" Pattern="00 00 80 42 00 40 9c 47 00 00 00 00 00 00 07 44 00 00 f0 44" At="0xc" />
            <Line Type="bytes" Address="0xdf8ee0" Value="00007044" Pattern="00 40 9c 47 00 00 00 00 00 00 07 44 00 00 f0 44 00 00 07 44" At="0xc" />
            <Line Type="bytes" Address="0xdf8ee4" Value="00008743" Pattern="00 00 00 00 00 00 07 44 00 00 f0 44 00 00 07 44 00 00 00 00" At="0xc" />
            <Line Type="bytes" Address="0xdf8f04" Value="00007044" Pattern="00 40 9c 47 00 00 00 00 00 00 00 00 00 00 f0 44 00 00 87 44 00 00 20 42" At="0xc" />
            <Line Type="bytes" Address="0xdf8f08" Value="00000744" Pattern="00 00 00 00 00 00 00 00 00 00 f0 44 00 00 87 44 00 00 20 42" At="0xc" />
            <Line Type="bytes" Address="0xdf8f20" Value="00007044" Pattern="00 40 9c 47 00 00 00 00 00 00 00 00 00 00 f0 44 00 00 87 44 00 00 00 00" At="0xc" />
            <Line Type="bytes" Address="0xdf8f24" Value="00000744" Pattern="00 00 00 00 00 00 00 00 00 00 f0 44 00 00 87 44 00 00 00 00" At="0xc" />
            <Line Type="bytes" Address="0xdf8f74" Value="00007044" Pattern="00 40 9c 47 00 00 00 00 00 00 00 00 00 00 f0 44 00 00 87 44 00 00 8c 42" At="0xc" />
            <Line Type="bytes" Address="0xdf8f78" Value="00000744" Pattern="00 00 00 00 00 00 00 00 00 00 f0 44 00 00 87 44 00 00 8c 42" At="0xc" />
        </PatchList>
    </Metadata>
    <Metadata Title="Dynasty Warriors 8: Xtreme Legends" Name="Resolution Patch - 720p" Note="Renders the game at 1280x720 (UI included) and scales it to the screen: the KTGL engine's screen size (configuration, eboot 0x921085), the display buffers, the G-buffer and three more targets (DW8XL PC Port's sites), the view setups and viewport tables, and the cameras' and passes' float screen sizes (DW8XL PC Port's ultrawide sites, here width and height). Experimental." Author="dw8-android-reso" PatchVer="1.2" AppVer="01.00" AppElf="eboot.bin" isEnabled="false">
        <PatchList>
            <Line Type="bytes" Address="0x92108b" Value="00050000" Pattern="06 00 4c 8d 75 88 c7 85 30 ff ff ff 80 07 00 00 c7 85 34 ff" At="0xc" />
            <Line Type="bytes" Address="0x921095" Value="d0020000" Pattern="ff ff 80 07 00 00 c7 85 34 ff ff ff 38 04 00 00 c7 85 38 ff" At="0xc" />
            <Line Type="bytes" Address="0x9210db" Value="00050000" Pattern="ff ff 00 00 00 00 c7 85 50 ff ff ff 80 07 00 00 c7 85 54 ff" At="0xc" />
            <Line Type="bytes" Address="0x9210e5" Value="d0020000" Pattern="ff ff 80 07 00 00 c7 85 54 ff ff ff 38 04 00 00 c7 85 58 ff" At="0xc" />
            <Line Type="bytes" Address="0x6a329a" Value="00050000" Pattern="00 49 8b 3e c7 04 24 00 00 00 00 be 80 07 00 00 ba 38 04 00" At="0xc" />
            <Line Type="bytes" Address="0x6a329f" Value="d0020000" Pattern="04 24 00 00 00 00 be 80 07 00 00 ba 38 04 00 00 b9 01 00 00" At="0xc" />
            <Line Type="bytes" Address="0x6a32dc" Value="00050000" Pattern="8d 7b 28 e8 94 c4 fe ff e8 cf 4e 37 00 49 8b 3e c7 04 24 01 00 00 00 be 80 07 00 00 ba 38" At="0x18" />
            <Line Type="bytes" Address="0x6a32e1" Value="d0020000" Pattern="c4 fe ff e8 cf 4e 37 00 49 8b 3e c7 04 24 01 00 00 00 be 80 07 00 00 ba 38 04 00 00 b9 01" At="0x18" />
            <Line Type="bytes" Address="0x6a331f" Value="00050000" Pattern="8d 7b 50 e8 51 c4 fe ff e8 8c 4e 37 00 49 8b 3e c7 04 24 01 00 00 00 be 80 07 00 00 ba 38" At="0x18" />
            <Line Type="bytes" Address="0x6a3324" Value="d0020000" Pattern="c4 fe ff e8 8c 4e 37 00 49 8b 3e c7 04 24 01 00 00 00 be 80 07 00 00 ba 38 04 00 00 b9 01" At="0x18" />
            <Line Type="bytes" Address="0x6e7afd" Value="00050000" Pattern="02 00 00 e8 c7 06 33 00 48 89 df be 80 07 00 00 ba 38 04 00" At="0xc" />
            <Line Type="bytes" Address="0x6e7b02" Value="d0020000" Pattern="06 33 00 48 89 df be 80 07 00 00 ba 38 04 00 00 e8 15 32 00" At="0xc" />
            <Line Type="bytes" Address="0x97fcf7" Value="00050000" Pattern="85 c0 0f 84 b6 00 00 00 48 89 df be 80 07 00 00 ba 38 04 00" At="0xc" />
            <Line Type="bytes" Address="0x97fcfc" Value="d0020000" Pattern="00 00 00 48 89 df be 80 07 00 00 ba 38 04 00 00 e8 4b b9 fd" At="0xc" />
            <Line Type="bytes" Address="0x557ae4" Value="00050000" Pattern="c3 41 39 df 0f 85 fe fe ff ff 48 b8 80 07 00 00 38 04 00 00" At="0xc" />
            <Line Type="bytes" Address="0x557ae8" Value="d0020000" Pattern="0f 85 fe fe ff ff 48 b8 80 07 00 00 38 04 00 00 48 89 45 b8" At="0xc" />
            <Line Type="bytes" Address="0x5593fd" Value="00050000" Pattern="48 8d 05 08 93 f3 00 48 8b 18 48 b8 80 07 00 00 38 04 00 00" At="0xc" />
            <Line Type="bytes" Address="0x559401" Value="d0020000" Pattern="93 f3 00 48 8b 18 48 b8 80 07 00 00 38 04 00 00 48 89 45 c8" At="0xc" />
            <Line Type="bytes" Address="0xdeedf8" Value="00050000" Pattern="00 00 00 00 00 00 00 00 00 00 00 00 80 07 00 00 38 04 00 00" At="0xc" />
            <Line Type="bytes" Address="0xdeedfc" Value="d0020000" Pattern="00 00 00 00 40 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 80 07 00 00 38 04 00 00 00 00" At="0x18" />
            <Line Type="bytes" Address="0xdeee18" Value="00050000" Pattern="00 00 80 3f 00 00 00 00 00 00 00 00 80 07 00 00 38 04 00 00" At="0xc" />
            <Line Type="bytes" Address="0xdeee1c" Value="d0020000" Pattern="00 00 00 00 00 00 80 3f 00 00 80 3f 00 00 00 00 00 00 00 00 80 07 00 00 38 04 00 00 00 00" At="0x18" />
            <Line Type="bytes" Address="0x4175b5" Value="0000a044" Pattern="00 00 00 48 01 c6 c7 85 48 af ff ff 00 00 f0 44 c7 85 4c af ff ff 00 00 87 44 49 8b 94 24" At="0xc" />
            <Line Type="bytes" Address="0x4175bf" Value="00003444" Pattern="ff ff 00 00 f0 44 c7 85 4c af ff ff 00 00 87 44 49 8b 94 24" At="0xc" />
            <Line Type="bytes" Address="0x4188e0" Value="0000a044" Pattern="80 49 8d b4 84 a4 00 00 00 c7 45 c8 00 00 f0 44 c7 45 cc 00 00 87 44 49 8b 96" At="0xc" />
            <Line Type="bytes" Address="0x4188e7" Value="00003444" Pattern="00 00 c7 45 c8 00 00 f0 44 c7 45 cc 00 00 87 44 49 8b 96 80" At="0xc" />
            <Line Type="bytes" Address="0x422ab5" Value="0000a044" Pattern="00 00 00 48 01 c6 c7 85 48 af ff ff 00 00 f0 44 c7 85 4c af ff ff 00 00 87 44 49 8b 54 24" At="0xc" />
            <Line Type="bytes" Address="0x422abf" Value="00003444" Pattern="ff ff 00 00 f0 44 c7 85 4c af ff ff 00 00 87 44 49 8b 54 24" At="0xc" />
            <Line Type="bytes" Address="0x423bd0" Value="0000a044" Pattern="80 49 8d b4 84 a4 00 00 00 c7 45 c8 00 00 f0 44 c7 45 cc 00 00 87 44 49 8b 56" At="0xc" />
            <Line Type="bytes" Address="0x423bd7" Value="00003444" Pattern="00 00 c7 45 c8 00 00 f0 44 c7 45 cc 00 00 87 44 49 8b 56 08" At="0xc" />
            <Line Type="bytes" Address="0x78ddc0" Value="0000a044" Pattern="00 00 c7 46 34 00 00 00 00 c7 46 38 00 00 f0 44 c7 46 3c 00" At="0xc" />
            <Line Type="bytes" Address="0x78ddc7" Value="00003444" Pattern="00 00 c7 46 38 00 00 f0 44 c7 46 3c 00 00 87 44 89 46 08 c3" At="0xc" />
            <Line Type="bytes" Address="0x852432" Value="0000a044" Pattern="00 00 00 00 00 00 c7 81 d0 00 00 00 00 00 f0 44 c7 81 d4 00" At="0xc" />
            <Line Type="bytes" Address="0x85243c" Value="00003444" Pattern="00 00 00 00 f0 44 c7 81 d4 00 00 00 00 00 87 44 c6 81 c0 00" At="0xc" />
            <Line Type="bytes" Address="0x866a1a" Value="0000a044" Pattern="00 00 00 00 00 00 c7 87 c8 00 00 00 00 00 f0 44 c7 87 cc 00" At="0xc" />
            <Line Type="bytes" Address="0x866a24" Value="00003444" Pattern="00 00 00 00 f0 44 c7 87 cc 00 00 00 00 00 87 44 25 ff 00 ff" At="0xc" />
            <Line Type="bytes" Address="0x918135" Value="0000a044" Pattern="00 00 00 00 00 00 c7 83 30 8d 00 00 00 00 f0 44 c7 83 34 8d" At="0xc" />
            <Line Type="bytes" Address="0x91813f" Value="00003444" Pattern="00 00 00 00 f0 44 c7 83 34 8d 00 00 00 00 87 44 c6 83 01 8d" At="0xc" />
            <Line Type="bytes" Address="0x978ae2" Value="0000a044" Pattern="00 00 00 00 00 00 c7 83 68 02 00 00 00 00 f0 44 c7 83 6c 02 00 00 00 00 87 44 c5 f8 29 8b" At="0xc" />
            <Line Type="bytes" Address="0x978aec" Value="00003444" Pattern="00 00 00 00 f0 44 c7 83 6c 02 00 00 00 00 87 44 c5 f8 29 8b" At="0xc" />
            <Line Type="bytes" Address="0x978ccc" Value="0000a044" Pattern="00 00 00 00 00 00 c7 83 68 02 00 00 00 00 f0 44 c7 83 6c 02 00 00 00 00 87 44 c5 f8 29 83 30 02 00 00 c5 f8 29 93 40 02 00 00 c5 f8 29 8b 50 02 00 00 c7 83 70 02 00 00 00 00 00 00 c7 83 74 02 00 00 00 00 20 42 c7 83 78 02 00 00 00 00 00 00 c7 83 7c 02 00 00 00 00 00 00 66 c7 83 80 02 00 00 01 00 41" At="0xc" />
            <Line Type="bytes" Address="0x978cd6" Value="00003444" Pattern="00 00 00 00 f0 44 c7 83 6c 02 00 00 00 00 87 44 c5 f8 29 83 30 02 00 00 c5 f8 29 93 40 02 00 00 c5 f8 29 8b 50 02 00 00 c7 83 70 02 00 00 00 00 00 00 c7 83 74 02 00 00 00 00 20 42 c7 83 78 02 00 00 00 00 00 00 c7 83 7c 02 00 00 00 00 00 00 66 c7 83 80 02 00 00 01 00 41" At="0xc" />
            <Line Type="bytes" Address="0x9791f7" Value="0000a044" Pattern="00 00 00 00 00 00 c7 83 68 02 00 00 00 00 f0 44 c7 83 6c 02 00 00 00 00 87 44 c5 f8 29 83 30 02 00 00 c5 f8 29 93 40 02 00 00 c5 f8 29 8b 50 02 00 00 c7 83 70 02 00 00 00 00 00 00 c7 83 74 02 00 00 00 00 20 42 c7 83 78 02 00 00 00 00 00 00 c7 83 7c 02 00 00 00 00 00 00 66 c7 83 80 02 00 00 01 00 49" At="0xc" />
            <Line Type="bytes" Address="0x979201" Value="00003444" Pattern="00 00 00 00 f0 44 c7 83 6c 02 00 00 00 00 87 44 c5 f8 29 83 30 02 00 00 c5 f8 29 93 40 02 00 00 c5 f8 29 8b 50 02 00 00 c7 83 70 02 00 00 00 00 00 00 c7 83 74 02 00 00 00 00 20 42 c7 83 78 02 00 00 00 00 00 00 c7 83 7c 02 00 00 00 00 00 00 66 c7 83 80 02 00 00 01 00 49" At="0xc" />
            <Line Type="bytes" Address="0xdf8ec4" Value="0000a044" Pattern="00 40 9c 47 00 00 00 00 00 00 00 00 00 00 f0 44 00 00 07 44" At="0xc" />
            <Line Type="bytes" Address="0xdf8ec8" Value="0000b443" Pattern="00 00 00 00 00 00 00 00 00 00 f0 44 00 00 07 44 00 00 20 42" At="0xc" />
            <Line Type="bytes" Address="0xdf8edc" Value="0000b443" Pattern="00 00 80 42 00 40 9c 47 00 00 00 00 00 00 07 44 00 00 f0 44" At="0xc" />
            <Line Type="bytes" Address="0xdf8ee0" Value="0000a044" Pattern="00 40 9c 47 00 00 00 00 00 00 07 44 00 00 f0 44 00 00 07 44" At="0xc" />
            <Line Type="bytes" Address="0xdf8ee4" Value="0000b443" Pattern="00 00 00 00 00 00 07 44 00 00 f0 44 00 00 07 44 00 00 00 00" At="0xc" />
            <Line Type="bytes" Address="0xdf8f04" Value="0000a044" Pattern="00 40 9c 47 00 00 00 00 00 00 00 00 00 00 f0 44 00 00 87 44 00 00 20 42" At="0xc" />
            <Line Type="bytes" Address="0xdf8f08" Value="00003444" Pattern="00 00 00 00 00 00 00 00 00 00 f0 44 00 00 87 44 00 00 20 42" At="0xc" />
            <Line Type="bytes" Address="0xdf8f20" Value="0000a044" Pattern="00 40 9c 47 00 00 00 00 00 00 00 00 00 00 f0 44 00 00 87 44 00 00 00 00" At="0xc" />
            <Line Type="bytes" Address="0xdf8f24" Value="00003444" Pattern="00 00 00 00 00 00 00 00 00 00 f0 44 00 00 87 44 00 00 00 00" At="0xc" />
            <Line Type="bytes" Address="0xdf8f74" Value="0000a044" Pattern="00 40 9c 47 00 00 00 00 00 00 00 00 00 00 f0 44 00 00 87 44 00 00 8c 42" At="0xc" />
            <Line Type="bytes" Address="0xdf8f78" Value="00003444" Pattern="00 00 00 00 00 00 00 00 00 00 f0 44 00 00 87 44 00 00 8c 42" At="0xc" />
        </PatchList>
    </Metadata>
</Patch>
'''
# dw8-android-reso: off for now. The game draws its 2D and post-process in a fixed 1920x1080 canvas (shaders
# included: DW8XL PC Port's docs/RESOLUTION.md), so smaller game-side sizes show the top-left part only.
# DW8_RESO_EXPERIMENT=1 still builds them (PATCH_XML_RESO); the way forward is the runtime's scene proxies.
PATCH_XML_EMPTY = f'''<?xml version='1.0' encoding='utf-8'?>
<Patch>
    <TitleID>
        <ID>{SERIAL}</ID>
    </TitleID>
</Patch>
'''
# dw8-android-reso4 (2026-12-16): the 360p..720p patches are back, with the runtime's fit (run-bionic, dw8_android_patch.py
# dw8-android-reso4): the 720p test of 2026-12-11 had neither DMC4_FIT_SIZE nor GOW3_RENDER_RES unset, as Basara and RE
# Origins have. DW8_RESO_EXPERIMENT=0 leaves them out again.
PATCH_XML = PATCH_XML_EMPTY if os.environ.get('DW8_RESO_EXPERIMENT') == '0' else PATCH_XML_RESO


# dw8-android-proxy (2026-12-16): 360p-720p as the DW8XL PC port does it: the runtime draws the scene into smaller
# proxies (dw8_android_patch.py dw8-android-proxy, run-bionic GOW3_SCENE_RES) and the game keeps its 1920x1080
# frame, so nothing is cut or zoomed and the recompiled module runs whole (the eboot patches moved 17 functions out
# of it). The "Resolution Patch - <size>" entries stay as the launcher's resolution choices but write nothing: one
# line that writes the bytes already there (1920 at 0x92108b). DW8_RESO_EBOOT=1 builds the eboot patches instead.
_DW8_NOOP_LINE = ('            <Line Type="bytes" Address="0x92108b" Value="80070000" '
                  'Pattern="06 00 4c 8d 75 88 c7 85 30 ff ff ff 80 07 00 00 c7 85 34 ff" At="0xc" />')


def _dw8_proxy_xml(xml):
    xml = re.sub(r'<PatchList>.*?</PatchList>', lambda m: '<PatchList>\n' + _DW8_NOOP_LINE + '\n        </PatchList>',
                 xml, flags=re.S)
    xml = re.sub(r'Note="Renders the game at (\d+x\d+)[^"]*"',
                 r'Note="Draws the 3D scene at \1 (scene proxies in the runtime, as DW8XL PC Port) and scales it to the '
                 r'screen; the game keeps its 1920x1080 frame. This entry changes nothing in the game."', xml)
    return xml.replace('PatchVer="1.2"', 'PatchVer="2.0"')


if os.environ.get('DW8_RESO_EXPERIMENT') != '0' and os.environ.get('DW8_RESO_EBOOT') != '1':
    PATCH_XML = _dw8_proxy_xml(PATCH_XML_RESO)


# dw8-android-shadows3 (2026-12-17): the shadow quality on the patch page, as the resolution: "Shadows - Off / Low /
# Medium" write nothing (the no-op line) and only name the choice; run-bionic.sh reads it from gow3.ini's patch
# selection (dw8_android_patch.py dw8-android-shadows3). None of them on = High (the game's shadows).
# Off: no sun shadows, no torch shadows. Low: the sun's (soldiers, officers, scenery). Medium: the sun's and one torch.
_DW8_SHADOW_CHOICES = (
    ('Off', 'No shadows at all: the sun shadow map and the torches\' cube maps are not drawn. The fastest.'),
    ('Low', 'The sun\'s shadows only (soldiers, officers, scenery); torches cast none.'),
    ('Medium', 'The sun\'s shadows and those of one torch a frame.'),
)


def _dw8_shadow_xml(xml, noop=None):
    blocks = ''.join(
        f'    <Metadata Title="{APP_NAME}" Name="Shadows - {name}" '
        f'Note="{note} Pick one; none of them = High (the game\'s shadows). This entry changes nothing in the game." '
        f'Author="dw8-android-shadows" PatchVer="1.0" AppVer="{SHADOW_APPVER}" AppElf="eboot.bin" isEnabled="false">\n'
        f'        <PatchList>\n{noop or _DW8_NOOP_LINE}\n        </PatchList>\n    </Metadata>\n'
        for name, note in _DW8_SHADOW_CHOICES)
    return xml.replace('</Patch>\n', blocks + '</Patch>\n', 1)


# dw8-android-shadows5 (2026-12-17): the choice is on the Patch tab again (Home has VSync instead); DW8_SHADOW_PATCHES=0
# leaves the entries out. SHADOW_NOOP: the line that writes nothing, per game (wo3u_launcher.py gives WO3U's).
SHADOW_NOOP = _DW8_NOOP_LINE
SHADOW_APPVER = '01.00'  # the game version the Patch tab shows the entries for
# dw8-android-shadows6: the Patch tab shows them as one row (OFF LOW MED HIGH, dw8_patch_shadow_row), not as patches;
# DW8_SHADOW_PATCHES=1 still lists the old entries.
if os.environ.get('DW8_SHADOW_PATCHES') == '1':
    PATCH_XML = _dw8_shadow_xml(PATCH_XML, SHADOW_NOOP)
ADAPTIVE = '''<?xml version="1.0" encoding="utf-8"?>
<!-- dw8-android-violet: original icon (dw8_assets_violet) -->
<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">
    <background android:drawable="@drawable/ic_dw8_background" />
    <foreground android:drawable="@drawable/ic_dw8_foreground" />
</adaptive-icon>
'''
AVATAR_OLD = re.compile(r'            Text\("[A-Z]", color = LauncherColors\.textPrimary, fontSize = 16\.sp, fontWeight = FontWeight\.Bold\)\n')
# gow3_android's own files (git HEAD) for the launcher layout and settings the DmC patch changed.
RESTORE = ['feature/home/HomeScreen.kt', 'ui/LauncherScreen.kt', 'ui/components/LauncherComponents.kt',
           'feature/firstrun/FirstRunScreen.kt', 'data/model/LaunchParams.kt', 'game/TouchControllerOverlay.java']
# GoW3's gold and parchment -> the DmC launcher's red and black (same map as dmc_android_patch.py).
THEME_HEX = {'c6ad76': 'e0463c', 'b8172b': 'a8141a', '8c0d1a': '7a0c10', 'e8dfc9': 'f1eeea', '8e9097': '8f8d96',
             '29120f': '1c0a0b', '0d0a07': '09080a', '12100d': '121116', '171411': '17161b'}
# dw8-android-theme: Basara's violet over the whole launcher (after the red map above); every
# colour literal (0xAARRGGBB, #RRGGBB, #AARRGGBB) in the copied launcher's code and resources.
VERGIL_HEX = {'e0463c': 'c4a1ff', 'c6ad76': 'c4a1ff', 'e8b34c': 'c4a1ff', 'a8141a': '8b3dff', '6e0e1a': '3a1f7a', '7a0c10': '5b2bb5', 'e38288': 'c9b4ff', 'f1eeea': 'f3effb', '8f8d96': '9d93b5', '8e9097': '9d93b5', 'bdb2a8': 'c8bfdc', '8a8078': '857b9e', '1c0a0b': '140b26', '29120f': '140b26', '14100e': '0e0820', '09080a': '08050f', '0d0a07': '08050f', '121116': '1a1033', '12100d': '1a1033', '17161b': '221545', '171411': '221545'}  # dw8-android-violet: the Basara violet
VERGIL_RE = re.compile(r'(0x[0-9A-Fa-f]{2}|#[0-9A-Fa-f]{2}(?=[0-9A-Fa-f]{6}\b)|#)([0-9A-Fa-f]{6})\b')


def vergil(text):
    def sub(m):
        new = VERGIL_HEX.get(m.group(2).lower())
        if not new:
            return m.group(0)
        return m.group(1) + (new.upper() if m.group(2).isupper() else new)
    return VERGIL_RE.sub(sub, text)


AVATAR_NEW = ('            Image( // dw8-android: the launcher emblem\n'
              '                painter = painterResource(R.drawable.ic_profile_dw8),\n'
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
    """Every visible DmC / God of War name -> Dynasty Warriors 8: Xtreme Legends. The code keeps
    CUSA01022 (DmC-only behaviour is keyed on it); texts name CUSA00365 as the example folder."""
    for old in ('DmC Devil May Cry: Definitive Edition', 'DmC Definitive Edition', 'God of War III Remastered',
                'God of War III', '战神 III'):
        text = text.replace(old, APP_NAME if 'Definitive' in old or 'Remastered' in old else SHORT)
    text = text.replace('"DmC-', f'"{FILE_TAG}-')   # file and thread names: no spaces
    text = text.replace('DmC', SHORT)
    return text.replace('CUSA01022', SERIAL) if serial else text.replace('e.g. CUSA01022', f'e.g. {SERIAL}')


def strings(zh):
    def fn(text):
        text, n = re.subn(r'<string name="app_name">[^<]*</string>(<!--[^>]*-->)?',
                          f'<string name="app_name">{APP_NAME}</string><!-- dw8-android -->', text)
        if n != 1:
            sys.exit('STOP: app_name not found once in strings.xml')
        text = re.sub(r'<string name="title_god_of_war_iii">[^<]*</string>',
                      '<string name="title_god_of_war_iii">DYNASTY WARRIORS 8</string>', text)
        text = re.sub(r'<string name="title_remastered">[^<]*</string>',
                      '<string name="title_remastered">' + ('猛将传 完全版' if zh else 'XTREME LEGENDS') + '</string>', text)
        text = re.sub(r'<string name="param_option_native">[^<]*</string>',  # the game's own size
                      '<string name="param_option_native">1080p</string>', text)
        text = re.sub(r'<string name="user_zone_default_name">[^<]*</string>',
                      '<string name="user_zone_default_name">Zhao Yun</string>', text)
        # dw8-android-layout: Basara's Home (resolution row, Edit layout).
        text = re.sub(r'<string name="mobile_preset_title">[^<]*</string>',
                      '<string name="mobile_preset_title">' + ('分辨率' if zh else 'RESOLUTION') + '</string>', text)
        if 'name="param_option_360p"' not in text:
            text = text.replace('</resources>', '    <string name="param_option_360p">640×360</string><!-- dw8-android-layout -->\n</resources>', 1)
        return rename(text, serial=True)
    return fn




def dw8_mods(t):
    """dw8-android-port: the Patch page without the resolution group (no resolution patches for DW8 yet)."""
    if 'bsr-android-ui3' in t:
        return t
    return once(t, '                for (group in PatchGroup.entries) {\n',
                '                // bsr-android-ui3: resolution is chosen on Home.\n'
                '                for (group in PatchGroup.entries.filter { it != PatchGroup.RESOLUTION }) {\n',
                'Patches groups')


DW8_GAME = {
    'tag': 'Dynasty Warriors 8 XL launcher',
    'name': 'Dynasty Warriors 8: Xtreme Legends Complete Edition',
    'region': 'PS4',
    'title_id': SERIAL,
    'app_ver': '01.00',
    'update_required': False,
    'small': ['eboot.bin', 'sce_module', 'sce_sys'],  # read by path: copied out of the .pkg
    'dlc': False,          # the Complete Edition has its DLC inside
    'widescreen': False,
    'profile': 'ic_profile_dw8',
    'mods': dw8_mods,
    'credits': [
        'gow3_android by zFitness, the base of this launcher and runtime (GPL-2.0-or-later): https://github.com/zFitness/gow3_android',
        'DW8XL PC Port by worrycloud23 (GPL-2.0): NGS2, ATRAC9, ulthreads, AvPlayer and GPU fixes for this game',
        'SanctuaryPort by Cadu Gimenes and AnyPS5\'s libSceNgs2 (GPL-2.0-or-later)',
        'B4S-Android by PotatoRecomp / DeZer04 (GPL-2.0-or-later): the .pkg reader and the recompiler bridge',
        'shadPS4 (GPL-2.0-or-later), FEX-Emu (MIT), LibAtrac9 (MIT), Mesa Turnip and PanVK (MIT)',
        'Bebas Neue font by Dharma Type (SIL Open Font License)',
    ],
}


def drawer_center(t):
    """bsr-android-drawercenter (as Sengoku Basara): the in-game menu as a centred box, fading in and out."""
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
                '        if (!(lp instanceof android.widget.FrameLayout.LayoutParams)) return;\n'
                '        android.util.DisplayMetrics m = ctx.getResources().getDisplayMetrics();\n'
                '        android.widget.FrameLayout.LayoutParams f = (android.widget.FrameLayout.LayoutParams) lp;\n'
                '        f.gravity = android.view.Gravity.CENTER;\n'
                '        f.width = Math.min(dp(560), Math.round(m.widthPixels * 0.92f));\n'
                '        f.height = Math.min(dp(440), Math.round(m.heightPixels * 0.8f)); // a box, not the full height\n'
                '        f.leftMargin = 0; f.topMargin = 0; f.rightMargin = 0; f.bottomMargin = 0;\n'
                '        drawer.setLayoutParams(f);\n'
                '        if (drawer.getBackground() instanceof android.graphics.drawable.GradientDrawable)\n'
                '            ((android.graphics.drawable.GradientDrawable) drawer.getBackground().mutate()).setCornerRadius(dp(18));\n'
                '        drawer.setClipToOutline(true);\n'
                '    }\n\n'
                '    private int dp(float n) {', 'GameDrawer centerPanel')

# dw8-android-shadows4 (2026-12-17): SHADOWS on Home, a one-tap row under RESOLUTION (OFF, LOW, MED, HIGH), kept in
# gow3.ini as dw8_shadows (run-bionic.sh: dw8-android-shadows2). Unset = HIGH, the game's shadows.
SHADOW_ROW_FN = """/** dw8-android-shadows4: SHADOWS, one tap per level (gow3.ini dw8_shadows; run-bionic.sh reads it). */
@Composable
private fun ShadowSegmented(ini: Map<String, String>, apply: (String) -> Unit) {
    val levels = listOf("off" to "OFF", "low" to "LOW", "medium" to "MED", "high" to "HIGH")
    val selected = ini["dw8_shadows"]?.takeIf { value -> levels.any { it.first == value } } ?: "high"
    Column(modifier = Modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        SectionLabel("SHADOWS")
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .clip(RoundedCornerShape(12.dp))
                .background(LauncherColors.navSurface)
                .border(BorderStroke(1.dp, LauncherColors.gold.copy(alpha = 0.3f)), RoundedCornerShape(12.dp))
                .padding(4.dp),
            horizontalArrangement = Arrangement.spacedBy(4.dp),
        ) {
            levels.forEach { (value, label) ->
                val active = value == selected
                Text(
                    label,
                    color = if (active) LauncherColors.textPrimary else LauncherColors.textMuted,
                    fontFamily = Bebas, fontSize = 19.sp, letterSpacing = 1.sp,
                    textAlign = TextAlign.Center,
                    modifier = Modifier
                        .weight(1f)
                        .clip(RoundedCornerShape(9.dp))
                        .then(if (active) Modifier.background(BsrPick) else Modifier)
                        .clickable { apply(value) }
                        .padding(vertical = 9.dp),
                )
            }
        }
    }
}

"""


VSYNC_BOX_FN = """/** dw8-android-vsynchome: VSync on/off on Home (gow3.ini vsync, run-bionic.sh reads it; unset = on). */
@Composable
private fun VsyncBox(on: Boolean, onChange: (Boolean) -> Unit) {
    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
        SectionLabel("VSYNC")
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .clip(RoundedCornerShape(8.dp))
                .background(LauncherColors.navSurface)
                .border(BorderStroke(1.dp, LauncherColors.gold.copy(alpha = 0.35f)), RoundedCornerShape(8.dp))
                .clickable { onChange(!on) }
                .padding(start = 12.dp, end = 6.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Text(
                if (on) "On" else "Off",
                modifier = Modifier.weight(1f),
                color = LauncherColors.textPrimary, fontSize = 13.sp, fontWeight = FontWeight.SemiBold,
            )
            Switch(
                checked = on,
                onCheckedChange = onChange,
                colors = SwitchDefaults.colors(checkedTrackColor = LauncherColors.crimson, checkedThumbColor = LauncherColors.textPrimary),
            )
        }
    }
}

"""


def dw8_home_rows(t):
    """dw8-android-vsynchome (2026-12-17): Home: VSync beside the FPS limit; shadows went to the Patch tab."""
    if 'dw8-android-vsynchome' in t:
        return t
    row = re.compile(r'^( +)FpsLimitRow\(iniValues\) \{ saveUpdates\(mapOf\("fps_limit" to it\)\) \}\n( +)\}\n', re.M)
    if len(row.findall(t)) != 2:
        sys.exit('STOP: HomeScreen.kt: FpsLimitRow box not found twice (dw8-android-vsynchome)')
    t = row.sub(lambda m: m.group(0) + m.group(2) + 'Box(Modifier.weight(1f)) { // dw8-android-vsynchome\n'
                + m.group(1) + 'VsyncBox(iniValues["vsync"] != "0") { on -> saveUpdates(mapOf("vsync" to if (on) "1" else "0")) }\n'
                + m.group(2) + '}\n', t)
    anchor = '/** bsr-android-ui3: Widescreen on/off'
    if t.count(anchor) != 1:
        sys.exit('STOP: HomeScreen.kt: Widescreen box not found once (dw8-android-vsynchome)')
    return t.replace(anchor, VSYNC_BOX_FN + anchor)


def dw8_settings_tabs(t):
    """dw8-android-noperf (2026-12-17): no PERFORMANCE tab in Settings (FPS limit and VSync are on Home; engine FPS
    and frames queued keep their defaults)."""
    if 'dw8-android-noperf' in t:
        return t
    t = once(t, '.filter { it != LaunchCategory.AUDIO && it != LaunchCategory.GRAPHICS }.forEach',
             '.filter { it != LaunchCategory.AUDIO && it != LaunchCategory.GRAPHICS && it != LaunchCategory.PERFORMANCE /* dw8-android-noperf */ }.forEach',
             'Settings tabs (noperf)')
    return once(t, 'val shownCategory = if (selected == LaunchCategory.AUDIO || selected == LaunchCategory.GRAPHICS) LaunchCategory.GENERAL else selected',
                'val shownCategory = if (selected == LaunchCategory.AUDIO || selected == LaunchCategory.GRAPHICS || selected == LaunchCategory.PERFORMANCE) LaunchCategory.GENERAL else selected',
                'Settings shown category (noperf)')


# dw8-android-glow (2026-12-17): the launcher's buttons as glowing gradient pills (Quina's reference: magenta, violet and
# blue in one sweep, a coloured glow under the button, a glassy light on top, fully rounded ends): LAUNCH, every
# primary button (ActionButton), the RESOLUTION / FPS picks, the donate chips; the other buttons and boxes on Home get
# the rounded ends too.
GLOW_FN = """

/** dw8-android-glow: fully rounded ends for the launcher's buttons and rows; big cards round with a large radius. */
internal val GlowPill = RoundedCornerShape(percent = 50)
internal val GlowCard = RoundedCornerShape(32.dp)
/** dw8-android-glow2: violet only (Quina's reference): lighter violet at the left, deep violet at the right. */
internal val GlowViolet = listOf(Color(0xFF8B5CF6), Color(0xFF7C3AED), Color(0xFF6D28D9))
internal val GlowLaunch = listOf(Color(0xFF9D6BFF), Color(0xFF7C3AED), Color(0xFF5B21B6))
internal val GlowDonate = GlowViolet
private val GlowShine = Color(0xFFC4B5FD)

/** dw8-android-glow: a violet pill with a violet glow under it, a soft light on top and a bright spot of light at the
 * middle of its lower edge (the reference's "magic button"). */
internal fun Modifier.glowPill(colors: List<Color> = GlowViolet, glow: Dp = 14.dp): Modifier = this
    .shadow(glow, GlowPill, clip = false, ambientColor = Color(0xFF7C3AED), spotColor = Color(0xFF8B5CF6))
    .clip(GlowPill)
    .background(Brush.horizontalGradient(colors))
    .background(Brush.verticalGradient(listOf(Color.White.copy(alpha = 0.18f), Color.Transparent, Color(0x332E1065))))
    .drawBehind {
        val spot = Offset(size.width / 2f, size.height)
        val r = size.height * 0.9f
        drawCircle(Brush.radialGradient(listOf(GlowShine.copy(alpha = 0.75f), Color.Transparent), center = spot, radius = r),
                   radius = r, center = spot)
    }
    .border(BorderStroke(1.dp, GlowShine.copy(alpha = 0.45f)), GlowPill)
"""
GLOW_IMPORTS = ['import androidx.compose.ui.draw.shadow', 'import androidx.compose.ui.graphics.Brush',
                'import androidx.compose.ui.unit.Dp', 'import androidx.compose.ui.draw.drawBehind',
                'import androidx.compose.ui.geometry.Offset']


def dw8_glow_components(t):
    if 'dw8-android-glow' in t:
        return t
    t = once(t, '            .clip(RoundedCornerShape(8.dp))\n'
                '            .background(if (primary) androidx.compose.ui.graphics.Brush.linearGradient(listOf(Color(0xFF9B4DFF), Color(0xFF5B21B6)))\n'
                '                else androidx.compose.ui.graphics.SolidColor(LauncherColors.navSurface))\n'
                '            .border(BorderStroke(1.dp, LauncherColors.gold.copy(alpha = 0.45f)), RoundedCornerShape(8.dp))\n',
             '            .then(if (primary) Modifier.glowPill(GlowViolet, 10.dp) // dw8-android-glow\n'
             '                else Modifier.clip(GlowPill).background(LauncherColors.navSurface)\n'
             '                    .border(BorderStroke(1.dp, LauncherColors.gold.copy(alpha = 0.45f)), GlowPill))\n',
             'ActionButton (glow)')
    first = t.index('\nimport ') + 1
    t = t[:first] + ''.join(i + '\n' for i in GLOW_IMPORTS if i + '\n' not in t) + t[first:]
    return t.rstrip('\n') + '\n' + GLOW_FN


def dw8_glow_home(t):
    if 'dw8-android-glow' in t:
        return t
    t = once(t, '            .clip(RoundedCornerShape(12.dp))\n'
                '            .background(Brush.linearGradient(listOf(Color(0xFFA35BFF), Color(0xFF6D28D9), Color(0xFF3B0F7A))))\n'
                '            .border(BorderStroke(1.dp, LauncherColors.gold), RoundedCornerShape(12.dp))\n',
             '            .glowPill(GlowLaunch, 18.dp) // dw8-android-glow\n', 'LaunchButton (glow)')
    t = once(t, 'private val BsrPick = Brush.linearGradient(listOf(Color(0xFF9B4DFF), Color(0xFF5B21B6)))',
             'private val BsrPick = Brush.horizontalGradient(GlowViolet) // dw8-android-glow', 'BsrPick (glow)')
    t = once(t, '            .clip(RoundedCornerShape(10.dp))\n'
                '            .background(LauncherColors.navSurface)\n'
                '            .border(BorderStroke(1.dp, LauncherColors.gold.copy(alpha = 0.5f)), RoundedCornerShape(10.dp))\n',
             '            .glowPill(GlowDonate, 8.dp) // dw8-android-glow\n', 'donate chips (glow)')
    imports = ['import com.gow3.android.ui.components.' + n for n in ('GlowViolet', 'GlowLaunch', 'GlowDonate', 'glowPill')]
    first = t.index('\nimport ') + 1
    return t[:first] + ''.join(i + ' // dw8-android-glow\n' for i in imports) + t[first:]


PILL_RE = re.compile(r'(?<![\w.])(?:androidx\.compose\.foundation\.shape\.)?RoundedCornerShape\((\d+)\.dp\)')  # also fully qualified ones


def dw8_pill_all(t, in_components=False):
    """dw8-android-pill (2026-12-17): every button, row and box as a pill (radius up to 12 dp -> fully rounded), cards
    (14-24 dp) with a 32 dp radius; Home, Settings, Patch, About, first run and the shared components."""
    if 'dw8-android-pill' in t:
        return t
    used = set()
    def sub(m):
        n = int(m.group(1))
        if n <= 12:
            used.add('GlowPill'); return 'GlowPill'
        if n <= 24:
            used.add('GlowCard'); return 'GlowCard'
        return m.group(0)
    head, sep, body = t.partition('internal val GlowPill') if in_components else (t, '', '')
    head = PILL_RE.sub(sub, head)
    t = head + sep + body
    if used and not in_components and '\nimport ' in t:
        first = t.index('\nimport ') + 1
        t = t[:first] + ''.join(f'import com.gow3.android.ui.components.{n} // dw8-android-pill\n'
                                for n in sorted(used) if f'import com.gow3.android.ui.components.{n}\n' not in t) + t[first:]
    return t + ('\n// dw8-android-pill\n' if used else '')




def dw8_needs_update(t):
    """wo3u-android-needs102 (2026-12-19): run-bionic.sh exits 43 when the game is not the version the port needs
    (Warriors Orochi 3 Ultimate: 1.02); the launcher says so instead of "Game stopped (43)"."""
    if 'wo3u-android-needs102' in t:
        return t
    return once(t, '                        if (code==4) error(',
                '                        if (code==43) error("This game needs its 1.02 update. Load the update .pkg (or a 1.02 dump) '
                'in the launcher, then start again."); // wo3u-android-needs102\n'
                '                        else if (code==4) error(', 'GameActivity needs-update message')

def dw8_controller_toggle(t):
    """dw8-android-ctrltoggle (2026-12-17): the in-game menu's Controller switch shows or hides the on-screen controls at
    once; it only saved the choice, so they appeared after a restart. Edit layout shows them too."""
    if 'dw8-android-ctrltoggle' in t:
        return t
    t = once(t, '        prefs.setControllerOverlayEnabled(enabled);\n        controllerOverlay.release();\n',
             '        prefs.setControllerOverlayEnabled(enabled);\n        controllerOverlay.release();\n'
             '        controllerOverlay.setVisibility(enabled ? View.VISIBLE : View.GONE); // dw8-android-ctrltoggle\n',
             'GameActivity controller toggle')
    return once(t, '        prefs.setControllerOverlayEnabled(true);\n        closeDrawer();\n',
                '        prefs.setControllerOverlayEnabled(true);\n'
                '        controllerOverlay.setVisibility(View.VISIBLE); // dw8-android-ctrltoggle\n        closeDrawer();\n',
                'GameActivity edit layout')


PATCH_SHADOW_FN = """

/** dw8-android-shadows6: SHADOWS on the Patch tab as one row, one tap per level, like RESOLUTION on Home
 *  (gow3.ini dw8_shadows; run-bionic.sh reads it). Unset = HIGH, the game's shadows. */
@Composable
private fun PatchShadowRow(ini: Map<String, String>, enabled: Boolean, apply: (String) -> Unit) {
    val levels = listOf("off" to "OFF", "low" to "LOW", "medium" to "MED", "high" to "HIGH")
    val selected = ini["dw8_shadows"]?.takeIf { value -> levels.any { it.first == value } } ?: "high"
    val bebas = androidx.compose.ui.text.font.FontFamily(androidx.compose.ui.text.font.Font(R.font.bebas_neue))
    Column(modifier = Modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Text("SHADOWS", color = LauncherColors.gold, fontFamily = bebas, fontSize = 18.sp, letterSpacing = 1.sp)
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .clip(GlowPill)
                .background(LauncherColors.navSurface)
                .border(BorderStroke(1.dp, LauncherColors.gold.copy(alpha = 0.3f)), GlowPill)
                .padding(4.dp),
            horizontalArrangement = Arrangement.spacedBy(4.dp),
        ) {
            levels.forEach { (value, label) ->
                val active = value == selected
                Text(
                    label,
                    color = if (active) LauncherColors.textPrimary else LauncherColors.textMuted,
                    fontFamily = bebas, fontSize = 19.sp, letterSpacing = 1.sp,
                    textAlign = TextAlign.Center,
                    modifier = Modifier
                        .weight(1f)
                        .clip(GlowPill)
                        .then(if (active) Modifier.background(Brush.horizontalGradient(GlowViolet)) else Modifier)
                        .clickable(enabled = enabled) { apply(value) }
                        .padding(vertical = 9.dp),
                )
            }
        }
    }
}
"""
PATCH_SHADOW_IMPORTS = [
    'import androidx.compose.foundation.background', 'import androidx.compose.foundation.border',
    'import androidx.compose.foundation.clickable', 'import androidx.compose.ui.draw.clip',
    'import androidx.compose.ui.text.style.TextAlign', 'import androidx.compose.ui.graphics.Brush',
    'import androidx.compose.foundation.layout.Row', 'import androidx.compose.foundation.layout.Column',
    'import androidx.compose.foundation.layout.Arrangement', 'import androidx.compose.foundation.layout.fillMaxWidth',
    'import androidx.compose.foundation.layout.padding', 'import androidx.compose.foundation.BorderStroke',
    'import androidx.compose.ui.Modifier', 'import androidx.compose.ui.unit.dp', 'import androidx.compose.ui.unit.sp',
    'import androidx.compose.material3.Text', 'import androidx.compose.runtime.Composable', 'import com.gow3.android.R',
    'import com.gow3.android.ui.components.LauncherColors', 'import com.gow3.android.ui.components.GlowPill',
    'import com.gow3.android.ui.components.GlowViolet']


def dw8_patch_shadow_row(t):
    """dw8-android-shadows6 (2026-12-17): the shadow choice on the Patch tab as a row like Home's RESOLUTION."""
    if 'dw8-android-shadows6' in t:
        return t
    t = once(t, '                // bsr-android-ui3: resolution is chosen on Home.\n',
             '                PatchShadowRow(ini, !saving) { level -> // dw8-android-shadows6\n'
             '                    scope.launch {\n'
             '                        val file = Gow3Data.config(context)\n'
             '                        val values = withContext(Dispatchers.IO) {\n'
             '                            if (Gow3Settings.update(file, mapOf("dw8_shadows" to level))) Gow3Settings.read(file) else null\n'
             '                        }\n'
             '                        if (values != null) { ini = values; notice = R.string.mods_saved } else notice = R.string.settings_save_failed\n'
             '                    }\n'
             '                }\n'
             '                // bsr-android-ui3: resolution is chosen on Home.\n', 'ModsScreen shadow row')
    first = t.index('\nimport ') + 1
    t = t[:first] + ''.join(i + '\n' for i in PATCH_SHADOW_IMPORTS if i + '\n' not in t) + t[first:]
    return t.rstrip('\n') + '\n' + PATCH_SHADOW_FN

def dw8_shadow_row(t):
    if 'dw8-android-shadows4' in t:
        return t
    call = re.compile(r'^( +)ResolutionSegmented\(identity, iniValues, ::applyPreset\)\n', re.M)
    if len(call.findall(t)) != 2:
        sys.exit('STOP: HomeScreen.kt: ResolutionSegmented call not found twice (dw8-android-shadows4)')
    t = call.sub(lambda m: m.group(0) + m.group(1) +
                 'ShadowSegmented(iniValues) { saveUpdates(mapOf("dw8_shadows" to it)) } // dw8-android-shadows4\n', t)
    anchor = '/** bsr-android-ui3: Widescreen on/off'
    if t.count(anchor) != 1:
        sys.exit('STOP: HomeScreen.kt: Widescreen box not found once (dw8-android-shadows4)')
    return t.replace(anchor, SHADOW_ROW_FN + anchor)

def main():
    repo, assets = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    src, dst = repo / 'android-launcher', repo / 'android-launcher-dw8'
    if 'com.lxnis.dmc' not in (src / 'app/build.gradle.kts').read_text(encoding='utf-8'):
        sys.exit('STOP: android-launcher is not the DmC launcher (run dmc_android_patch.py first)')
    needed = ['bg_wallpaper.jpeg', 'icon.webp', 'ic_dw8_background.webp', 'ic_dw8_foreground.webp',
              'ic_profile_dw8.webp'] + \
             [f'ic_launcher{r}-{d}.webp' for r in ('', '_round') for d in ('mdpi', 'hdpi', 'xhdpi', 'xxhdpi', 'xxxhdpi')]
    missing = [n for n in needed if not (assets / n).is_file()]
    if missing:
        sys.exit(f'STOP: missing in {assets}: {", ".join(missing)}')

    # Fresh copy of the sources (Gradle caches in android-launcher-dw8 are kept).
    shutil.copytree(src, dst, ignore=SKIP, dirs_exist_ok=True)
    keep = {'build', '.gradle', '.kotlin', '.cxx', 'local.properties'}
    for path in sorted(dst.rglob('*'), reverse=True):
        rel = path.relative_to(dst)
        if keep & set(rel.parts) or '_dw8' in path.name:
            continue
        if not (src / rel).exists():
            shutil.rmtree(path) if path.is_dir() else path.unlink()

    app = dst / 'app'
    main_ = app / 'src/main'
    java = main_ / 'java/com/gow3/android'
    edit(app / 'build.gradle.kts', lambda t: re.sub(r'versionName = "[^"]*"',  # dw8-android-version: DW8_VERSION names a release build, else the build time
                                                  'versionName = "' + (os.environ.get('DW8_VERSION') or '1.0-dw8-' + time.strftime('%Y%m%d.%H%M')) + '"',
         once(t, 'applicationId = "com.lxnis.dmc"', f'applicationId = "{APP_ID}"', 'applicationId')))
    # dw8-android-quina: DW8_ID_SUFFIX (dw8_android_apk.sh): .quina for the personal APK with the recomp module,
    # none for a release, .debug otherwise (as dmc4-android-quina, reo-android-recomp).
    edit(app / 'build.gradle.kts', lambda t: re.sub(r'applicationIdSuffix = "[^"]*"',
         'applicationIdSuffix = "' + os.environ.get('DW8_ID_SUFFIX', '.debug') + '"', t))
    # dw8-android-gamecat: android:appCategory="game" next to isGame, so the system's game modes (Xiaomi Game Turbo,
    # its higher CPU limits) see the app as a game.
    edit(main_ / 'AndroidManifest.xml', lambda t: t if 'android:appCategory' in t else once(t,
         '        android:isGame="true"\n', '        android:isGame="true"\n        android:appCategory="game"\n', 'manifest isGame'))
    # dw8-android-gamemode: what else B4S-Android (seen as a game by Xiaomi's Game Turbo) declares: a game mode config
    # offering Performance (Android 13+ game modes, `cmd game mode performance`), the gamepad and Vulkan features,
    # and profileable for simpleperf from adb.
    (main_ / 'res/xml').mkdir(parents=True, exist_ok=True)
    (main_ / 'res/xml/game_mode_config_dw8.xml').write_text(
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<!-- dw8-android-gamemode: Performance and Battery game modes (API 33+), as B4S-Android -->\n'
        '<game-mode-config xmlns:android="http://schemas.android.com/apk/res/android"\n'
        '    android:supportsPerformanceGameMode="true"\n'
        '    android:supportsBatteryGameMode="true"\n'
        '    android:allowGameAngleDriver="false"\n'
        '    android:allowGameDownscaling="false"\n'
        '    android:allowGameFpsOverride="false" />\n', encoding='utf-8')
    edit(main_ / 'AndroidManifest.xml', lambda t: t if 'dw8-android-gamemode' in t else once(once(t,
         '    <uses-permission android:name="android.permission.INTERNET" />\n',
         '    <!-- dw8-android-gamemode -->\n'
         '    <uses-feature android:name="android.hardware.vulkan.level" android:version="0" android:required="true" />\n'
         '    <uses-feature android:name="android.hardware.gamepad" android:required="false" />\n'
         '    <uses-permission android:name="android.permission.INTERNET" />\n', 'manifest features'),
         '        android:theme="@style/GameTheme">\n',
         '        android:theme="@style/GameTheme">\n'
         '        <profileable android:shell="true" />\n'
         '        <meta-data\n'
         '            android:name="android.game_mode_config"\n'
         '            android:resource="@xml/game_mode_config_dw8" />\n', 'manifest game mode'))
    edit(main_ / 'res/values/strings.xml', strings(False))
    edit(main_ / 'res/values-zh-rCN/strings.xml', strings(True))
    edit(app / 'src/debug/res/values/strings.xml', strings(False))
    edit(java / 'game/GameActivity.java', lambda t: once(t,
         '"CUSA01022"}; // dmc-android', f'"CUSA01022","{SERIAL}"}}; // dmc-android dw8-android', 'GameActivity serials'))
    edit(java / 'data/session/GameFolderManager.kt', lambda t: once(t,
         '"CUSA01022") // dmc-android', f'"CUSA01022", "{SERIAL}") // dmc-android dw8-android', 'folder serials'))
    edit(java / 'data/PatchCatalog.kt', lambda t: once(t,
         '            "CUSA01022" to setOf("01.00", "01.03"),',
         f'            "{SERIAL}" to setOf("01.00", "01.03"), // dw8-android: Dynasty Warriors 8 XL\n'
         '            "CUSA01022" to setOf("01.00", "01.03"),',
         'catalog versions'))
    catalog = repo / f'patches/God_of_War_III_Remastered_{SERIAL}.xml'
    if not catalog.is_file() or catalog.read_text(encoding='utf-8') != PATCH_XML:
        catalog.write_text(PATCH_XML, encoding='utf-8')
    # The shared runtime payload (out/bionic) carries DmC's app id in its manifest: accept it here.
    edit(java / 'game/RuntimeInstaller.java', lambda t: once(t,
         '!text.contains("\\"application_id\\": \\"" + manifestId + "\\"") ||',
         '!(text.contains("\\"application_id\\": \\"" + manifestId + "\\"") || // dw8-android: or the shared\n'
         '                  text.contains("\\"application_id\\": \\"com.lxnis.dmc\\"")) ||   // DmC payload',
         'runtime manifest identity'))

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

    # dw8-android-reso2: 360p as a render_resolution option (shown because the catalog has "Resolution Patch - 360p";
    # 480p is gow3_android's own).
    edit(java / 'data/model/LaunchParams.kt', lambda t: t if '"360p"' in t else once(t,
         '                LaunchOption("480p", R.string.param_option_480p),\n',
         '                LaunchOption("360p", R.string.param_option_360p), // dw8-android-reso2\n'
         '                LaunchOption("480p", R.string.param_option_480p),\n',
         'LaunchParams 360p option'))

    # dw8-android-port: Load Folder / Load PKG on the first-run page, the game read straight from the .pkg
    # files (Sengoku Basara's apply_pkg), and the status bar fix.
    B.apply_pkg(main_, java, DW8_GAME)
    B.apply_hud(main_, java) # dw8-android-port: the stats panel and its frame-time graph (bsr_hud3.java)
    B.apply_quina(java) # dw8-android-recomp: a personal APK's own recomp module (dw8_android_apk.sh)
    edit(java / 'game/drawer/GameDrawer.java', drawer_center) # dw8-android: the in-game menu in the middle
    edit(java / 'game/GameActivity.java', dw8_controller_toggle) # dw8-android-ctrltoggle: controls on/off at once
    edit(java / 'game/GameActivity.java', dw8_needs_update) # wo3u-android-needs102: exit 43 explained

    # Profile picture: the launcher's emblem instead of the initial.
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
              ('ic_profile_dw8.webp', 'drawable-nodpi/ic_profile_dw8.webp'),
              ('ic_dw8_background.webp', 'drawable-nodpi/ic_dw8_background.webp'),
              ('ic_dw8_foreground.webp', 'drawable-nodpi/ic_dw8_foreground.webp')]
    for d in ('mdpi', 'hdpi', 'xhdpi', 'xxhdpi', 'xxxhdpi'):
        copies += [(f'ic_launcher-{d}.webp', f'mipmap-{d}/ic_launcher.webp'),
                   (f'ic_launcher_round-{d}.webp', f'mipmap-{d}/ic_launcher_round.webp')]
    for name, target in copies:
        shutil.copyfile(assets / name, res / target)
    for name in ('ic_launcher.xml', 'ic_launcher_round.xml'):
        (res / 'mipmap-anydpi' / name).write_text(ADAPTIVE, encoding='utf-8')

    # dw8-android-layout: the same Home as Basara (bsr_launcher_custom): a one-tap resolution row and
    # Edit layout (hold a part to move it, hide it, gaps); Download/dw8_home_layout.json.
    custom = Path(__file__).resolve().parent / 'bsr_launcher_custom/app/src/main/java/com/gow3/android'
    for rel, fix in (('feature/home/HomeScreen.kt', lambda t: t.replace('R.drawable.ic_profile_bsr', 'R.drawable.ic_profile_dw8')
                      .replace('bsr_home_layout.json', 'dw8_home_layout.json')
                      .replace('0xFFD81E2A', '0xFF8B3DFF').replace('0xFF23408F', '0xFF5B2BB5').replace('0xFF1C2F6E', '0xFF3A1F7A')),
                     ('data/model/MobilePresets.kt', lambda t: t),
                     ('game/PerfHudOverlay.java', lambda t: t)):  # bsr-android-hud2: temps, battery, top-left
        if (custom / rel).is_file():
            (main_ / 'java/com/gow3/android' / rel).write_text(fix((custom / rel).read_text(encoding='utf-8')), encoding='utf-8')
            print(f'Dynasty Warriors 8 XL launcher: {rel} from Basara (layout)')

    # mtk-android-drivers: the driver download list with PanVK for Mali (faux123, JimVulkan Mesa 27)
    # next to the Turnip builds: Basara's list (bsr_launcher_custom) when it is there.
    sources = Path(__file__).resolve().parent / 'bsr_launcher_custom/app/src/main/assets/driver_sources.json'
    if sources.is_file():
        shutil.copyfile(sources, main_ / 'assets' / 'driver_sources.json')
        print('Dynasty Warriors 8 XL launcher: driver downloads with PanVK (Mali) and Turnip (Adreno)')

    # Violet over every colour in the launcher.
    themed = 0
    for path in [p for p in main_.rglob('*') if p.is_file() and p.suffix in ('.xml', '.kt', '.java')]:
        text = path.read_text(encoding='utf-8')
        new = vergil(text)
        if new != text:
            path.write_text(new, encoding='utf-8')
            themed += 1
    print(f'Dynasty Warriors 8 XL launcher: theme in {themed} files')

    # dw8-android-port: Sengoku Basara's redesign: Home (resolution, FPS limit, driver, Lossless.dll, support row,
    # LAUNCH), Settings (General with LOAD PKG, Performance, Controls, Driver), About with credits, violet.
    edit(main_ / 'res/values/strings.xml', lambda t: re.sub(r'<string name="settings_subtitle">[^<]*</string>',
         '<string name="settings_subtitle">Game folders, GPU driver, performance and controls.</string>', t))
    B.apply_ui(dst, main_, java, DW8_GAME)
    edit(java / 'feature/home/HomeScreen.kt', dw8_home_rows) # dw8-android-vsynchome: VSync on Home (shadows: Patch tab)
    edit(java / 'feature/settings/SettingsScreen.kt', dw8_settings_tabs) # dw8-android-noperf: no PERFORMANCE tab
    edit(java / 'ui/components/LauncherComponents.kt', dw8_glow_components) # dw8-android-glow: gradient pills
    edit(java / 'feature/home/HomeScreen.kt', dw8_glow_home) # dw8-android-glow
    edit(java / 'feature/mods/ModsScreen.kt', dw8_patch_shadow_row) # dw8-android-shadows6: SHADOWS row on the Patch tab
    for path in sorted((java / 'feature').rglob('*.kt')) + [java / 'ui/LauncherScreen.kt']: # dw8-android-pill
        edit(path, dw8_pill_all)
    edit(java / 'ui/components/LauncherComponents.kt', lambda t: dw8_pill_all(t, in_components=True))

    left = [str(p.relative_to(dst)) for p in main_.rglob('*') if p.is_file() and p.suffix in ('.xml', '.kt', '.java')
            and re.search(r'DmC|God of War|战神', p.read_text(encoding='utf-8', errors='replace'))]
    print(f'Dynasty Warriors 8 XL launcher: {dst} (app id {APP_ID}, "{APP_NAME}", gow3_android layout, {renamed} code files renamed, '
          f'{len(copies)} images)')
    if left:
        print('  still mentioning DmC/God of War: ' + ', '.join(left))


if __name__ == '__main__':
    main()

