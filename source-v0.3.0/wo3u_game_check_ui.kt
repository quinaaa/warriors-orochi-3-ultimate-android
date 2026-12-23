package com.gow3.android.data.session

// SPDX-License-Identifier: GPL-2.0-or-later
// Based on gow3_android by zFitness (https://github.com/zFitness/gow3_android).
// wo3u-gamecheck: the window that checks the picked game for damage (GameCheck.java) before it is used. Written by
// wo3u_launcher.py from wo3u_game_check_ui.kt as data/session/GameCheckUi.kt. The result also goes to
// gow3data/logs/game-check.log.

import com.gow3.android.data.Gow3Data

import android.app.Activity
import android.app.AlertDialog
import android.content.pm.ActivityInfo
import android.os.Handler
import android.os.Looper
import android.view.WindowManager
import android.widget.LinearLayout
import android.widget.ProgressBar
import android.widget.TextView
import java.io.File
import java.util.Locale
import java.util.concurrent.atomic.AtomicBoolean

internal object GameCheckUi {
    private const val LIST = "wo3u_files.txt"

    /** The known good list (absent in a build made without it). */
    fun list(activity: Activity): String? =
        try { activity.assets.open(LIST).use { it.readBytes().toString(Charsets.UTF_8) } } catch (_: Exception) { null }

    /**
     * Runs [work] with a progress window. Good (or skipped by the player): [use] gets one line about it. Damaged: the
     * player reads what is wrong and picks again ([again]) or uses it as it is. [failed] gets any other error.
     */
    fun run(
        activity: Activity,
        name: String,
        work: (AtomicBoolean, GameCheck.Progress) -> GameCheck.Report,
        use: (String) -> Unit,
        again: () -> Unit,
        failed: (Throwable) -> Unit,
    ) {
        val main = Handler(Looper.getMainLooper())
        val stop = AtomicBoolean(false)
        val bar = ProgressBar(activity, null, android.R.attr.progressBarStyleHorizontal).apply { max = 1000 }
        val status = TextView(activity).apply { textSize = 13f; text = name }
        val pad = (20 * activity.resources.displayMetrics.density).toInt()
        val panel = LinearLayout(activity).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(pad, pad / 2, pad, 0)
            addView(bar, LinearLayout.LayoutParams(-1, -2))
            addView(status, LinearLayout.LayoutParams(-1, -2))
        }
        val dialog = AlertDialog.Builder(activity)
            .setTitle("Checking the game for damage")
            .setView(panel)
            .setCancelable(false)
            .setNegativeButton("Skip") { _, _ -> stop.set(true) }
            .show()
        val turn = activity.requestedOrientation
        activity.requestedOrientation = ActivityInfo.SCREEN_ORIENTATION_LOCKED // a turn would end the window
        activity.window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        Thread({
            val began = System.nanoTime()
            var last = 0L
            var report: GameCheck.Report? = null
            var error: Throwable? = null
            try {
                report = work(stop) { done, total, what ->
                    val now = System.nanoTime()
                    if (now - last > 200_000_000L) {
                        last = now
                        val seconds = (now - began) / 1e9
                        val left = if (done > 0 && total > done) (seconds * (total - done) / done).toInt() else 0
                        main.post {
                            bar.progress = if (total > 0) (done * 1000 / total).toInt() else 0
                            status.text = String.format(Locale.ROOT, "%s\n%.2f / %.2f GB, about %d:%02d left",
                                what, done / 1073741824.0, total / 1073741824.0, left / 60, left % 60)
                        }
                    }
                }
            } catch (e: Throwable) {
                error = e
            }
            val seconds = (System.nanoTime() - began) / 1e9
            log(activity, name, report, error, seconds)
            main.post {
                activity.window.clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
                activity.requestedOrientation = turn
                try { dialog.dismiss() } catch (_: Exception) {}
                if (activity.isFinishing || activity.isDestroyed) return@post
                val r = report
                when {
                    r == null -> failed(error ?: Exception("no result"))
                    r.stopped -> use("Damage check skipped.")
                    r.problems.isEmpty() -> use("Damage check: OK. " + r.summary)
                    else -> AlertDialog.Builder(activity)
                        .setTitle("The game is damaged")
                        .setMessage(r.text() + "\nCopy it to the phone again (or dump it again) and pick it once more. " +
                            "A damaged game can crash, hang while loading or show wrong graphics.")
                        .setCancelable(false)
                        .setPositiveButton("Pick again") { _, _ -> again() }
                        .setNegativeButton("Use anyway") { _, _ -> use("Damage check: ${r.problems.size} problem(s), used anyway.") }
                        .show()
                }
            }
        }, "WO3U-game-check").start()
    }

    private fun log(activity: Activity, name: String, r: GameCheck.Report?, e: Throwable?, seconds: Double) {
        try {
            val file = File(Gow3Data.root(activity), "logs/game-check.log")
            file.parentFile?.mkdirs()
            if (file.length() > 65536) file.delete()
            file.appendText(buildString { // every check, newest last
                append("== ").append(java.text.SimpleDateFormat("yyyy-MM-dd HH:mm:ss", Locale.ROOT).format(java.util.Date())).append("  ").append(name).append('\n')
                append(String.format(Locale.ROOT, "%.1f s\n", seconds))
                when {
                    r == null -> append("error: ").append(e).append('\n')
                    r.stopped -> append("skipped\n")
                    r.problems.isEmpty() -> append("OK, checksums compared: ").append(r.verified).append('\n').append(r.summary).append('\n')
                    else -> r.problems.forEach { append("DAMAGED ").append(it).append('\n') }
                }
            })
        } catch (_: Exception) {
        }
    }
}
