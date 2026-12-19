#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""WARRIORS OROCHI 3 Ultimate (CUSA00661) launcher for Android: Dynasty Warriors 8 XL's launcher (dw8_launcher.py,
same studio and engine) built into android-launcher-wo3u with
  - app id com.lxnis.wo3u (next to the other ports), name "Warriors Orochi 3 Ultimate";
  - CUSA00661 accepted as a game folder (versions 01.00 and 01.02);
  - no DW8 eboot entries in the patch catalog (DW8's addresses mean nothing in this eboot): its own 360p-720p
    choices, drawn with the runtime's scene proxies (wo3u-android-reso);
  - DW8's art for now (dw8_assets_violet: the launcher's own, no game images).
dw8_launcher.py is read and changed in memory, so DW8's launcher work comes along; it is not modified on disk.
The runtime side is in dw8_android_patch.py (wo3u-*), run-bionic.sh's DW8 blocks run for CUSA00661 too.
Based on gow3_android by zFitness (https://github.com/zFitness/gow3_android), GPL-2.0-or-later.
    python3 wo3u_launcher.py /path/to/dmc_android /path/to/dw8_assets_violet
"""
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
source = (here / 'dw8_launcher.py').read_text(encoding='utf-8')
CHANGES = [
    ("APP_ID = 'com.lxnis.dw8xl'", "APP_ID = 'com.lxnis.wo3u'"),
    ("APP_NAME = 'Dynasty Warriors 8: Xtreme Legends'", "APP_NAME = 'Warriors Orochi 3 Ultimate'"),
    ("SHORT = 'Dynasty Warriors 8 XL'", "SHORT = 'Warriors Orochi 3 Ultimate'"),
    ("FILE_TAG = 'DW8'", "FILE_TAG = 'WO3U'"),
    ("SERIAL = 'CUSA00365'", "SERIAL = 'CUSA00661'"),
    ("\n\n# dw8-android-shadows3 (2026-12-17)",
     "\nPATCH_XML = WO3U_PATCH_XML(PATCH_XML_EMPTY)  # wo3u-android-reso: no DW8 eboot entries\n\n# dw8-android-shadows3 (2026-12-17)"),
    ("'<string name=\"title_god_of_war_iii\">DYNASTY WARRIORS 8</string>'",
     "'<string name=\"title_god_of_war_iii\">WARRIORS OROCHI 3</string>'"),
    ("('猛将传 完全版' if zh else 'XTREME LEGENDS')", "('ULTIMATE' if zh else 'ULTIMATE')"),
    ("'tag': 'Dynasty Warriors 8 XL launcher',", "'tag': 'Warriors Orochi 3 Ultimate launcher',"),
    ("'name': 'Dynasty Warriors 8: Xtreme Legends Complete Edition',", "'name': 'WARRIORS OROCHI 3 Ultimate',"),
    ("'app_ver': '01.00',", "'app_ver': '01.02',"),
    ("repo / 'android-launcher-dw8'", "repo / 'android-launcher-wo3u'"),
    ("'1.0-dw8-'", "'1.0-wo3u-'"),
    ("SHADOW_NOOP = _DW8_NOOP_LINE", "SHADOW_NOOP = WO3U_NOOP  # wo3u-android: the Patch tab's shadow entries"),
    ("SHADOW_APPVER = '01.00'", "SHADOW_APPVER = '01.02'  # wo3u-android: WO3U's dump is 01.02"),
    ('f\'            "{SERIAL}" to setOf("01.00", "01.03"), // dw8-android: Dynasty Warriors 8 XL\\n\'',
     'f\'            "{SERIAL}" to setOf("01.00", "01.02"), // wo3u-android: Warriors Orochi 3 Ultimate\\n\''),
]
for old, new in CHANGES:
    if source.count(old) != 1:
        sys.exit(f'STOP: dw8_launcher.py: {old[:60]!r} found {source.count(old)}x (expected 1)')
    source = source.replace(old, new)
# wo3u-android-reso (2026-12-17): 360p-720p as DW8 does them: the runtime draws the 3D scene into smaller proxies
# (run-bionic: GOW3_SCENE_RES, GOW3_SCENE_LAYOUT=dw8) and the game keeps its 1920x1080 frame. The entries only name
# the choice for the launcher's RESOLUTION row: one line writing the bytes already there (1920 in the KTGL engine's
# screen size, eboot 0x76a747, the site DW8 has at 0x92108b).
WO3U_NOOP = ('            <Line Type="bytes" Address="0x76a747" Value="80070000" '
             'Pattern="3a 00 48 8d 5d 88 c7 85 30 ff ff ff 80 07 00 00 c7 85 34 ff" At="0xc" />')
WO3U_SIZES = (('360p', '640x360'), ('480p', '854x480'), ('540p', '960x540'), ('720p', '1280x720'))


# wo3u-60fps (2026-12-19): the "60 FPS" entry of wo3u_60fps.xml (the game's logic and frame interval forced to 1
# vblank, eboot 01.02 0x99df00 and 0x99df30); the same file feeds wo3u_android_run.sh and wo3u_make_recomp.sh.
import re as _re
WO3U_60FPS_BLOCK = '    ' + _re.search(r'<Metadata .*?</Metadata>', (here / 'wo3u_60fps.xml').read_text(encoding='utf-8'),
                                     _re.S).group(0) + '\n'
# wo3u-wide (2026-12-19): "Widescreen 21:9 (2560x1080)" from wo3u_wide.xml (screen size, buffers, viewports and the
# run-time screen-size floats); run-bionic sets WO3U_WIDE_VP when it is on (wo3u_wide_patch.py).
# Off for now (2560x1080 is too heavy on the phone without scene proxies): WO3U_WIDE_ENTRY=1 puts it in the catalog.
import os as _os
WO3U_WIDE_BLOCK = '' if _os.environ.get('WO3U_WIDE_ENTRY') != '1' else '    ' + _re.search(r'<Metadata .*?</Metadata>', (here / 'wo3u_wide.xml').read_text(encoding='utf-8'),
                                    _re.S).group(0) + '\n'


def WO3U_PATCH_XML(empty):
    # wo3u-fps2: no "60 FPS" entry any more: the Home FPS limit decides (60 = the runtime's adaptive 60 FPS)
    blocks = WO3U_WIDE_BLOCK + ''.join(
        f'    <Metadata Title="WARRIORS OROCHI 3 Ultimate" Name="Resolution Patch - {name}" '
        f'Note="Draws the 3D scene at {size} (scene proxies in the runtime, as for Dynasty Warriors 8) and scales it to '
        f'the screen; the game keeps its 1920x1080 frame. This entry changes nothing in the game." '
        f'Author="wo3u-android-reso" PatchVer="2.0" AppVer="01.02" AppElf="eboot.bin" isEnabled="false">\n'
        f'        <PatchList>\n{WO3U_NOOP}\n        </PatchList>\n    </Metadata>\n'
        for name, size in WO3U_SIZES)
    return empty.replace('</Patch>\n', blocks + '</Patch>\n', 1)


sys.path.insert(0, str(here))
exec(compile(source, str(here / 'dw8_launcher.py') + ' (wo3u)', 'exec'), {'__name__': '__main__', '__file__': str(here / 'dw8_launcher.py'), 'WO3U_PATCH_XML': WO3U_PATCH_XML, 'WO3U_NOOP': WO3U_NOOP})

# wo3u-fps2 (2026-12-19): the FPS limit row offers 30 and 60 only (no "Unlimited"): 60 is the runtime's adaptive
# 60 FPS (run-bionic WO3U_60FPS), anything else runs the game's own 30.
_lp = Path(sys.argv[1]) / 'android-launcher-wo3u/app/src/main/java/com/gow3/android/data/model/LaunchParams.kt'
_old = 'option.value == "0" || (option.value.toIntOrNull() ?: 0) <= cap'
_new = 'option.value != "0" && (option.value.toIntOrNull() ?: 0) <= cap /* wo3u-fps2: no Unlimited */'
_text = _lp.read_text(encoding='utf-8')
if 'wo3u-fps2' not in _text:
    if _text.count(_old) != 1:
        sys.exit(f'STOP: LaunchParams.kt: the FPS limit filter found {_text.count(_old)}x (wo3u-fps2)')
    _lp.write_text(_text.replace(_old, _new), encoding='utf-8')
    print('LaunchParams.kt: FPS limit 30 / 60 (no Unlimited)')
