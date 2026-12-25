package de.saitenwerk.app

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
        val sharedPreferencesDirectory = File(context.applicationInfo.dataDir, "shared_prefs")
        val persistentDirectories = listOfNotNull(
            context.filesDir,
            context.noBackupFilesDir,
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
