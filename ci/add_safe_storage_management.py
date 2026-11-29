#!/usr/bin/env python3
"""Add safe cache/storage reporting and bounded cache cleanup."""
from pathlib import Path
import os

root = Path(os.environ["PROJECT_DIR"])
main = root / "app/src/main/java/de/saitenwerk/app/MainActivity.kt"
storage = root / "app/src/main/java/de/saitenwerk/app/AppStorageManager.kt"
s = main.read_text(encoding="utf-8")

storage_source = r'''package de.saitenwerk.app

import android.content.Context
import java.io.File

data class CacheClearResult(
    val bytesBefore: Long,
    val bytesAfter: Long,
    val deletedFiles: Int
)

object AppStorageManager {
    private const val AUTO_CACHE_LIMIT_BYTES = 128L * 1024L * 1024L

    private fun cacheDirectories(context: Context): List<File> =
        listOfNotNull(context.cacheDir, context.externalCacheDir).distinctBy { it.absolutePath }

    private fun directoryBytes(directory: File?): Long {
        if (directory == null || !directory.exists()) return 0L
        return runCatching {
            directory.walkTopDown().filter { it.isFile }.sumOf { it.length() }
        }.getOrDefault(0L)
    }

    fun cacheBytes(context: Context): Long =
        cacheDirectories(context).sumOf { directoryBytes(it) }

    fun persistentDataBytes(context: Context): Long {
        val databaseDirectory = context.getDatabasePath("saitenwerk_songbook_user.db").parentFile
        val sharedPreferencesDirectory = File(context.applicationInfo.dataDir, "shared_prefs")
        val persistentDirectories = listOfNotNull(
            context.filesDir,
            context.noBackupFilesDir,
            databaseDirectory,
            sharedPreferencesDirectory
        ).distinctBy { it.absolutePath }
        return persistentDirectories.sumOf { directoryBytes(it) }
    }

    fun clearCache(context: Context): CacheClearResult {
        val before = cacheBytes(context)
        var deleted = 0
        cacheDirectories(context).forEach { directory ->
            directory.listFiles()?.forEach { child ->
                val count = if (child.isDirectory) {
                    runCatching { child.walkTopDown().count { it.isFile } }.getOrDefault(0)
                } else 1
                if (runCatching { child.deleteRecursively() }.getOrDefault(false)) deleted += count
            }
        }
        return CacheClearResult(before, cacheBytes(context), deleted)
    }

    fun trimCacheIfNeeded(context: Context) {
        Thread({
            if (cacheBytes(context) > AUTO_CACHE_LIMIT_BYTES) clearCache(context.applicationContext)
        }, "SaitenWerk-Cachepflege").apply { isDaemon = true; start() }
    }

    fun formatBytes(bytes: Long): String {
        if (bytes < 1024L) return "$bytes B"
        val units = arrayOf("KB", "MB", "GB", "TB")
        var value = bytes.toDouble()
        var unit = -1
        do {
            value /= 1024.0
            unit++
        } while (value >= 1024.0 && unit < units.lastIndex)
        return String.format(java.util.Locale.GERMANY, "%.1f %s", value, units[unit])
    }
}
'''
if storage.exists():
    existing = storage.read_text(encoding="utf-8")
    if existing != storage_source:
        raise SystemExit("FEHLER: AppStorageManager.kt existiert bereits mit abweichendem Inhalt; keine automatische Überschreibung.")
else:
    storage.parent.mkdir(parents=True, exist_ok=True)
    storage.write_text(storage_source, encoding="utf-8")

startup = "        appUpdateManager = AppUpdateManager(this)"
startup_new = startup + """
        // Begrenzte automatische Cachepflege: nur entbehrliche Cache-Verzeichnisse,
        // niemals Datenbank, Einstellungen, Songbook-Dateien oder Update-Downloads.
        AppStorageManager.trimCacheIfNeeded(this)"""
if "AppStorageManager.trimCacheIfNeeded(this)" not in s:
    if s.count(startup) != 1:
        raise SystemExit("FEHLER: onCreate-Anker für Cachepflege nicht eindeutig.")
    s = s.replace(startup, startup_new, 1)

