package com.gow3.android.feature.settings

// SPDX-License-Identifier: GPL-2.0-or-later
// Based on gow3_android by zFitness (https://github.com/zFitness/gow3_android).
// bsr-android-hudpick: Settings > HUD, written by bsr_launcher.py (apply_ui) from bsr_hudpick.kt as HudPickCard_bsr.kt for
// every port that uses the shared launcher (Sengoku Basara, DMC4 SE, Seven Deadly Sins, Resident Evil Origins). Each item
// of the in-game performance panel (bsr_hud3.java) can be shown or hidden; the choice is gow3data/hud.state (key = 0|1,
// missing = shown), which the panel reads once a second, so it also changes while a game is running.

import com.gow3.android.core.settings.Gow3Settings
import com.gow3.android.data.Gow3Data
import com.gow3.android.ui.components.ActionButton
import com.gow3.android.ui.components.LauncherColors

import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.Checkbox
import androidx.compose.material3.CheckboxDefaults
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import java.io.File
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

/** The panel's items, in its order (the keys are bsr_hud3.java's SHOW_KEYS). */
private val HUD_ITEMS = listOf(
    "fps" to "FPS",
    "graph" to "Frame-time graph",
    "low" to "1% low FPS",
    "ft" to "Frame time (ms)",
    "gpu" to "GPU load and temperature",
    "cpu" to "CPU load and temperature",
    "bat" to "Battery level and temperature",
    "game" to "Game memory",
    "ram" to "RAM used / total",
    "pwr" to "Power draw (now)",
    "avg" to "Power draw (average, peak)",
    "eng" to "Energy used",
)

private fun hudStateFile(context: android.content.Context): File = File(Gow3Data.root(context), "hud.state")

@Composable
internal fun HudPickCard() {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    var shown by remember { mutableStateOf(HUD_ITEMS.associate { it.first to true }) }
    var message by remember { mutableStateOf<String?>(null) }

    LaunchedEffect(Unit) {
        val state = withContext(Dispatchers.IO) { Gow3Settings.read(hudStateFile(context)) }
        shown = HUD_ITEMS.associate { (key, _) -> key to (state[key]?.trim() != "0") }
    }

    fun save(updates: Map<String, Boolean>) {
        val before = shown
        shown = shown + updates
        scope.launch {
            val ok = withContext(Dispatchers.IO) {
                runCatching {
                    Gow3Settings.update(hudStateFile(context), updates.mapValues { if (it.value) "1" else "0" })
                }.getOrDefault(false)
            }
            if (ok) message = null else { shown = before; message = "Could not save the HUD choice." }
        }
    }

    Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
        Text("PERFORMANCE HUD", color = LauncherColors.textPrimary, fontSize = 14.sp, fontWeight = FontWeight.SemiBold)
        Text("Tick what the in-game performance panel shows. The panel itself is turned on and off in the in-game " +
            "menu. Changes apply within a second, also while playing.",
            color = LauncherColors.textMuted, fontSize = 11.sp, lineHeight = 15.sp)
        HUD_ITEMS.forEach { (key, label) ->
            val on = shown[key] ?: true
            Row(
                modifier = Modifier.fillMaxWidth().clickable { save(mapOf(key to !on)) }.padding(vertical = 2.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Checkbox(
                    checked = on,
                    onCheckedChange = { save(mapOf(key to it)) },
                    colors = CheckboxDefaults.colors(checkedColor = LauncherColors.crimson,
                        uncheckedColor = LauncherColors.textMuted, checkmarkColor = LauncherColors.textPrimary),
                )
                Text(label, color = if (on) LauncherColors.textPrimary else LauncherColors.textMuted, fontSize = 13.sp)
            }
        }
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.padding(top = 6.dp)) {
            ActionButton("SHOW ALL", primary = false, modifier = Modifier.weight(1f)) {
                save(HUD_ITEMS.associate { it.first to true })
            }
            ActionButton("FPS ONLY", primary = false, modifier = Modifier.weight(1f)) {
                save(HUD_ITEMS.associate { it.first to (it.first == "fps") })
            }
        }
        message?.let { Text(it, color = LauncherColors.textMuted, fontSize = 12.sp) }
    }
}
