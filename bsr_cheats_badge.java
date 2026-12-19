// SPDX-License-Identifier: GPL-2.0-or-later
// Based on gow3_android by zFitness (https://github.com/zFitness/gow3_android).
// bsr-android-cheats: the cheats that are on, one per line in the top-right corner of the game screen
// ("1 HIT KILL  ON", "BASARA  UNLIMITED", ...). Written by bsr_launcher.py from bsr_cheats_badge.java as
// game/CheatBadgeOverlay_bsr.java. It reads gow3data/cheats.state twice a second and shows nothing when the cheats are
// not in this run (no gow3data/cheats.state.on) or none is on. Touches pass through to the game and the controls.
package com.gow3.android.game;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.RectF;
import android.graphics.Typeface;
import android.view.View;

import com.gow3.android.core.settings.Gow3Settings;

import java.io.File;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;

final class CheatBadgeOverlay extends View {
    private static final long TICK_MS = 500L;
    private static final String[] KEYS = { "onehit", "basara", "drive", "highjump", "godmode", "gold" };
    private static final String[] NAMES = { "1 HIT KILL", "BASARA", "SENGOKU DRIVE", "HIGH JUMP", "GOD MODE", "MAX GOLD" };
    private static final String[] JUMP_MODES = { "OFF", "x1.5", "x2", "x3", "x4", "x5" };
    private static final String[] MODES = { "OFF", "ON", "TRIGGER" };
    private static final String[] GAUGE_MODES = { "OFF", "UNLIMITED", "TRIGGER" };

    private final Paint pBg = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint pName = new Paint(Paint.ANTI_ALIAS_FLAG | Paint.SUBPIXEL_TEXT_FLAG);
    private final Paint pState = new Paint(Paint.ANTI_ALIAS_FLAG | Paint.SUBPIXEL_TEXT_FLAG);
    private final float textPx, padPx, lineH, gapPx, marginPx, cornerPx;
    private final RectF rect = new RectF();
    private final File stateFile, onMarker;
    private final List<String[]> lines = new ArrayList<>(); // {name, state}
    private String shown = "";

    private final Runnable tick = new Runnable() {
        @Override public void run() {
            if (!isAttachedToWindow()) return;
            reload();
            postDelayed(this, TICK_MS);
        }
    };

    CheatBadgeOverlay(Context context) {
        super(context);
        float density = context.getResources().getDisplayMetrics().density;
        textPx = 10f * density;
        padPx = 5f * density;
        lineH = textPx * 1.3f;
        gapPx = 8f * density;
        marginPx = 8f * density;
        cornerPx = 5f * density;
        pBg.setColor(Color.argb(95, 0, 0, 0));
        Typeface bold = Typeface.create(Typeface.MONOSPACE, Typeface.BOLD);
        float shadow = Math.max(1f, density * 1.2f);
        pName.setTypeface(bold);
        pName.setTextSize(textPx);
        pName.setColor(0xfff3effb);
        pName.setShadowLayer(shadow, 0, 0, Color.argb(220, 0, 0, 0));
        pState.setTypeface(bold);
        pState.setTextSize(textPx);
        pState.setTextAlign(Paint.Align.RIGHT);
        pState.setShadowLayer(shadow, 0, 0, Color.argb(220, 0, 0, 0));
        File data = new File(context.getFilesDir(), "gow3data");
        stateFile = new File(data, "cheats.state");
        onMarker = new File(data, "cheats.state.on");
        setElevation(density * 2f);
    }

    @Override protected void onAttachedToWindow() {
        super.onAttachedToWindow();
        removeCallbacks(tick);
        post(tick);
    }

    @Override protected void onDetachedFromWindow() {
        removeCallbacks(tick);
        super.onDetachedFromWindow();
    }

    private void reload() {
        boolean live = onMarker.isFile();
        List<String[]> now = new ArrayList<>();
        if (live) {
            Map<String, String> s = Gow3Settings.read(stateFile);
            for (int k = 0; k < KEYS.length; k++) {
                int v;
                try { v = Integer.parseInt(String.valueOf(s.get(KEYS[k])).trim()); } catch (NumberFormatException e) { v = 0; }
                if (v <= 0 || v > (k == 3 ? 5 : k == 1 || k == 2 ? 2 : 1)) continue;
                now.add(new String[] { NAMES[k], k == 3 ? JUMP_MODES[v] : k == 1 || k == 2 ? GAUGE_MODES[v] : MODES[v] });
            }
        }
        StringBuilder key = new StringBuilder();
        for (String[] l : now) key.append(l[0]).append('=').append(l[1]).append(';');
        if (key.toString().equals(shown)) return;
        shown = key.toString();
        lines.clear();
        lines.addAll(now);
        invalidate();
    }

    @Override protected void onDraw(Canvas c) {
        super.onDraw(c);
        if (lines.isEmpty() || getWidth() <= 0) return;
        float nameW = 0, stateW = 0;
        for (String[] l : lines) {
            nameW = Math.max(nameW, pName.measureText(l[0]));
            stateW = Math.max(stateW, pState.measureText(l[1]));
        }
        float w = padPx * 2 + nameW + gapPx + stateW, h = padPx * 2 + lineH * lines.size();
        float right = getWidth() - marginPx, top = marginPx;
        rect.set(right - w, top, right, top + h);
        c.drawRoundRect(rect, cornerPx, cornerPx, pBg);
        float y = top + padPx + lineH * 0.8f;
        for (String[] l : lines) {
            c.drawText(l[0], rect.left + padPx, y, pName);
            pState.setColor("TRIGGER".equals(l[1]) ? 0xffffd54f : 0xff7cff6b);
            c.drawText(l[1], rect.right - padPx, y, pState);
            y += lineH;
        }
    }
}