settings_anchor = '        val aboutText = "Saitenwerk ist mehr als nur eine Gitarren-App'
settings_block = r'''        section("Speicher & Cache","Zeigt den belegten App-Datenspeicher und den löschbaren Cache. Die Bereinigung entfernt ausschließlich Cache-Dateien; Songs, PDFs, Einstellungen und Lernfortschritte bleiben erhalten.","Speicher anzeigen") {
            fun showStorageDialog(resultMessage: String? = null) {
                val cacheSize = AppStorageManager.formatBytes(AppStorageManager.cacheBytes(a))
                val dataSize = AppStorageManager.formatBytes(AppStorageManager.persistentDataBytes(a))
                val message = buildString {
                    append("Löschbarer Cache: ").append(cacheSize)
                    append("\nDauerhafte App-Daten: ").append(dataSize)
                    append("\n\nDauerhafte Daten umfassen unter anderem Songdatenbank, Einstellungen und App-Dateien. Original-PDFs in anderen Apps oder Dokumentanbietern werden hier nicht mitgezählt.")
                    append("\n\nDie automatische Cachepflege greift erst oberhalb von 128 MB.")
                    if (!resultMessage.isNullOrBlank()) append("\n\n").append(resultMessage)
                }
                androidx.appcompat.app.AlertDialog.Builder(a, R.style.ThemeOverlay_Saitenwerk_Dialog)
                    .setTitle("Speicher von SaitenWerk")
                    .setMessage(message)
                    .setNegativeButton("Cache sicher leeren") { _, _ ->
                        val progress = androidx.appcompat.app.AlertDialog.Builder(a, R.style.ThemeOverlay_Saitenwerk_Dialog)
                            .setTitle("Cache wird bereinigt")
                            .setMessage("Nur temporäre Cache-Dateien werden entfernt. Deine persönlichen Daten bleiben erhalten.")
                            .setCancelable(false)
                            .create()
                        progress.show()
                        Thread({
                            val cleared = AppStorageManager.clearCache(a.applicationContext)
                            a.runOnUiThread {
                                if (!a.isFinishing) {
                                    progress.dismiss()
                                    android.widget.Toast.makeText(
                                        a.applicationContext,
                                        "Cache geleert: " +
                                            AppStorageManager.formatBytes(cleared.bytesBefore - cleared.bytesAfter) +
                                            " freigegeben, " + cleared.deletedFiles + " Dateien entfernt.",
                                        android.widget.Toast.LENGTH_LONG
                                    ).show()
                                }
                            }
                        }, "SaitenWerk-Cachebereinigung").apply { isDaemon = true; start() }
                    }
                    .setPositiveButton("Schließen", null)
                    .show()
            }
            showStorageDialog()
        }
'''
if "section(\"Speicher & Cache\"" not in s:
    if s.count(settings_anchor) != 1:
        raise SystemExit("FEHLER: Einstellungen-Anker für Speicherverwaltung nicht eindeutig.")
    s = s.replace(settings_anchor, settings_block + settings_anchor, 1)

legacy_entry = 'Pair("29.11.2026 · Build 689","Speicher & Cache: App-Datenspeicher und löschbaren Cache getrennt anzeigen; Cache manuell sicher leeren und bei mehr als 128 MB automatisch begrenzen. Songdatenbank, importierte PDFs, Einstellungen, Lernfortschritte und Update-Downloads bleiben unangetastet."),'
corrected_entry = 'Pair("29.11.2026 · Build 689","Automatische Cachepflege vorbereitet: SaitenWerk prüft den Cache beim Start und bereinigt ausschließlich Cache-Dateien ab 128 MB. Die Speicherübersicht und manuelle Bereinigung folgen in Build 691."),'
if legacy_entry in s:
    s = s.replace(legacy_entry, corrected_entry, 1)

main.write_text(s, encoding="utf-8")

checks = [
    "AppStorageManager.trimCacheIfNeeded(this)",
    'section("Speicher & Cache"',
    "AppStorageManager.cacheBytes(a)",
    "AppStorageManager.persistentDataBytes(a)",
    "AppStorageManager.clearCache(a.applicationContext)",
]
missing = [token for token in checks if token not in s]
if missing:
    raise SystemExit("FEHLER: Speicherverwaltung unvollständig: " + ", ".join(missing))
for forbidden in ['deleteDatabase("saitenwerk_songbook_user.db")', 'filesDir.deleteRecursively()', 'externalFilesDir']:
    if forbidden in storage_source:
        raise SystemExit("FEHLER: Unsichere Löschoperation in AppStorageManager: " + forbidden)
print("SPEICHER-CACHE: PASS – getrennte Anzeige, manuelle Cachebereinigung und automatische 128-MB-Grenze.")
print("DATENSCHUTZ: PASS – Datenbank, SharedPreferences, App-Dateien und externe Downloads werden nicht gelöscht.")
