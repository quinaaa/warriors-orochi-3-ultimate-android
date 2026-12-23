package com.gow3.android.game.drawer;

// SPDX-License-Identifier: GPL-2.0-or-later
// Based on gow3_android by zFitness (https://github.com/zFitness/gow3_android).
// wo3u-cheats: the in-game menu's Cheat tab for WARRIORS OROCHI 3 Ultimate (CheatPane_wo3u.java, written by
// wo3u_launcher.py from wo3u_cheats_pane.java, after DMC4 SE's dmc4_cheats_pane.java). It writes gow3data/cheats.state,
// which the runtime reads again every 300 ms (probe.c, wo3u_cheats_patch.py), so a change is live. The runtime installs
// the cheats at every start and leaves gow3data/cheats.state.on when it did.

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
    private static final String[] KEYS = { "onehit", "health", "musou", "team" };
    private static final int[] NAMES = { R.string.wo3u_cheat_onehit, R.string.wo3u_cheat_health,
        R.string.wo3u_cheat_musou, R.string.wo3u_cheat_team };

    private final Context ctx;
    private final ScrollView scroll;
    private final DrawerOptionsRow[] rows = new DrawerOptionsRow[KEYS.length];
    private final TextView note;

    CheatPane(Context ctx) {
        this.ctx = ctx;
        LinearLayout content = new LinearLayout(ctx);
        content.setOrientation(LinearLayout.VERTICAL);
        content.setPadding(dp(14), dp(10), dp(14), dp(16));
        for (int k = 0; k < KEYS.length; k++) {
            final String key = KEYS[k];
            rows[k] = new DrawerOptionsRow(ctx, NAMES[k], ON_OFF, 0, i -> save(key, i));
            content.addView(rows[k].view());
        }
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

    private static int value(Map<String, String> state, String key) {
        try {
            String v = state.get(key);
            int i = v == null ? 0 : Integer.parseInt(v.trim());
            return i == 1 ? 1 : 0;
        } catch (NumberFormatException e) {
            return 0;
        }
    }

    @Override public View content() { return scroll; }

    @Override public View firstFocusTarget() { return rows[0].view(); }

    @Override public void refresh() {
        Map<String, String> s = Gow3Settings.read(state());
        boolean live = new File(data(), "cheats.state.on").isFile();
        for (int k = 0; k < KEYS.length; k++) {
            rows[k].setSelectedIndex(value(s, KEYS[k]));
            rows[k].setEnabled(live);
        }
        note.setText(live
            ? "Changes apply right away. 1 Hit Kill never touches you or your allies; the others are for the player only. Single player only."
            : "The cheats could not be installed in this run (see the game log).");
    }

    private int dp(float n) { return Math.round(n * ctx.getResources().getDisplayMetrics().density); }
}
