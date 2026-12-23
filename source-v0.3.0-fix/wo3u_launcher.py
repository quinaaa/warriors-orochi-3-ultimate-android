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


# wo3u-cheats (2026-12-20): the Cheat tab in the launcher (CheatScreen_wo3u.kt from wo3u_cheats_tab.kt), in the in-game
# menu (CheatPane_wo3u.java from wo3u_cheats_pane.java) and the badge over the game (CheatBadgeOverlay_wo3u.java), as
# DMC4 SE's and RE Origins' were; the runtime side is wo3u_cheats_patch.py (One Hit Kill, gow3data/cheats.state).
import shutil as _sh
_app = Path(sys.argv[1]) / 'android-launcher-wo3u/app/src/main'
_java = _app / 'java/com/gow3/android'
for _src, _dst in (('wo3u_cheats_tab.kt', 'feature/mods/CheatScreen_wo3u.kt'),
                   ('wo3u_cheats_pane.java', 'game/drawer/CheatPane_wo3u.java'),
                   ('wo3u_cheats_badge.java', 'game/CheatBadgeOverlay_wo3u.java')):
    if not (here / _src).is_file():
        sys.exit(f'STOP: missing {here / _src}')
    _sh.copyfile(here / _src, _java / _dst)


def _edit(path, fn):
    text = path.read_text(encoding='utf-8')
    new = fn(text)
    if new != text:
        path.write_text(new, encoding='utf-8')


def _once(text, old, new, what):
    if text.count(old) != 1:
        sys.exit(f'STOP: {what}: found {text.count(old)}x (wo3u-cheats)')
    return text.replace(old, new)


def _cheat_tab(t):
    if 'LauncherTab.CHEAT' in t:
        return t
    t = _once(t, 'private enum class LauncherTab { HOME, SETTINGS, MODS, ABOUT }',
              'private enum class LauncherTab { HOME, SETTINGS, MODS, CHEAT, ABOUT } // wo3u-cheats', 'LauncherTab')
    t = _once(t, 'import com.gow3.android.feature.mods.ModsScreen\n',
              'import com.gow3.android.feature.mods.ModsScreen\nimport com.gow3.android.feature.mods.CheatScreen\n',
              'LauncherScreen import')
    t = _once(t, '        LauncherTab.MODS -> ModsScreen()\n',
              '        LauncherTab.MODS -> ModsScreen()\n        LauncherTab.CHEAT -> CheatScreen() // wo3u-cheats\n',
              'LauncherScreen tab content')
    t = _once(t, '            NavItem(LauncherTab.MODS, selectedTab == LauncherTab.MODS, stringResource(R.string.nav_mods), "☰", onTabSelected)\n',
              '            NavItem(LauncherTab.MODS, selectedTab == LauncherTab.MODS, stringResource(R.string.nav_mods), "☰", onTabSelected)\n'
              '            NavItem(LauncherTab.CHEAT, selectedTab == LauncherTab.CHEAT, "Cheat", "⚔", onTabSelected)\n',
              'LauncherScreen bottom item')
    t = _once(t, '        RailItem(LauncherTab.MODS, selectedTab == LauncherTab.MODS, stringResource(R.string.nav_mods), "☰", onTabSelected)\n',
              '        RailItem(LauncherTab.MODS, selectedTab == LauncherTab.MODS, stringResource(R.string.nav_mods), "☰", onTabSelected)\n'
              '        Spacer(Modifier.height(10.dp))\n'
              '        RailItem(LauncherTab.CHEAT, selectedTab == LauncherTab.CHEAT, "Cheat", "⚔", onTabSelected)\n',
              'LauncherScreen rail item')
    return t


