#!/usr/bin/env python3
from pathlib import Path
import os
p = Path(os.environ["PROJECT_DIR"]) / "app/src/main/java/de/saitenwerk/app/AppUpdateManager.kt"
s = p.read_text(encoding="utf-8")
if "private fun showDownloadProgress(id: Long)" in s:
    print("UPDATE-FORTSCHRITT: bereits integriert.")
    raise SystemExit(0)
anchor = "    private var receiverRegistered = false\n"
fields = """    private var receiverRegistered = false
    private val progressHandler = android.os.Handler(android.os.Looper.getMainLooper())
    private var progressDialog: AlertDialog? = null
    private var progressBar: android.widget.ProgressBar? = null
    private var progressDetail: android.widget.TextView? = null
    private var progressStatus: android.widget.TextView? = null
    private val progressRunnable = object : Runnable {
        override fun run() {
            val id = prefs.getLong(KEY_DOWNLOAD_ID, -1L)
            if (id >= 0L) {
                updateDownloadProgress(id)
                if (prefs.getLong(KEY_DOWNLOAD_ID, -1L) == id) progressHandler.postDelayed(this, 500L)
            }
        }
    }
"""
if s.count(anchor) != 1: raise SystemExit("Feldanker nicht eindeutig")
s=s.replace(anchor,fields,1)
old="""            registerReceiver()
            AlertDialog.Builder(activity).setTitle("Download gestartet")
                .setMessage("Saitenwerk lädt das Update herunter. Nach Abschluss öffnet sich der Android-Installationsdialog.")
                .setPositiveButton("OK", null).show()
        } catch (_: Exception) {
            AlertDialog.Builder(activity).setMessage("Das Update konnte nicht gestartet werden. Bitte prüfe deine Internetverbindung.")
                .setPositiveButton("OK", null).show()
        }
"""
new="""            registerReceiver()
            showDownloadProgress(id)
        } catch (e: Exception) {
            hideDownloadProgress()
            AlertDialog.Builder(activity).setTitle("Update-Download konnte nicht starten")
                .setMessage(e.message ?: "Bitte prüfe deine Internetverbindung und versuche es erneut.")
                .setPositiveButton("OK", null).show()
        }
"""
if s.count(old)!=1: raise SystemExit("Download-Dialog nicht eindeutig")
s=s.replace(old,new,1)
anchor='    @Suppress("DEPRECATION")\n    private fun registerReceiver() {'
methods=r'''    private fun showDownloadProgress(id: Long) {
        if (activity.isFinishing || activity.isDestroyed) return
        if (progressDialog?.isShowing != true) {
            val density = activity.resources.displayMetrics.density
            val padding = (22 * density).toInt()
            val root = android.widget.LinearLayout(activity).apply {
                orientation = android.widget.LinearLayout.VERTICAL
                setPadding(padding, (8 * density).toInt(), padding, (8 * density).toInt())
            }
            progressStatus = android.widget.TextView(activity).apply {
                text = "Update wird vorbereitet …"
                textSize = 14f
            }
            progressBar = android.widget.ProgressBar(activity, null, android.R.attr.progressBarStyleHorizontal).apply {
                max = 100
                isIndeterminate = true
            }
            progressDetail = android.widget.TextView(activity).apply {
                text = "Warte auf den Downloadstart"
                textSize = 12f
                setPadding(0, (10 * density).toInt(), 0, 0)
            }
            val statusRow = android.widget.LinearLayout(activity).apply {
                orientation = android.widget.LinearLayout.HORIZONTAL
                gravity = android.view.Gravity.CENTER_VERTICAL
            }
            val statusSpinner = android.widget.ProgressBar(activity).apply {
                isIndeterminate = true
            }
            statusRow.addView(statusSpinner, android.widget.LinearLayout.LayoutParams((24 * density).toInt(), (24 * density).toInt()).apply {
                marginEnd = (12 * density).toInt()
            })
            statusRow.addView(progressStatus, android.widget.LinearLayout.LayoutParams(0, -2, 1f))
            root.addView(statusRow)
            root.addView(progressBar, android.widget.LinearLayout.LayoutParams(-1, (8 * density).toInt()).apply {
                topMargin = (14 * density).toInt()
            })
            root.addView(progressDetail)
            progressDialog = AlertDialog.Builder(activity)
                .setTitle("Saitenwerk wird aktualisiert")
                .setView(root)
                .setCancelable(false)
                .setNegativeButton("Im Hintergrund", null)
                .create()
            progressDialog?.show()
        }
        progressHandler.removeCallbacks(progressRunnable)
        progressHandler.post(progressRunnable)
    }

    private fun updateDownloadProgress(id: Long) {
        try {
            val manager = activity.getSystemService(Context.DOWNLOAD_SERVICE) as DownloadManager
            manager.query(DownloadManager.Query().setFilterById(id)).use { cursor ->
                if (!cursor.moveToFirst()) return
                val status = cursor.getInt(cursor.getColumnIndexOrThrow(DownloadManager.COLUMN_STATUS))
                val reason = cursor.getInt(cursor.getColumnIndexOrThrow(DownloadManager.COLUMN_REASON))
                val downloaded = cursor.getLong(cursor.getColumnIndexOrThrow(DownloadManager.COLUMN_BYTES_DOWNLOADED_SO_FAR))
                val total = cursor.getLong(cursor.getColumnIndexOrThrow(DownloadManager.COLUMN_TOTAL_SIZE_BYTES))
                when (status) {
                    DownloadManager.STATUS_PENDING -> {
                        progressBar?.isIndeterminate = true
                        progressStatus?.text = "Verbindung wird aufgebaut …"
                        progressDetail?.text = "Der Download wartet auf den Start."
                    }
                    DownloadManager.STATUS_RUNNING -> {
                        progressBar?.isIndeterminate = total <= 0L
                        if (total > 0L) {
                            val percent = ((downloaded * 100L) / total).toInt().coerceIn(0, 100)
                            progressBar?.progress = percent
                            progressStatus?.text = "Update wird heruntergeladen · $percent %"
                            progressDetail?.text = "${formatDownloadSize(downloaded)} von ${formatDownloadSize(total)}"
                        } else {
                            progressStatus?.text = "Update wird heruntergeladen …"
                            progressDetail?.text = "${formatDownloadSize(downloaded)} geladen · Gesamtgröße wird ermittelt"
                        }
                    }
                    DownloadManager.STATUS_PAUSED -> {
                        progressBar?.isIndeterminate = true
                        progressStatus?.text = "Download pausiert"
                        progressDetail?.text = "Android setzt den Download automatisch fort. Statuscode: $reason"
                    }
                    DownloadManager.STATUS_SUCCESSFUL -> {
                        progressBar?.isIndeterminate = false
                        progressBar?.progress = 100
                        progressStatus?.text = "Download abgeschlossen · 100 %"
                        progressDetail?.text = "Die APK wird geprüft und die Installation vorbereitet …"
                        completeDownloadIfReady(id)
                    }
                    DownloadManager.STATUS_FAILED -> completeDownloadIfReady(id)
                }
            }
        } catch (_: Exception) {
            progressStatus?.text = "Downloadstatus wird erneut abgefragt …"
        }
    }

    private fun formatDownloadSize(bytes: Long): String {
        if (bytes < 1024L) return "$bytes B"
        val mb = bytes / (1024.0 * 1024.0)
        return if (mb < 1024.0) String.format(java.util.Locale.GERMANY, "%.1f MB", mb)
        else String.format(java.util.Locale.GERMANY, "%.2f GB", mb / 1024.0)
    }

    private fun hideDownloadProgress() {
        progressHandler.removeCallbacks(progressRunnable)
        progressDialog?.dismiss()
        progressDialog = null
        progressBar = null
        progressDetail = null
        progressStatus = null
    }

'''
if s.count(anchor)!=1: raise SystemExit("Methodenanker nicht eindeutig")
s=s.replace(anchor,methods+anchor,1)
old="""            manager.query(DownloadManager.Query().setFilterById(id)).use { cursor ->
                if (cursor.moveToFirst() && cursor.getInt(cursor.getColumnIndexOrThrow(DownloadManager.COLUMN_STATUS)) == DownloadManager.STATUS_SUCCESSFUL) {
                    completeDownloadIfReady(id)
                }
            }
"""
new="""            manager.query(DownloadManager.Query().setFilterById(id)).use { cursor ->
                if (cursor.moveToFirst()) {
                    val status = cursor.getInt(cursor.getColumnIndexOrThrow(DownloadManager.COLUMN_STATUS))
                    if (status == DownloadManager.STATUS_SUCCESSFUL || status == DownloadManager.STATUS_FAILED) completeDownloadIfReady(id)
                    else showDownloadProgress(id)
                }
            }
"""
if s.count(old)!=1: raise SystemExit("Resume-Abfrage nicht eindeutig")
s=s.replace(old,new,1)
old='''        if (status == DownloadManager.STATUS_FAILED) {
            prefs.edit().remove(KEY_DOWNLOAD_ID).remove(KEY_DOWNLOAD_FILE).remove(KEY_PENDING_APK).commit()
'''
new='''        if (status == DownloadManager.STATUS_FAILED) {
            hideDownloadProgress()
            prefs.edit().remove(KEY_DOWNLOAD_ID).remove(KEY_DOWNLOAD_FILE).remove(KEY_PENDING_APK).commit()
'''
if s.count(old)!=1: raise SystemExit("Fehlerabschluss nicht eindeutig")
s=s.replace(old,new,1)
old='''        val consumed = prefs.edit()
            .putString(KEY_PENDING_APK, file.absolutePath)
'''
new='''        hideDownloadProgress()
        val consumed = prefs.edit()
            .putString(KEY_PENDING_APK, file.absolutePath)
'''
if s.count(old)!=1: raise SystemExit("Erfolgsabschluss nicht eindeutig")
s=s.replace(old,new,1)
old='''    fun dispose() {
        if (receiverRegistered) {
'''
new='''    fun dispose() {
        progressHandler.removeCallbacks(progressRunnable)
        progressDialog?.dismiss()
        progressDialog = null
        if (receiverRegistered) {
'''
if s.count(old)!=1: raise SystemExit("dispose nicht eindeutig")
s=s.replace(old,new,1)
p.write_text(s,encoding="utf-8")
required=["private fun showDownloadProgress(id: Long)","val statusSpinner = android.widget.ProgressBar(activity)","COLUMN_BYTES_DOWNLOADED_SO_FAR","COLUMN_TOTAL_SIZE_BYTES","Update wird heruntergeladen","formatDownloadSize(downloaded)","DownloadManager.STATUS_PAUSED","progressHandler.postDelayed(this, 500L)","hideDownloadProgress()"]
missing=[x for x in required if x not in s]
if missing: raise SystemExit("Fortschrittsanzeige unvollständig: "+", ".join(missing))
print("UPDATE-FORTSCHRITT: PASS")
