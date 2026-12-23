package com.gow3.android.feature.mods

// SPDX-License-Identifier: GPL-2.0-or-later
// Based on gow3_android by zFitness (https://github.com/zFitness/gow3_android).
// wo3u-cheats: the launcher's Cheat tab for WARRIORS OROCHI 3 Ultimate (CheatScreen_wo3u.kt, written by wo3u_launcher.py
// from wo3u_cheats_tab.kt), after DMC4 SE's and RE Origins' (dmc4_cheats_tab.kt, reo_cheats_tab.kt). The cheat was found
// on the desktop build from the player's own dump (wo3u_cheats_patch.py); the runtime installs it at every start, off.
//   gow3data/cheats.state       onehit, health, musou, team = 0|1; read again every 300 ms, so the in-game menu changes it live.
//                               dmc.ini wo3u_cheats=0 leaves the cheats out.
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
internal object Wo3uCheats {
    val KEYS = listOf("onehit", "health", "musou", "team")
    fun stateFile(context: android.content.Context): File = File(Gow3Data.root(context), "cheats.state")
}

@Composable
internal fun CheatScreen() {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    var modes by remember { mutableStateOf(Wo3uCheats.KEYS.associateWith { 0 }) }
    var busy by remember { mutableStateOf(true) }
    var message by remember { mutableStateOf<String?>(null) }

    LaunchedEffect(Unit) {
        withContext(Dispatchers.IO) {
            val state = Gow3Settings.read(Wo3uCheats.stateFile(context))
            modes = Wo3uCheats.KEYS.associateWith { k -> state[k]?.toIntOrNull()?.coerceIn(0, 1) ?: 0 }
        }
        busy = false
    }

    fun saveMode(key: String, value: Int) {
        if (busy || modes[key] == value) return
        busy = true
        scope.launch {
            val ok = withContext(Dispatchers.IO) {
                runCatching { Gow3Settings.update(Wo3uCheats.stateFile(context), mapOf(key to value.toString())) }
                    .getOrDefault(false)
            }
            if (ok) { modes = modes + (key to value); message = null } else message = "Could not save the cheat."
            busy = false
        }
    }

    ScreenColumn {
        SectionLabel("CHEAT")
        Text("For WARRIORS OROCHI 3 Ultimate 1.02. Single player only. Changes apply at once, also while playing " +
            "(in-game menu, Cheat tab).", color = LauncherColors.textMuted, fontSize = 12.sp, lineHeight = 17.sp)
        CheatCard("1 Hit Kill", "Every hit takes an enemy's HP to zero, soldiers and officers alike (also hits by " +
            "your allies). You and your allies are never touched; units the story keeps alive stay at 1 HP.") {
            Choices(listOf("OFF", "ON"), modes["onehit"] ?: 0) { saveMode("onehit", it) }
        }
        CheatCard("Infinite Health", "Your character loses no HP and is kept at full health. Allies and enemies are not changed.") {
            Choices(listOf("OFF", "ON"), modes["health"] ?: 0) { saveMode("health", it) }
        }
        CheatCard("Infinite Musou", "Your character's musou gauge stays full.") {
            Choices(listOf("OFF", "ON"), modes["musou"] ?: 0) { saveMode("musou", it) }
        }
        CheatCard("Full Team Gauge", "The team's shared gauge stays full, 100 for each character that can still fight.") {
            Choices(listOf("OFF", "ON"), modes["team"] ?: 0) { saveMode("team", it) }
        }
        message?.let { Text(it, color = LauncherColors.textMuted, fontSize = 12.sp) }
        Text("The switches after Sengoku Basara's (B4S-Android, GPL-2.0-or-later).", color = LauncherColors.textMuted,
            fontSize = 10.sp)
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
