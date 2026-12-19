package com.gow3.android.feature.mods

// SPDX-License-Identifier: GPL-2.0-or-later
// Based on gow3_android by zFitness (https://github.com/zFitness/gow3_android).
// bsr-android-cheats: the launcher's Cheat tab (CheatScreen_bsr.kt, written by bsr_launcher.py from bsr_cheats_tab.kt).
// The cheats are B4S-Android's (tools/bbprobe/make_cheats.py, PotatoRecomp/DeZer04, GPL-2.0-or-later; hooks by
// Q8Despair / krixsan, GPL-2.0-or-later), installed by the runtime (probe.c, bsr-android-cheats).
//   (installed at every start, all off; dmc.ini bsr_cheats=0 leaves them out)
//   gow3data/cheats.state       which are on: onehit=0|1, basara=0|1|2, drive=0|1|2 (1 Unlimited, 2 Trigger),
//                               highjump=0..5 (x1.5, x2, x3, x4, x5; ours, bsr-android-highjump3);
//                               godmode=0|1, gold=0|1 (ours after krixsan's sites, bsr-android-cheats2);
//                               the runtime reads it again every 300 ms, so the in-game menu changes it live
// Single player, offline only.

import com.gow3.android.core.settings.Gow3Settings
import com.gow3.android.data.Gow3Data
import com.gow3.android.ui.components.ActionButton
import com.gow3.android.ui.components.LauncherColors
import com.gow3.android.ui.components.ScreenColumn
import com.gow3.android.ui.components.SectionLabel

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import java.io.File
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

/** The cheats' state file the runtime watches (gow3data/cheats.state). */
internal object BsrCheats {
    const val MASTER_KEY = "bsr_cheats"
    val KEYS = listOf("onehit", "basara", "drive", "highjump", "godmode", "gold")
    /** bsr-android-highjump3: highjump=0..8 in cheats.state; the runtime's table (probe.c bsr_hj_mult). */
    val JUMP_LABELS = listOf("OFF", "x1.5", "x2", "x3", "x4", "x5")
    fun stateFile(context: android.content.Context): File = File(Gow3Data.root(context), "cheats.state")
}

@Composable
internal fun CheatScreen() {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    var modes by remember { mutableStateOf(mapOf("onehit" to 0, "basara" to 0, "drive" to 0, "highjump" to 0, "godmode" to 0, "gold" to 0)) }
    var busy by remember { mutableStateOf(true) }
    var message by remember { mutableStateOf<String?>(null) }

    LaunchedEffect(Unit) {
        withContext(Dispatchers.IO) {
            val state = Gow3Settings.read(BsrCheats.stateFile(context))
            modes = BsrCheats.KEYS.associateWith { k -> state[k]?.toIntOrNull()?.coerceIn(0, when (k) { "highjump" -> 5; "basara", "drive" -> 2; else -> 1 }) ?: 0 }
        }
        busy = false
    }

    fun saveMode(key: String, value: Int) {
        if (busy || modes[key] == value) return
        busy = true
        scope.launch {
            val ok = withContext(Dispatchers.IO) {
                runCatching { Gow3Settings.update(BsrCheats.stateFile(context), mapOf(key to value.toString())) }
                    .getOrDefault(false)
            }
            if (ok) { modes = modes + (key to value); message = null } else message = "Could not save the cheat."
            busy = false
        }
    }

    ScreenColumn {
        SectionLabel("CHEAT")
        Text("Single player only. Changes apply at once, also while playing (in-game menu, Cheat tab).",
            color = LauncherColors.textMuted, fontSize = 12.sp, lineHeight = 17.sp)
        CheatCard("God Mode", "Your character takes no damage and HP stays full (1P and 2P). Enemies and allies " +
            "are not affected.") {
            Choices(listOf("OFF", "ON"), modes["godmode"] ?: 0) { saveMode("godmode", it) }
        }
        CheatCard("1 Hit Kill", "Enemies fall to a single hit. Never your own side, and scripted enemies keep " +
            "their story HP floor.") {
            Choices(listOf("OFF", "ON"), modes["onehit"] ?: 0) { saveMode("onehit", it) }
        }
        CheatCard("BASARA gauge", "Unlimited: always full. Trigger: drains as usual and fills again on every kill.") {
            Choices(listOf("OFF", "Unlimited", "Trigger"), modes["basara"] ?: 0) { saveMode("basara", it) }
        }
        CheatCard("Sengoku Drive gauge", "Unlimited: always full and the Drive never ends. Trigger: fills when " +
            "you hit an enemy or get hit, outside a running Drive.") {
            Choices(listOf("OFF", "Unlimited", "Trigger"), modes["drive"] ?: 0) { saveMode("drive", it) }
        }
        CheatCard("High Jump (experimental)", "Jump speed x1.5 up to x5: the height grows with the square " +
            "(x2 about four times as high, x5 very high). A change applies from your next jump after landing or a new battle.") {
            Choices(BsrCheats.JUMP_LABELS, modes["highjump"] ?: 0, perRow = 3) { saveMode("highjump", it) }
        }
        CheatCard("Max Gold", "Gold becomes 9,999,999 each time you open the shop or the weapon forge.") {
            Choices(listOf("OFF", "ON"), modes["gold"] ?: 0) { saveMode("gold", it) }
        }
        message?.let { Text(it, color = LauncherColors.textMuted, fontSize = 12.sp) }
        Text("Cheats by B4S-Android (PotatoRecomp/DeZer04) and krixsan, GPL-2.0-or-later.",
            color = LauncherColors.textMuted, fontSize = 10.sp)
    }
}

@Composable
private fun CheatCard(title: String, description: String, content: @Composable () -> Unit) {
    Surface(color = LauncherColors.surface, shape = RoundedCornerShape(12.dp),
        border = BorderStroke(1.dp, LauncherColors.gold.copy(alpha = 0.35f))) {
        Column(Modifier.fillMaxWidth().padding(14.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
            Text(title, color = LauncherColors.textPrimary, fontSize = 14.sp, fontWeight = FontWeight.SemiBold)
            Text(description, color = LauncherColors.textMuted, fontSize = 11.sp, lineHeight = 15.sp)
            content()
        }
    }
}

@Composable
private fun Choices(labels: List<String>, selected: Int, perRow: Int = labels.size, onChoose: (Int) -> Unit) {
    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
        labels.withIndex().chunked(perRow).forEach { row ->
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                row.forEach { (i, label) ->
                    val on = i == selected
                    ActionButton(if (on) "● $label" else label, primary = on, modifier = Modifier.weight(1f)) {
                        onChoose(i)
                    }
                }
                repeat(perRow - row.size) { Spacer(Modifier.weight(1f)) } // the last row keeps the column widths
            }
        }
    }
}
