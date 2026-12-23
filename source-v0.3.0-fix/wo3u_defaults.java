// SPDX-License-Identifier: GPL-2.0-or-later
// Based on gow3_android by zFitness (https://github.com/zFitness/gow3_android).
// wo3u-defaults (2026-12-23): the first settings follow the phone's chip. Written by wo3u_launcher.py from
// wo3u_defaults.java as data/Wo3uDefaults.java.
//   MediaTek (and any other phone with a Mali GPU, such as Google's Tensor): EFFECTS LOW, 30 FPS
//   Snapdragon and the rest: EFFECTS FULL, 30 FPS
// Set once (dmc.ini wo3u_defaults), also on an installation from before this build; what the player picks after that stays.
package com.gow3.android.data;

import com.gow3.android.core.settings.Gow3Settings;

import java.io.File;
import java.util.LinkedHashMap;
import java.util.Locale;
import java.util.Map;

public final class Wo3uDefaults {
    private static final String KEY = "wo3u_defaults";

    private Wo3uDefaults() {}

    /** MediaTek, or a Mali GPU: 30 FPS and light effects are what holds. */
    public static boolean light() {
        final String hardware = String.valueOf(android.os.Build.HARDWARE).toLowerCase(Locale.ROOT);
        String maker = "";
        if (android.os.Build.VERSION.SDK_INT >= 31) maker = String.valueOf(android.os.Build.SOC_MANUFACTURER).toLowerCase(Locale.ROOT);
        return light(new File("/dev/mali0").exists(), hardware, maker);
    }

    static boolean light(boolean mali, String hardware, String maker) {
        return mali || maker.contains("mediatek") || hardware.matches("mt[0-9]{4}.*");
    }

    /** wo3u-android-launchver: "01.02" when the game (its update folder, if there is one) is that version, else "". */
    public static String version(String game, String update) {
        final String dir = update != null && !update.isEmpty() ? update : game;
        if (dir == null) return "";
        try {
            final byte[] sfo = java.nio.file.Files.readAllBytes(new File(dir, "sce_sys/param.sfo").toPath());
            return new String(sfo, java.nio.charset.StandardCharsets.ISO_8859_1).contains("01.02") ? "01.02" : "";
        } catch (java.io.IOException e) {
            return "";
        }
    }

    /** At the launcher's start: the first settings, once. */
    public static void apply(File ini) { apply(ini, light()); }

    static void apply(File ini, boolean light) {
        final Map<String, String> now = Gow3Settings.read(ini);
        if (now.containsKey(KEY)) return;
        final Map<String, String> set = new LinkedHashMap<>();
        set.put("fps_limit", "30");
        set.put("dw8_effects", light ? "light" : "full");
        if (!now.containsKey("render_resolution")) set.put("render_resolution", "720p"); // gow3-default.ini's
        set.put(KEY, ini.isFile() ? "2" : "1"); // 1: a new file, the runtime's other defaults are still missing
        Gow3Settings.update(ini, set);
    }

    /** When the game's data is prepared: the rest of the runtime's default settings for a file made by apply(). */
    static void merge(File ini, File defaults) {
        final Map<String, String> now = Gow3Settings.read(ini);
        if (!"1".equals(now.get(KEY)) || defaults == null || !defaults.isFile()) return;
        final Map<String, String> set = new LinkedHashMap<>(Gow3Settings.read(defaults));
        set.keySet().removeAll(now.keySet());
        set.put(KEY, "2");
        Gow3Settings.update(ini, set);
    }
}
