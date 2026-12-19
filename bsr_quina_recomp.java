// SPDX-License-Identifier: GPL-2.0-or-later
package com.gow3.android.game;

import android.content.Context;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.util.function.Consumer;

/** bsr-android-quina: a personal build (bsr_android_apk.sh with BSR_PERSONAL=1) carries the player's own recomp
 *  module as assets/quina/bsr_recomp.so. It is installed once per APK into files/quina_b4s/bsr_recomp.so, where
 *  run-bionic.sh picks it up. A normal build has no such asset and this does nothing. Never publish a personal APK:
 *  the module is made from the game's code.
 *  reo-android-recomp: every .so in assets/quina is installed under its own name (Resident Evil Origins carries one
 *  module per game: bsr_recomp1.so and bsr_recomp0.so); the other ports carry bsr_recomp.so alone, as before. */
final class QuinaRecomp {
    static void ensure(Context context, File files, Consumer<String> status) {
        String[] names;
        try { names = context.getAssets().list("quina"); }
        catch (IOException none) { return; }
        if (names == null || names.length == 0) return; // a normal build
        File dir = new File(files, "quina_b4s"), stamp = new File(dir, "apk.stamp");
        String apk;
        try {
            android.content.pm.PackageInfo info = context.getPackageManager().getPackageInfo(context.getPackageName(), 0);
            apk = info.lastUpdateTime + " " + info.versionName;
        } catch (Exception e) { apk = "unknown"; }
        try {
            boolean all = stamp.isFile() &&
                    apk.equals(new String(java.nio.file.Files.readAllBytes(stamp.toPath()), StandardCharsets.US_ASCII).trim());
            for (String name : names) if (name.endsWith(".so") && !new File(dir, name).isFile()) all = false;
            if (all) return; // already installed from this APK
            status.accept("Installing the recomp module…");
            if (!dir.isDirectory() && !dir.mkdirs()) throw new IOException("Cannot create " + dir);
            for (String name : names) {
                if (!name.endsWith(".so")) continue;
                File out = new File(dir, name), part = new File(dir, name + ".part");
                try (InputStream in = context.getAssets().open("quina/" + name);
                     FileOutputStream o = new FileOutputStream(part)) {
                    byte[] buffer = new byte[1 << 20];
                    int n;
                    while ((n = in.read(buffer)) != -1) o.write(buffer, 0, n);
                    o.getFD().sync();
                }
                if (!part.renameTo(out)) throw new IOException("Cannot install " + out);
                android.util.Log.i("BSR", "recomp module installed: " + out + " (" + out.length() + " bytes)");
            }
            try (FileOutputStream o = new FileOutputStream(stamp)) { o.write(apk.getBytes(StandardCharsets.US_ASCII)); }
        } catch (Exception ex) {
            android.util.Log.e("BSR", "recomp module not installed, the game runs under FEX", ex);
        }
    }

    private QuinaRecomp() {}
}
