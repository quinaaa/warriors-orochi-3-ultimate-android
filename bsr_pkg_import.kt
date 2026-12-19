package com.gow3.android.data.session

// bsr-android-pkg / bsr-android-pkgread: "Load PKG" on the first-run page. The player picks the game's
// .pkg (and, if wanted, its update .pkg) with the system file picker. The package is checked and then
// played straight from the .pkg files, as B4S-Android's "Baca langsung" mode does: nothing is unpacked.
//   - B4S's index of the packages (PkgIndex, "B4SPKIX1": keys, block tables, the merged game folder, the
//     update laid over the base game) goes to files/bsr_pkg/game.idx, the packages' paths to
//     files/bsr_pkg/sources (base first, then the update);
//   - the few files read by host path (eboot.bin, sce_module/, sce_sys/) are copied into
//     files/bsr_pkg/app0 (with the marker .bsr-pkg), and that small folder becomes the game folder;
//   - run-bionic.sh sees the marker and hands the index and the paths to the runtime, where
//     B4S's native reader (pkgfs.c) serves /app0 from the packages.
// The packages stay where the player keeps them and must not be moved or deleted (pick them again then).
// Only fake-signed packages (fPKG) of Sengoku Basara 4 Sumeragi (CUSA01159) open.
// The package reader and index writer (io.github.dezer04.b4s.pkg) are B4S-Android's
// (PotatoRecomp/DeZer04, GPL-2.0-or-later), copied unchanged by bsr_launcher.py.

import com.gow3.android.core.settings.GamePrefs

import android.Manifest
import android.app.Activity
import android.app.AlertDialog
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.os.Environment
import android.os.Handler
import android.os.Looper
import android.provider.DocumentsContract
import android.provider.MediaStore
import android.provider.OpenableColumns
import android.view.WindowManager
import android.widget.LinearLayout
import android.widget.ProgressBar
import android.widget.TextView
import io.github.dezer04.b4s.pkg.OverlayFs
import io.github.dezer04.b4s.pkg.PkgException
import io.github.dezer04.b4s.pkg.PkgFileSystem
import io.github.dezer04.b4s.pkg.PkgFs
import io.github.dezer04.b4s.pkg.PkgIndex
import io.github.dezer04.b4s.pkg.PkgInfo
import io.github.dezer04.b4s.pkg.PkgNode
import java.io.File
import java.io.FileOutputStream

internal class PkgImport(private val activity: Activity) {
    companion object {
        // MainActivity.onActivityResult asks every consumer in turn: these codes must be unique
        // (GameFolderManager's list: 1001..1007 are taken).
        const val REQUEST_PKG_GAME = 1010
        const val REQUEST_PKG_UPDATE = 1011
        const val REQUEST_PKG_STORAGE = 1012
        const val REQUEST_PKG_DLC = 1013
        const val TITLE_ID = "CUSA01159"
        /** The version the port is made for: the patches, widescreen, resolutions and the recomp module. */
        const val APP_VER = "01.02"
        /** "folder" or "pkg": which way the first-run page shows (GamePrefs' file). */
        const val KEY_SOURCE_MODE = "bsr_source_mode"
        private const val PREFS = "bsr_pkg"
        private const val KEY_BASE = "base"
        private const val KEY_UPDATE = "update"
        /** What the small game folder gets from the packages: the files the launcher and the loader read by path. */
        private val SMALL = listOf("eboot.bin", "sce_module", "sce_sys")
    }

    private enum class Kind { GAME, UPDATE, DLC }

    private val prefs = GamePrefs(activity)
    private val chosen = activity.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
    private val main = Handler(Looper.getMainLooper())
    private var pendingKind: Kind? = null
    @Volatile private var running = false

    /** files/bsr_pkg: the index, the packages' paths and the small game folder. */
    private fun root(): File = File(activity.filesDir, "bsr_pkg")
    private fun app0(): File = File(root(), "app0")

    fun chooseGamePkg() = choose(Kind.GAME)

