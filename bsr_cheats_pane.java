package com.gow3.android.game.drawer;

// SPDX-License-Identifier: GPL-2.0-or-later
// Based on gow3_android by zFitness (https://github.com/zFitness/gow3_android).
// bsr-android-cheats: the in-game menu's Cheat tab (CheatPane_bsr.java, written by bsr_launcher.py from
// bsr_cheats_pane.java). It writes gow3data/cheats.state, which the runtime reads again every 300 ms (probe.c), so a
// change is live. The runtime installs them at every start and leaves gow3data/cheats.state.on when it did. Cheats by B4S-Android (PotatoRecomp/DeZer04) and krixsan, GPL-2.0-or-later.

import android.content.Context;
import android.view.View;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import com.gow3.android.R;
import com.gow3.android.core.settings.Gow3Settings;
import java.io.File;
import java.util.Collections;
import java.util.Map;

final class CheatPane implements DrawerPane {
    private static final String[] ON_OFF = { "OFF", "ON" };
    private static final String[] MODES = { "OFF", "Unlimited", "Trigger" };

    private final Context ctx;
    private final ScrollView scroll;
    private static final String[] JUMP = { "OFF", "x1.5", "x2", "x3", "x4", "x5" }; // bsr-android-highjump3
    private final DrawerOptionsRow godmode, onehit, basara, drive, highjump, gold;
    private final TextView note;

    CheatPane(Context ctx) {
        this.ctx = ctx;
        LinearLayout content = new LinearLayout(ctx);
        content.setOrientation(LinearLayout.VERTICAL);
        content.setPadding(dp(14), dp(10), dp(14), dp(16));

        godmode = new DrawerOptionsRow(ctx, R.string.bsr_cheat_godmode, ON_OFF, 0, i -> save("godmode", i)); // bsr-android-cheats2
        content.addView(godmode.view());
        onehit = new DrawerOptionsRow(ctx, R.string.bsr_cheat_onehit, ON_OFF, 0, i -> save("onehit", i));
        content.addView(onehit.view());
        basara = new DrawerOptionsRow(ctx, R.string.bsr_cheat_basara, MODES, 0, i -> save("basara", i));
        content.addView(basara.view());
        drive = new DrawerOptionsRow(ctx, R.string.bsr_cheat_drive, MODES, 0, i -> save("drive", i));
        content.addView(drive.view());
        highjump = new DrawerOptionsRow(ctx, R.string.bsr_cheat_highjump, JUMP, 0, i -> save("highjump", i));
        content.addView(highjump.view());
        gold = new DrawerOptionsRow(ctx, R.string.bsr_cheat_gold, ON_OFF, 0, i -> save("gold", i));
        content.addView(gold.view());

        note = new TextView(ctx);
        note.setTextSize(12);
        note.setTextColor(0xff9d93b5);
        note.setPadding(dp(10), dp(8), dp(10), dp(10));
        content.addView(note);

        scroll = new ScrollView(ctx);
        scroll.setFillViewport(false);
        scroll.addView(content, new FrameLayout.LayoutParams(-1, -2));
    }

    private File data() { return new File(ctx.getFilesDir(), "gow3data"); }
    private File state() { return new File(data(), "cheats.state"); }

    private void save(String key, int value) {
        Map<String, String> one = Collections.singletonMap(key, String.valueOf(value));
        if (!Gow3Settings.update(state(), one)) note.setText("Could not save the cheat.");
    }

    private static int value(Map<String, String> state, String key, int max) {
        try {
            String v = state.get(key);
            int i = v == null ? 0 : Integer.parseInt(v.trim());
            return i < 0 || i > max ? 0 : i;
        } catch (NumberFormatException e) {
            return 0;
        }
    }

    @Override public View content() { return scroll; }

    @Override public View firstFocusTarget() { return godmode.view(); }

    @Override public void refresh() {
        Map<String, String> s = Gow3Settings.read(state());
        godmode.setSelectedIndex(value(s, "godmode", 1));
        gold.setSelectedIndex(value(s, "gold", 1));
        onehit.setSelectedIndex(value(s, "onehit", 1));
        basara.setSelectedIndex(value(s, "basara", 2));
        drive.setSelectedIndex(value(s, "drive", 2));
        highjump.setSelectedIndex(value(s, "highjump", 5));
        boolean live = new File(data(), "cheats.state.on").isFile();
        godmode.setEnabled(live);
        gold.setEnabled(live);
        onehit.setEnabled(live);
        basara.setEnabled(live);
        drive.setEnabled(live);
        highjump.setEnabled(live);
        note.setText(live
            ? "Changes apply right away. Unlimited: the gauge stays full. Trigger: it drains as usual and fills on a kill "
              + "(BASARA) or a hit (Sengoku Drive). Single player only."
            : "The cheats could not be installed in this run (see the game log).");
    }

    private int dp(float n) { return Math.round(n * ctx.getResources().getDisplayMetrics().density); }
}