def _cheat_drawer(t):
    if 'CheatPane' in t:
        return t
    t = _once(t, '        registerPane(new ControlsPane(ctx, callbacks));\n',
              '        registerPane(new ControlsPane(ctx, callbacks));\n        registerPane(new CheatPane(ctx)); // wo3u-cheats\n',
              'GameDrawer pane')
    return _once(t, '        if (pane instanceof ControlsPane) return DrawerTab.CONTROLS;\n',
                 '        if (pane instanceof ControlsPane) return DrawerTab.CONTROLS;\n'
                 '        if (pane instanceof CheatPane) return DrawerTab.CHEAT; // wo3u-cheats\n', 'GameDrawer tabOf')


_edit(_java / 'ui/LauncherScreen.kt', _cheat_tab)
_edit(_java / 'game/drawer/DrawerTab.java', lambda t: t if 'CHEAT' in t else _once(t,
      '    GRAPHICS,\n    CONTROLS\n', '    GRAPHICS,\n    CONTROLS,\n    CHEAT // wo3u-cheats\n', 'DrawerTab'))
_edit(_java / 'game/drawer/DrawerTabSpec.java', lambda t: t if 'case CHEAT' in t else _once(t,
      '            case CONTROLS: return new DrawerTabSpec(R.string.drawer_tab_controls, R.drawable.ic_gamepad);\n',
      '            case CONTROLS: return new DrawerTabSpec(R.string.drawer_tab_controls, R.drawable.ic_gamepad);\n'
      '            case CHEAT: return new DrawerTabSpec(R.string.wo3u_drawer_tab_cheat, R.drawable.ic_cheats); // wo3u-cheats\n',
      'DrawerTabSpec'))
_edit(_java / 'game/drawer/GameDrawer.java', _cheat_drawer)
_edit(_java / 'game/GameActivity.java', lambda t: t if 'CheatBadgeOverlay' in t else _once(t,
      '        screen.addView(perfHud,frame(-1,-1,Gravity.CENTER));\n',
      '        screen.addView(perfHud,frame(-1,-1,Gravity.CENTER));\n'
      '        screen.addView(new CheatBadgeOverlay(this),frame(-1,-1,Gravity.CENTER)); // wo3u-cheats\n',
      'GameActivity cheat badge'))
_edit(_app / 'res/values/strings.xml', lambda t: t if 'wo3u_drawer_tab_cheat' in t else _once(t, '</resources>',
      '    <!-- wo3u-cheats -->\n'
      '    <string name="wo3u_drawer_tab_cheat">Cheat</string>\n'
      '    <string name="wo3u_cheat_onehit">1 Hit Kill</string>\n</resources>', 'strings.xml cheats'))
_edit(_app / 'res/values/strings.xml', lambda t: t if 'wo3u_cheat_health' in t else _once(t, '</resources>',
      '    <string name="wo3u_cheat_health">Infinite Health</string>\n'
      '    <string name="wo3u_cheat_musou">Infinite Musou</string>\n'
      '    <string name="wo3u_cheat_team">Full Team Gauge</string>\n</resources>', 'strings.xml cheats3'))
print('Launcher: Cheat tab, in-game Cheat pane and badge (wo3u-cheats: One Hit Kill, Health, Musou, Team Gauge)')