    fun chooseUpdatePkg() = choose(Kind.UPDATE)

    /** Add-ons (DLC .pkg, several at once): unpacked (they are small) into addcont/ next to the game folder. */
    fun chooseDlcPkg() = choose(Kind.DLC)

    private fun choose(kind: Kind) {
        if (running) return
        if (kind == Kind.UPDATE && chosen.getString(KEY_BASE, null) == null) {
            message("Load the game first", "Update PKG works with a game loaded from its .pkg (Game PKG). For a game folder, choose the update folder instead.")
            return
        }
        if (kind == Kind.DLC && prefs.gameDir() == null) {
            message("Load the game first", "Pick the game (.pkg or folder) before its add-ons.")
            return
        }
        if (activity.checkSelfPermission(Manifest.permission.READ_EXTERNAL_STORAGE) != PackageManager.PERMISSION_GRANTED) {
            pendingKind = kind
            activity.requestPermissions(
                arrayOf(Manifest.permission.READ_EXTERNAL_STORAGE, Manifest.permission.WRITE_EXTERNAL_STORAGE),
                REQUEST_PKG_STORAGE,
            )
            return
        }
        openPicker(kind)
    }

    private fun openPicker(kind: Kind) {
        val intent = Intent(Intent.ACTION_OPEN_DOCUMENT)
            .addCategory(Intent.CATEGORY_OPENABLE)
            .setType("*/*")
        if (kind == Kind.DLC) intent.putExtra(Intent.EXTRA_ALLOW_MULTIPLE, true)
        try {
            activity.startActivityForResult(intent, when (kind) {
                Kind.GAME -> REQUEST_PKG_GAME
                Kind.UPDATE -> REQUEST_PKG_UPDATE
                Kind.DLC -> REQUEST_PKG_DLC
            })
        } catch (e: Exception) {
            message("No file picker", e.toString())
        }
    }

    fun onPermissionResult(requestCode: Int, grantResults: IntArray): Boolean {
        if (requestCode != REQUEST_PKG_STORAGE) return false
        val kind = pendingKind
        pendingKind = null
        if (grantResults.isNotEmpty() && grantResults[0] == PackageManager.PERMISSION_GRANTED) {
            openPicker(kind ?: Kind.GAME)
        } else {
            message("Storage permission", "The game is read from the .pkg in your storage while you play: allow storage access to use a .pkg.")
        }
        return true
    }

    fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?): Boolean {
        val kind = when (requestCode) {
            REQUEST_PKG_GAME -> Kind.GAME
            REQUEST_PKG_UPDATE -> Kind.UPDATE
            REQUEST_PKG_DLC -> Kind.DLC
            else -> return false
        }
        if (resultCode != Activity.RESULT_OK || data == null) {
            if (kind == Kind.UPDATE) requireUpdateIfMissing() // bsr-android-pkgupdate: cancelling does not skip it
            return true
        }
        if (kind == Kind.DLC) {
            val uris = mutableListOf<Uri>()
            val clip = data.clipData
            if (clip != null) for (i in 0 until clip.itemCount) clip.getItemAt(i).uri?.let { uris.add(it) }
            else data.data?.let { uris.add(it) }
            if (uris.isNotEmpty()) unpackDlc(uris)
            return true
        }
        val uri = data.data ?: return true
        val file = pathOf(uri)
        if (file == null) {
            message(
                "Can't find this file",
                "Android didn't tell where ${displayName(uri)} is. Pick the .pkg again through your phone's own storage " +
                    "(the menu ☰ › the phone's name, then the folder), not through Recent or Downloads. " +
                    "A .pkg on an SD card or USB drive works too.",
                if (kind == Kind.UPDATE) ({ requireUpdateIfMissing() }) else null,
            )
            return true
        }
        prepare(kind, file)
        return true
    }

    /** Checks the picked package, then writes the index and the small game folder. */
    private fun prepare(kind: Kind, picked: File) {
        running = true
        val status = TextView(activity).apply {
            textSize = 13f
            text = "Checking ${picked.name}…"
        }
        val bar = ProgressBar(activity, null, android.R.attr.progressBarStyleHorizontal).apply { isIndeterminate = true }
        val pad = (20 * activity.resources.displayMetrics.density).toInt()
        val panel = LinearLayout(activity).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(pad, pad / 2, pad, 0)
            addView(bar, LinearLayout.LayoutParams(-1, -2))
            addView(status, LinearLayout.LayoutParams(-1, -2))
        }
        val dialog = AlertDialog.Builder(activity)
            .setTitle(if (kind == Kind.GAME) "Loading the game .pkg" else "Loading the update .pkg")
            .setView(panel)
            .setCancelable(false)
            .show()
        activity.window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        fun step(text: String) = main.post { status.text = text }
        Thread({
            var base: PkgFileSystem? = null
            var update: PkgFileSystem? = null
            var result: String? = null
            var missingUpdate = false
            var error: Throwable? = null
            try {
                val basePath = if (kind == Kind.GAME) picked.path else chosen.getString(KEY_BASE, null)!!
                var updatePath = if (kind == Kind.UPDATE) picked.path else chosen.getString(KEY_UPDATE, null)
                base = PkgFileSystem.open(File(basePath))
                problemOf(Kind.GAME, base.info())?.let { throw PkgException(PkgException.Kind.UNSUPPORTED, it) }
                if (updatePath != null && !File(updatePath).isFile) updatePath = null // the update the player had moved away
                if (updatePath != null) {
                    update = PkgFileSystem.open(File(updatePath))
                    problemOf(Kind.UPDATE, update.info())?.let { throw PkgException(PkgException.Kind.UNSUPPORTED, it) }
                }
                val game: PkgFs = if (update != null) OverlayFs(base, update, false) else base
                val dir = root()
                dir.mkdirs()
                step("Writing the index of the game's files…")
                val summary = PkgIndex.write(game, listOfNotNull(base, update), File(dir, "game.idx"))
                step("Copying eboot.bin, sce_module and sce_sys…")
                val app0 = app0()
                app0.deleteRecursively()
                app0.mkdirs()
                var copied = 0L
                for (name in SMALL) {
                    val node = game.stat(name) ?: if (name == "eboot.bin") {
                        throw PkgException(PkgException.Kind.CORRUPT, "eboot.bin is missing in the package")
                    } else continue
                    copied += copyOut(game, node, File(app0, name))
                }
                File(dir, "sources").writeText(listOfNotNull(basePath, updatePath).joinToString(","))
                File(app0, ".bsr-pkg").writeText(
                    "Sengoku Basara 4 Sumeragi read from the .pkg files (bsr-android-pkgread)\n" +
                        "base=$basePath\nupdate=${updatePath ?: ""}\n"
                )
                chosen.edit().putString(KEY_BASE, basePath).putString(KEY_UPDATE, updatePath).apply()
                val info = (update ?: base).info()
                missingUpdate = info.appVersion != APP_VER
                result = String.format(
                    java.util.Locale.ROOT,
                    "%s  v%s\n%s%s\n\nThe game is read straight from the .pkg while you play (nothing unpacked; %.1f MB copied). " +
                        "Keep the .pkg file%s where %s: if you move or delete %s, pick %s again.\n\n%s",
                    info.titleId, info.appVersion ?: "?", basePath,
                    if (updatePath != null) "\n$updatePath" else "\n(no update)",
                    copied / 1048576.0,
                    if (updatePath != null) "s" else "", if (updatePath != null) "they are" else "it is",
                    if (updatePath != null) "them" else "it", if (updatePath != null) "them" else "it",
                    summary,
                )
            } catch (e: Throwable) {
                error = e
            } finally {
                try { update?.close() } catch (_: Exception) {}
                try { base?.close() } catch (_: Exception) {}
            }
            main.post {
                running = false
                activity.window.clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
                try { dialog.dismiss() } catch (_: Exception) {}
                val e = error
                if (e == null) {
                    // A fresh start reads the game again whenever a game was set before (Settings, or the update after the
                    // game on the first-run page); the very first pick stays on the first-run page for the update.
                    val sameDir = prefs.gameDir() != null
                    prefs.setGameDir(app0().path)
                    prefs.clearUpdateDir() // the update is inside the index
                    // When the update is added the game folder's path stays the same, so the launcher kept the game's
                    // old identity (v01.00: no resolution patches, only "native"); a fresh start reads it again.
                    if (missingUpdate) requireUpdate()
                    else message("Ready", result ?: "", if (sameDir) ({ activity.recreate() }) else null)
                } else {
                    message("This .pkg can't be used", reason(e), if (kind == Kind.UPDATE) ({ requireUpdateIfMissing() }) else null)
                }
            }
        }, "BSR-pkg-read").start()
    }

    /**
     * bsr-android-pkgupdate: the base game alone (v01.00) is not enough. The update's .pkg is required: this dialog
     * cannot be closed, it comes back when the picker is cancelled or the file is refused, and at every launcher
     * start until the update is in (requireUpdateIfMissing): the launcher is not usable before.
     */
    private var updateDialog: AlertDialog? = null

    private fun requireUpdate() {
        if (updateDialog?.isShowing == true || running) return
        updateDialog = AlertDialog.Builder(activity)
            .setTitle("Update v$APP_VER required")
            .setMessage(
                "The game's .pkg is loaded, but it is the base game (v01.00).\n\n" +
                    "Sengoku Basara 4 Sumeragi needs update v$APP_VER: the resolutions, widescreen, cheats and the native code " +
                    "are made for v$APP_VER. The launcher opens once the update is in.\n\n" +
                    "Pick the update's .pkg (v$APP_VER, fake-signed)."
            )
            .setCancelable(false)
            .setPositiveButton("Pick Update PKG") { _, _ ->
                updateDialog = null
                openPicker(Kind.UPDATE)
            }
            .show()
    }

    /** True while the game comes from a base .pkg (v01.00) without its update. */
    private fun updateMissing(): Boolean {
        val app0 = app0()
        return prefs.gameDir() == app0.path && File(app0, ".bsr-pkg").isFile && chosen.getString(KEY_BASE, null) != null &&
            chosen.getString(KEY_UPDATE, null).let { it == null || !File(it).isFile }
    }

    /** MainActivity calls this at start: a base .pkg without its update blocks the launcher until the update is picked. */
    fun requireUpdateIfMissing() {
        main.post { if (updateMissing()) requireUpdate() }
    }

    /** Unpacks add-on packages into addcont/<content id>/ next to the game folder (the runtime's GOW3_ADDCONT_DIR). */
    private fun unpackDlc(uris: List<Uri>) {
        val game = prefs.gameDir() ?: return
        val addcont = File(File(game).parentFile ?: return, "addcont")
        running = true
        val cancel = java.util.concurrent.atomic.AtomicBoolean(false)
        val bar = ProgressBar(activity, null, android.R.attr.progressBarStyleHorizontal).apply { max = 1000 }
        val status = TextView(activity).apply { textSize = 12f; text = "Checking…" }
        val pad = (20 * activity.resources.displayMetrics.density).toInt()
        val panel = LinearLayout(activity).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(pad, pad / 2, pad, 0)
            addView(bar, LinearLayout.LayoutParams(-1, -2))
            addView(status, LinearLayout.LayoutParams(-1, -2))
        }
        val dialog = AlertDialog.Builder(activity)
            .setTitle("Adding DLC")
            .setView(panel)
            .setCancelable(false)
            .setNegativeButton("Stop") { _, _ -> cancel.set(true) }
            .show()
        activity.window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        Thread({
            val done = mutableListOf<String>()
            val failed = mutableListOf<String>()
            for ((i, uri) in uris.withIndex()) {
                if (cancel.get()) break
                val name = displayName(uri)
                var pfd: android.os.ParcelFileDescriptor? = null
                var fs: PkgFileSystem? = null
                try {
                    pfd = activity.contentResolver.openFileDescriptor(uri, "r") ?: throw PkgException(PkgException.Kind.IO, "cannot open $name")
                    fs = PkgFileSystem.open(java.io.FileInputStream(pfd.fileDescriptor).channel, name, PkgFileSystem.DEFAULT_CACHE_BLOCKS)
                    val info = fs.info()
                    problemOf(Kind.DLC, info)?.let { throw PkgException(PkgException.Kind.UNSUPPORTED, it) }
                    val dir = File(addcont, info.contentId)
                    val options = io.github.dezer04.b4s.pkg.PkgExtractor.Options().apply { resume = true }
                    io.github.dezer04.b4s.pkg.PkgExtractor.extract(fs, dir, { got, total, _ ->
                        main.post {
                            bar.progress = if (total > 0) (got * 1000 / total).toInt() else 0
                            status.text = String.format(java.util.Locale.ROOT, "%d / %d  %s\n%.1f / %.1f MB",
                                i + 1, uris.size, info.title ?: name, got / 1048576.0, total / 1048576.0)
                        }
                    }, cancel, options)
                    done.add("${info.title ?: name} (${info.contentId})")
                } catch (e: Throwable) {
                    if (!(e is PkgException && e.kind == PkgException.Kind.CANCELLED)) failed.add("$name: ${reason(e)}")
                } finally {
                    try { fs?.close() } catch (_: Exception) {}
                    try { pfd?.close() } catch (_: Exception) {}
                }
            }
            main.post {
                running = false
                activity.window.clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
                try { dialog.dismiss() } catch (_: Exception) {}
                val text = buildString {
                    if (done.isNotEmpty()) append("Added to ${addcont.path}:\n").append(done.joinToString("\n")).append("\n\nThe game finds them at the next start.")
                    if (failed.isNotEmpty()) append(if (isEmpty()) "" else "\n\n").append("Not added:\n").append(failed.joinToString("\n"))
                    if (isEmpty()) append("Stopped: pick the same .pkg again to carry on.")
                }
                message(if (failed.isEmpty() && done.isNotEmpty()) "DLC added" else "DLC", text)
            }
        }, "BSR-pkg-dlc").start()
    }

    /** A file or a folder of the merged game to disk; returns the bytes written. */
    private fun copyOut(game: PkgFs, node: PkgNode, out: File): Long {
        if (node.isDirectory) {
            out.mkdirs()
            var total = 0L
            for (child in node.children()) total += copyOut(game, child, File(out, child.name()))
            return total
        }
        out.parentFile?.mkdirs()
        game.openStream(node).use { input -> FileOutputStream(out).use { input.copyTo(it, 1 shl 20) } }
        return node.size()
    }

    private fun problemOf(kind: Kind, info: PkgInfo): String? {
        if (info.titleId != TITLE_ID) {
            return "This is another game: ${info.titleId} (${info.title}). Sengoku Basara 4 Sumeragi (Japan, $TITLE_ID) is needed."
        }
        return when (kind) {
            Kind.GAME -> if (info.isGame()) null else if (info.isPatch()) {
                "This is an update (${info.appVersion}). Use it with \"Update PKG\"; pick the base game's .pkg here."
            } else {
                "This is not the base game's package (category ${info.category})."
            }
            Kind.UPDATE -> if (info.isPatch()) {
                if (info.appVersion == APP_VER) null
                else "This is update v${info.appVersion}. Update v$APP_VER is needed: the port's patches and native code are made for v$APP_VER."
            } else if (info.isGame()) {
                "This is the base game, not an update. Pick it with \"Game PKG\"."
            } else {
                "This is not an update package (category ${info.category})."
            }
            Kind.DLC -> if (info.isAddon()) null else "This is not an add-on (DLC) package (category ${info.category})."
        }
    }

    private fun reason(e: Throwable): String {
        if (e !is PkgException) return e.message ?: e.toString()
        return when (e.kind) {
            PkgException.Kind.NOT_PKG -> "This is not a PS4 .pkg file."
            PkgException.Kind.NOT_FAKE -> "This .pkg is encrypted (a retail/PSN package) and can't be read. Use a fake-signed package (fPKG) made from your own dump, or the unpacked game folder."
            PkgException.Kind.CORRUPT -> "The file is damaged or not completely downloaded/copied." + (e.message?.let { " ($it)" } ?: "")
            PkgException.Kind.UNSUPPORTED -> e.message ?: "This package is not supported."
            else -> e.message ?: e.kind.name
        }
    }

    /**
     * The picked document's path in the phone's storage: the runtime reads the package by path while the
     * game runs (a picker grant does not reach the game process). Null if Android does not say.
     */
    private fun pathOf(uri: Uri): File? {
        val candidates = mutableListOf<File>()
        try {
            if (uri.scheme == "file") uri.path?.let { candidates.add(File(it)) }
            if (DocumentsContract.isDocumentUri(activity, uri)) {
                val id = DocumentsContract.getDocumentId(uri)
                when {
                    id.startsWith("raw:") -> candidates.add(File(id.removePrefix("raw:")))
                    uri.authority == "com.android.externalstorage.documents" -> {
                        val colon = id.indexOf(':')
                        val volume = if (colon < 0) id else id.substring(0, colon)
                        val rest = if (colon < 0) "" else id.substring(colon + 1)
                        val base = if ("primary".equals(volume, ignoreCase = true)) Environment.getExternalStorageDirectory()
                        else File("/storage/$volume")
                        candidates.add(File(base, rest))
                    }
                    else -> {
                        // Downloads and media providers: "msf:123", "document:123", "video:123" or a plain number.
                        val number = id.substringAfterLast(':').toLongOrNull()
                        if (number != null) dataColumn(MediaStore.Files.getContentUri("external"), number)?.let { candidates.add(File(it)) }
                    }
                }
            }
            dataColumn(uri, null)?.let { candidates.add(File(it)) }
        } catch (_: Exception) {
        }
        val size = sizeOf(uri)
        return candidates.firstOrNull { it.isFile && it.canRead() && (size <= 0 || it.length() == size) }
    }

    @Suppress("DEPRECATION")
    private fun dataColumn(uri: Uri, id: Long?): String? = try {
        activity.contentResolver.query(
            uri, arrayOf(MediaStore.MediaColumns.DATA),
            if (id != null) "${MediaStore.MediaColumns._ID}=?" else null,
            if (id != null) arrayOf(id.toString()) else null, null,
        )?.use { c -> if (c.moveToFirst()) c.getString(0) else null }
    } catch (_: Exception) {
        null
    }

    private fun sizeOf(uri: Uri): Long = try {
        activity.contentResolver.query(uri, arrayOf(OpenableColumns.SIZE), null, null, null)?.use { c ->
            if (c.moveToFirst() && !c.isNull(0)) c.getLong(0) else -1L
        } ?: -1L
    } catch (_: Exception) {
        -1L
    }

    private fun displayName(uri: Uri): String {
        try {
            activity.contentResolver.query(uri, arrayOf(OpenableColumns.DISPLAY_NAME), null, null, null)?.use { c ->
                if (c.moveToFirst()) {
                    val n = c.getString(0)
                    if (!n.isNullOrEmpty()) return n
                }
            }
        } catch (_: Exception) {
        }
        return uri.lastPathSegment ?: "game.pkg"
    }

    private fun message(title: String, text: String, then: (() -> Unit)? = null) {
        AlertDialog.Builder(activity)
            .setTitle(title)
            .setMessage(text)
            .setCancelable(then == null)
            .setPositiveButton(android.R.string.ok) { _, _ -> then?.invoke() }
            .show()
    }
}
