// SPDX-License-Identifier: GPL-2.0-or-later
// Based on gow3_android by zFitness (https://github.com/zFitness/gow3_android).
// bsr-android-launcher-simple: Sengoku Basara's home profiles are the resolution alone. GoW3's
// profiles also needed six "Disable ..." effect patches Basara does not have, so Home showed
// "No compatible presets". Here a profile is one render_resolution; the resolution patch follows it
// (PatchCatalog.selected), the other patch choices (shadows, motion blur, DLC) stay as they are.
package com.gow3.android.data.model

import com.gow3.android.R
import com.gow3.android.data.PatchCatalog

internal data class MobilePreset(val resolution: String, val labelRes: Int) {
    val settings: Map<String, String> get() = mapOf("render_resolution" to resolution)
}

internal object MobilePresets {
    val all = listOf(
        MobilePreset("360p", R.string.param_option_360p),
        MobilePreset("480p", R.string.mobile_preset_480p),
        MobilePreset("540p", R.string.mobile_preset_light),
        MobilePreset("720p", R.string.mobile_preset_balanced),
    )

    fun available(catalog: PatchCatalog?): List<MobilePreset> {
        if (catalog == null) return emptyList()
        val params = LaunchParams.forCatalog(catalog).associateBy { it.key }
        return all.filter { preset ->
            preset.settings.all { (key, value) ->
                params[key]?.let { param -> param.enabled && param.options.any { it.value == value } } == true
            }
        }
    }

    fun updates(preset: MobilePreset, catalog: PatchCatalog, ini: Map<String, String>): Map<String, String> {
        require(preset in available(catalog))
        val selected = catalog.selected(ini + preset.settings)
        return preset.settings + mapOf(
            catalog.selectionKey to catalog.patches.filter { it.name in selected }.joinToString(";") { it.name },
            "restart_unconfirmed" to "0",
        )
    }

    fun matching(catalog: PatchCatalog?, ini: Map<String, String>): MobilePreset? {
        if (catalog == null) return null
        return available(catalog).firstOrNull { preset ->
            preset.settings.all { (key, value) -> ini[key] == value }
        }
    }
}