# wo3u-effects (2026-12-22): EFFECTS on the Patch tab, under SHADOWS (gow3.ini dw8_effects; run-bionic.sh reads it,
# dw8_android_patch.py wo3u-android-effects): the transparent smoke, dust and slashes that slow battles down on Mali.
# Unset = LIGHT on Mali (/dev/mali0), FULL elsewhere, as run-bionic.sh decides.
_FX_FN = """

/** wo3u-effects: EFFECTS on the Patch tab as one row (gow3.ini dw8_effects; run-bionic.sh reads it). */
@Composable
private fun PatchEffectsRow(ini: Map<String, String>, enabled: Boolean, apply: (String) -> Unit) {
    val levels = listOf("off" to "OFF", "light" to "LOW", "full" to "FULL")
    val preset = if (java.io.File("/dev/mali0").exists()) "light" else "full"
    val selected = ini["dw8_effects"]?.takeIf { value -> levels.any { it.first == value } } ?: preset
    val bebas = androidx.compose.ui.text.font.FontFamily(androidx.compose.ui.text.font.Font(R.font.bebas_neue))
    Column(modifier = Modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Text("EFFECTS", color = LauncherColors.gold, fontFamily = bebas, fontSize = 18.sp, letterSpacing = 1.sp)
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


def _effects_row(t):
    if 'wo3u-effects' in t:
        return t.replace('"light" to "LIGHT"', '"light" to "LOW"')
    t = _once(t, '                // bsr-android-ui3: resolution is chosen on Home.\n',
              '                PatchEffectsRow(ini, !saving) { level -> // wo3u-effects\n'
              '                    scope.launch {\n'
              '                        val file = Gow3Data.config(context)\n'
              '                        val values = withContext(Dispatchers.IO) {\n'
              '                            if (Gow3Settings.update(file, mapOf("dw8_effects" to level))) Gow3Settings.read(file) else null\n'
              '                        }\n'
              '                        if (values != null) { ini = values; notice = R.string.mods_saved } else notice = R.string.settings_save_failed\n'
              '                    }\n'
              '                }\n'
              '                // bsr-android-ui3: resolution is chosen on Home.\n', 'ModsScreen effects row')
    return t.rstrip('\n') + '\n' + _FX_FN


_edit(_java / 'feature/mods/ModsScreen.kt', _effects_row)
print('Launcher: EFFECTS row on the Patch tab (wo3u-effects)')


# wo3u-widecam (2026-12-23): WIDESCREEN on Home (gow3.ini wo3u_widescreen): the app stretches the frame over a screen
# wider than 16:9 and gives the runtime the surface's size (WO3U_WIDE_SCREEN), which widens the game's cameras to match
# (wo3u_wide_patch.py). Off: 16:9 with bars, as before.
def _wide_home(t):
    if 'wo3u_widescreen' in t:
        return t
    t = _once(t, 'private const val BSR_WIDESCREEN = false', 'private const val BSR_WIDESCREEN = true', 'HomeScreen widescreen switch')
    if t.count('iniValues["bsr_widescreen"]') != 2 or t.count('mapOf("bsr_widescreen" to') != 2:
        sys.exit('STOP: HomeScreen.kt: the widescreen switch is not where it was (wo3u-widecam)')
    return t.replace('iniValues["bsr_widescreen"]', 'iniValues["wo3u_widescreen"]').replace(
        'mapOf("bsr_widescreen" to', 'mapOf("wo3u_widescreen" to')


def _cam_game(t):  # wo3u-camzoom: the CAMERA row's choice for the runtime (percent of the game's viewing angle)
    if 'wo3u-camzoom' in t:
        if '"WO3U_CAM_FOV","118"' in t:  # the first build's distances
            t = t.replace('"WO3U_CAM_FOV","136"', '"WO3U_CAM_FOV","155"').replace('"WO3U_CAM_FOV","118"', '"WO3U_CAM_FOV","136"')
        return t
    return _once(t, '        if (gameDir!=null) env.put("GOW3_GAME_DIR",gameDir);\n',
                 '        String wo3uCam=Gow3Settings.read(configIni(),"wo3u_camera"); // wo3u-camzoom\n'
                 '        if ("far".equals(wo3uCam)) env.put("WO3U_CAM_FOV","136");\n'
                 '        else if ("farther".equals(wo3uCam)) env.put("WO3U_CAM_FOV","155");\n'
                 '        if (gameDir!=null) env.put("GOW3_GAME_DIR",gameDir);\n', 'GameActivity camera')


def _wide_game(t):
    if 'wo3u-widecam' in t:
        return t
    t = _once(t, '    private int displayMode() {\n',
              '    private int displayMode() { return wo3uWide() ? 1 : displayModeIni(); } // wo3u-widecam\n'
              '    /** wo3u-widecam: the launcher\'s WIDESCREEN switch, on a screen wider than 16:9 only. */\n'
              '    private boolean wo3uWide() {\n'
              '        String v = Gow3Settings.read(configIni(), "wo3u_widescreen");\n'
              '        if (v == null || !v.trim().equals("1")) return false;\n'
              '        android.util.DisplayMetrics dm = new android.util.DisplayMetrics();\n'
              '        getWindowManager().getDefaultDisplay().getRealMetrics(dm);\n'
              '        int w = Math.max(dm.widthPixels, dm.heightPixels), h = Math.min(dm.widthPixels, dm.heightPixels);\n'
              '        return h > 0 && w * 9L > h * 16L * 101 / 100;\n'
              '    }\n'
              '    private int displayModeIni() {\n', 'GameActivity display mode')
    return _once(t, '        if (gameDir!=null) env.put("GOW3_GAME_DIR",gameDir);\n',
                 '        if (wo3uWide() && screen!=null && screen.getHeight()>0) // wo3u-widecam: the area the frame fills\n'
                 '            env.put("WO3U_WIDE_SCREEN",Math.max(screen.getWidth(),screen.getHeight())+"x"+Math.min(screen.getWidth(),screen.getHeight()));\n'
                 '        if (gameDir!=null) env.put("GOW3_GAME_DIR",gameDir);\n', 'GameActivity widescreen size')


_edit(_java / 'feature/home/HomeScreen.kt', _wide_home)
_edit(_java / 'game/GameActivity.java', _wide_game)
_edit(_java / 'game/GameActivity.java', _cam_game)


# wo3u-camzoom (2026-12-23): CAMERA on the Patch tab, under EFFECTS (gow3.ini wo3u_camera): NORMAL, FAR (as from 1.4x
# the distance), FARTHER (1.6x). The row is EFFECTS' own, with other levels.
def _cam_row(t):
    if 'wo3u-camzoom' in t:
        return t.replace('Text("CAMERA",', 'Text("CAMERA (EXPERIMENTAL)",')
    a = t.index('/** wo3u-effects: EFFECTS on the Patch tab')
    fn = t[a:]
    for old, new in (('/** wo3u-effects: EFFECTS on the Patch tab as one row (gow3.ini dw8_effects; run-bionic.sh reads it). */',
                      '/** wo3u-camzoom: CAMERA on the Patch tab as one row (gow3.ini wo3u_camera; GameActivity reads it). */'),
                     ('private fun PatchEffectsRow(', 'private fun PatchCameraRow('),
                     ('"off" to "OFF", "light" to "LOW", "full" to "FULL"', '"normal" to "NORMAL", "far" to "FAR", "farther" to "FARTHER"'),
                     ('    val preset = if (java.io.File("/dev/mali0").exists()) "light" else "full"\n', '    val preset = "normal"\n'),
                     ('ini["dw8_effects"]', 'ini["wo3u_camera"]'), ('Text("EFFECTS",', 'Text("CAMERA (EXPERIMENTAL)",')):
        fn = _once(fn, old, new, 'ModsScreen camera row')
    a = t.index('                PatchEffectsRow(ini, !saving)')
    b = t.index('                // bsr-android-ui3: resolution is chosen on Home.\n', a)
    call = _once(_once(t[a:b], 'PatchEffectsRow(ini, !saving) { level -> // wo3u-effects', 'PatchCameraRow(ini, !saving) { level -> // wo3u-camzoom', 'camera call'),
                 'mapOf("dw8_effects" to level)', 'mapOf("wo3u_camera" to level)', 'camera setting')
    return t[:b] + call + t[b:].rstrip('\n') + '\n\n' + fn


_edit(_java / 'feature/mods/ModsScreen.kt', _cam_row)
print('Launcher: CAMERA row on the Patch tab (wo3u-camzoom)')
print('Launcher: WIDESCREEN on Home (wo3u-widecam)')


# wo3u-gamecheck (2026-12-23): a picked .pkg or game folder is checked for damage before it is used (GameCheck.java and
# GameCheckUi.kt, from wo3u_game_check.java and wo3u_game_check_ui.kt; the folder's list of sizes and SHA-256 is
# wo3u_files.txt, made from your own dump by wo3u_make_manifest.py).
# wo3u-needupdate: the port needs 1.02. Home says so under the game card with a button to add the update, and LAUNCH
# stays off until it is in; the message over the game screen (exit 43) is gone.
for _src, _dst in (('wo3u_game_check.java', 'data/session/GameCheck.java'),
                   ('wo3u_game_check_ui.kt', 'data/session/GameCheckUi.kt')):
    if not (here / _src).is_file():
        sys.exit(f'STOP: missing {here / _src}')
    _sh.copyfile(here / _src, _java / _dst)
_list, _list_dst = here / 'wo3u_files.txt', _app / 'assets/wo3u_files.txt'
if _list.is_file():
    _list_dst.parent.mkdir(parents=True, exist_ok=True)
    _sh.copyfile(_list, _list_dst)
    print(f'Launcher: the folder check knows {sum(1 for l in _list.open(encoding="utf-8") if l[:1] != "#")} game files (wo3u_files.txt)')
else:
    if _list_dst.exists():
        _list_dst.unlink()
    print('Launcher: no wo3u_files.txt (python3 wo3u_make_manifest.py): a game folder is only read, not compared')


def _check_pkg(t):
    if 'wo3u-gamecheck' in t:
        return t
    t = _once(t, '        prepare(kind, file)\n        return true\n', '        check(kind, file) // wo3u-gamecheck\n        return true\n', 'PkgImport picked')
    t = _once(t, '    /** Checks the picked package, then writes the index and the small game folder. */\n',
              '    private var checked = "" // wo3u-gamecheck: the check\'s line for the last message\n\n'
              '    /** wo3u-gamecheck: is it the right package, and is it damaged? Then [prepare]. */\n'
              '    private fun check(kind: Kind, picked: File) {\n'
              '        running = true\n'
              '        GameCheckUi.run(activity, picked.name,\n'
              '            work = { stop, progress ->\n'
              '                PkgFileSystem.open(picked).use { fs ->\n'
              '                    problemOf(kind, fs.info())?.let { throw PkgException(PkgException.Kind.UNSUPPORTED, it) }\n'
              '                }\n'
              '                GameCheck.pkg(picked, stop, progress)\n'
              '            },\n'
              '            use = { line -> checked = line; prepare(kind, picked) },\n'
              '            again = { running = false; openPicker(kind) },\n'
              '            failed = { e -> running = false; message("This .pkg can\'t be used", reason(e)) },\n'
              '        )\n'
              '    }\n\n'
              '    /** Checks the picked package, then writes the index and the small game folder. */\n', 'PkgImport check')
    t = _once(t, '                result = String.format(\n', '                result = checked + "\\n\\n" + String.format(\n', 'PkgImport result')
    return _once(t, '"\\n(no update)"', '"\\n(no update yet: update v$APP_VER is needed, Home asks for it)"', 'PkgImport no update')


def _check_folder(t):
    if 'wo3u-gamecheck' in t:
        return t
    return _once(t, '        if (kind == Kind.GAME) gamePrefs.setGameDir(path) else gamePrefs.setUpdateDir(path)\n',
                 '        // wo3u-gamecheck: looked at for damage first; the whole 1.02 game against the known good list\n'
                 '        val game = if (kind == Kind.GAME) File(path) else File(gamePrefs.gameDir() ?: path)\n'
                 '        val update = if (kind == Kind.UPDATE) File(path) else null\n'
                 '        val complete = com.gow3.android.data.model.GameSfo.read(File(update ?: game, "sce_sys/param.sfo"))?.get("APP_VER") == "01.02"\n'
                 '        val list = GameCheckUi.list(activity)\n'
                 '        GameCheckUi.run(activity, path,\n'
                 '            work = { stop, progress -> GameCheck.folder(game, update, list, complete, stop, progress) },\n'
                 '            use = { line ->\n'
                 '                if (kind == Kind.GAME) { if (complete) gamePrefs.clearUpdateDir(); gamePrefs.setGameDir(path) } else gamePrefs.setUpdateDir(path)\n'
                 '                android.widget.Toast.makeText(activity, line, android.widget.Toast.LENGTH_LONG).show()\n'
                 '            },\n'
                 '            again = { showFolderDialog(kind) },\n'
                 '            failed = { e ->\n'
                 '                AlertDialog.Builder(activity).setMessage(e.message ?: e.toString())\n'
                 '                    .setPositiveButton(activity.getString(R.string.dialog_ok), null).show()\n'
                 '            },\n'
                 '        )\n', 'GameFolderManager chosen')


_UPDATE_CARD = """
/** wo3u-needupdate: under the game card while the 1.02 update is missing: what is needed and the button to add it. */
@Composable
private fun UpdateNeededCard(gameDir: String?) {
    val activity = LocalContext.current as? android.app.Activity ?: return
    val fromPkg = gameDir != null && File(gameDir, ".bsr-pkg").isFile
    Column(
        modifier = Modifier
            .fillMaxWidth()
            .clip(GlowCard)
            .background(LauncherColors.surface)
            .border(BorderStroke(1.dp, LauncherColors.gold), GlowCard)
            .padding(14.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.spacedBy(8.dp),
    ) {
        Text("UPDATE 01.02 REQUIRED", color = LauncherColors.gold, fontFamily = Bebas, fontSize = 20.sp, letterSpacing = 1.sp)
        Text(
            if (fromPkg) "The game is loaded without its update. Add the update's .pkg (v01.02) to start."
            else "The game is loaded without its update. Choose the update folder (v01.02) to start.",
            color = LauncherColors.textMuted, fontSize = 12.sp, lineHeight = 16.sp, textAlign = TextAlign.Center,
        )
        Text(
            if (fromPkg) "ADD UPDATE PKG" else "CHOOSE UPDATE FOLDER",
            color = LauncherColors.textPrimary, fontSize = 13.sp, fontWeight = FontWeight.Bold, letterSpacing = 0.5.sp,
            textAlign = TextAlign.Center,
            modifier = Modifier
                .fillMaxWidth()
                .glowPill(GlowViolet, 12.dp)
                .clickable { // the result comes back through MainActivity
                    if (fromPkg) com.gow3.android.data.session.PkgImport(activity).chooseUpdatePkg()
                    else com.gow3.android.data.session.GameFolderManager(activity).chooseUpdateFolder()
                }
                .padding(vertical = 13.dp),
        )
    }
}
"""


def _home_update(t):
    if 'wo3u-needupdate' in t:
        return t
    t = _once(t, '    fun launch() {\n        when (val state = identity) {\n            is GameIdentityState.Ready -> onStartGame()\n',
              '    // wo3u-needupdate: the port is made for 1.02; without it LAUNCH stays off\n'
              '    val updateNeeded = when (val state = identity) {\n'
              '        is GameIdentityState.Ready -> state.catalog.appVersion != "01.02"\n'
              '        is GameIdentityState.Failed -> state.problem == CatalogProblem.VERSION || state.problem == CatalogProblem.INVALID_UPDATE\n'
              '        GameIdentityState.Loading -> false\n'
              '    }\n\n'
              '    fun launch() {\n        if (updateNeeded) return\n        when (val state = identity) {\n            is GameIdentityState.Ready -> onStartGame()\n', 'HomeScreen launch')
    for old, new, what in (('GameIdentityCard(identity, onOpenStorageCategory)\n', None, 'game card'),
                           ('LaunchButton(::launch)\n', 'LaunchButton(updateNeeded, ::launch)\n', 'LAUNCH')):
        if t.count(old) != 2:
            sys.exit(f'STOP: HomeScreen {what}: found {t.count(old)}x (expected 2, wo3u-needupdate)')
        if new:
            t = t.replace(old, new)
    lines = []
    for line in t.split('\n'):
        lines.append(line)
        if line.strip() == 'GameIdentityCard(identity, onOpenStorageCategory)':
            lines.append(line[:len(line) - len(line.lstrip())] + 'if (updateNeeded) UpdateNeededCard(gameDir) // wo3u-needupdate')
    t = '\n'.join(lines)
    t = _once(t, 'private fun LaunchButton(onClick: () -> Unit) {\n', 'private fun LaunchButton(off: Boolean, onClick: () -> Unit) {\n', 'LaunchButton')
    a = t.index('private fun LaunchButton(off')
    b = t.index('\n}\n', a)
    fn = _once(t[a:b], '            .glowPill(GlowLaunch, 18.dp) // dw8-android-glow\n            .clickable(onClick = onClick)\n',
               '            .then(if (off) Modifier.clip(GlowPill).background(LauncherColors.navSurface)\n'
               '                .border(BorderStroke(1.dp, LauncherColors.gold.copy(alpha = 0.25f)), GlowPill)\n'
               '                else Modifier.glowPill(GlowLaunch, 18.dp)) // dw8-android-glow\n'
               '            .clickable(enabled = !off, onClick = onClick)\n', 'LaunchButton look')
    fn = _once(fn, 'stringResource(R.string.launch_button), color = LauncherColors.textPrimary',
               'stringResource(R.string.launch_button), color = if (off) LauncherColors.textMuted else LauncherColors.textPrimary', 'LaunchButton text')
    fn = _once(fn, 'Text(stringResource(R.string.start_game_button), color', 'Text(if (off) "UPDATE 01.02 REQUIRED" else stringResource(R.string.start_game_button), color', 'LaunchButton line')
    t = t[:a] + fn + t[b:]
    return t.rstrip('\n') + '\n' + _UPDATE_CARD


def _first_update(t):
    if 'wo3u-needupdate' in t:
        return t
    t = _once(t, '    val ready = identity is GameIdentityState.Ready\n',
              '    val ready = identity is GameIdentityState.Ready\n'
              '    val whole = (identity as? GameIdentityState.Ready)?.catalog?.appVersion == "01.02" // wo3u-needupdate\n', 'FirstRunScreen version')
    t = _once(t, '                tag = stringResource(R.string.first_run_optional),\n                tagHighlighted = false,\n',
              '                tag = if (whole) "OK" else stringResource(R.string.first_run_required),\n                tagHighlighted = !whole,\n', 'FirstRunScreen tag')
    return _once(t, '"Optional: the update\'s .pkg, read together with the game\'s .pkg."',
                 '"Update 01.02 is required: its .pkg, read together with the game\'s .pkg."', 'FirstRunScreen text')


def _no_screen_message(t):
    a = t.find('                        if (code==43) error(')
    if a < 0:
        return t
    b = t.index('                        else if (code==4) error(', a)
    return t[:a] + '                        if (code==4) error(' + t[b + len('                        else if (code==4) error('):]


_edit(_java / 'data/session/PkgImport_bsr.kt', _check_pkg)
_edit(_java / 'data/session/GameFolderManager.kt', _check_folder)
_edit(_java / 'feature/home/HomeScreen.kt', _home_update)
_edit(_java / 'feature/firstrun/FirstRunScreen.kt', _first_update)
_edit(_java / 'game/GameActivity.java', _no_screen_message)
print('Launcher: damage check when a game is loaded (wo3u-gamecheck); LAUNCH needs update 01.02 (wo3u-needupdate)')


# wo3u-defaults (2026-12-23): the first settings follow the chip (Wo3uDefaults.java from wo3u_defaults.java): MediaTek
# and other Mali phones EFFECTS LOW, the rest FULL, both 30 FPS. On the former, picking 60 asks first.
if not (here / 'wo3u_defaults.java').is_file():
    sys.exit(f'STOP: missing {here / "wo3u_defaults.java"}')
_sh.copyfile(here / 'wo3u_defaults.java', _java / 'data/Wo3uDefaults.java')


def _defaults_main(t):
    if 'Wo3uDefaults' in t:
        return t
    return _once(t, '        gameFolderManager = GameFolderManager(this)\n',
                 '        com.gow3.android.data.Wo3uDefaults.apply(com.gow3.android.data.Gow3Data.config(this)) // wo3u-defaults\n'
                 '        gameFolderManager = GameFolderManager(this)\n', 'MainActivity defaults')


def _defaults_data(t):
    if 'Wo3uDefaults' in t:
        return t
    return _once(t, '        retireShowFps(new File(data, CONFIG));\n',
                 '        Wo3uDefaults.merge(new File(data, CONFIG), defaultConfig); // wo3u-defaults\n'
                 '        retireShowFps(new File(data, CONFIG));\n', 'Gow3Data defaults')


def _fps_shown(t):  # nothing saved: the game runs at 30 (run-bionic.sh), so 30 is shown
    if 'wo3u-defaults' in t:
        return t
    return _once(t, '            defaultValue = "60",\n        ),\n        LaunchParam(\n            key = "engine_fps"',
                 '            defaultValue = "30", // wo3u-defaults\n        ),\n        LaunchParam(\n            key = "engine_fps"', 'LaunchParams 30 FPS')


def _fps_ask(t):
    if 'wo3u-defaults' in t:
        return t
    t = _once(t, 'internal fun FpsLimitRow(ini: Map<String, String>, save: (String) -> Unit) {\n',
              'internal fun FpsLimitRow(ini: Map<String, String>, save: (String) -> Unit) {\n'
              '    val screen = androidx.compose.ui.platform.LocalContext.current // wo3u-defaults\n', 'FpsLimitRow')
    a = t.index('internal fun FpsLimitRow(')
    old = '                        expanded = false\n                        save(option.value)\n'
    return t[:a] + _once(t[a:], old,
                 '                        expanded = false\n'
                 '                        if (option.value == "60" && LaunchParams.valueOf(ini, param) != "60" && com.gow3.android.data.Wo3uDefaults.light()) {\n'
                 '                            android.app.AlertDialog.Builder(screen)\n'
                 '                                .setTitle("30 FPS is recommended")\n'
                 '                                .setMessage("30 FPS is more stable on this phone\'s chip. With 60, the whole game runs in slow motion " +\n'
                 '                                    "whenever the phone can\'t reach 60 FPS, mostly in big battles.")\n'
                 '                                .setPositiveButton("Keep 30") { _, _ -> save("30") }\n'
                 '                                .setNegativeButton("Use 60") { _, _ -> save("60") }\n'
                 '                                .show()\n'
                 '                        } else save(option.value)\n', 'FpsLimitRow 60')


_edit(_java / 'MainActivity.kt', _defaults_main)
_edit(_java / 'data/Gow3Data.java', _defaults_data)
_edit(_java / 'data/model/LaunchParams.kt', _fps_shown)
_edit(_java / 'feature/home/LaunchParameters.kt', _fps_ask)
print('Launcher: first settings by chip, and a question before 60 FPS on MediaTek/Mali (wo3u-defaults)')


# wo3u-android-launchver: the runtime's version check uses what the launcher read (no more "Game stopped (43)" on phones
# whose grep cannot search a binary file).
_edit(_java / 'game/GameActivity.java', lambda t: t if 'WO3U_APP_VER' in t else _once(t,
      '        if (updateDir!=null) env.put("GOW3_PATCH_DIR",updateDir);\n',
      '        if (updateDir!=null) env.put("GOW3_PATCH_DIR",updateDir);\n'
      '        env.put("WO3U_APP_VER",com.gow3.android.data.Wo3uDefaults.version(gameDir,updateDir)); // wo3u-android-launchver\n',
      'GameActivity version'))
print('Launcher: tells the runtime the game version (wo3u-android-launchver)')
