#!/usr/bin/env python3
from pathlib import Path
import os
root = Path(os.environ["PROJECT_DIR"])
path = root / "app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
s = path.read_text(encoding="utf-8")
start = s.find("    private fun buildHome() {")
end = s.find("\n    private fun showSong(song: SongbookSong)", start)
if start < 0 or end < 0:
    raise SystemExit("FEHLER: Songbook buildHome()-Bereich nicht gefunden.")
new = r'''    private fun buildHome() {
        root.removeAllViews()
        root.setPadding(dp(12), dp(6), dp(12), dp(8))
        val allSongs = db.all()
        val totalChords = allSongs.sumOf { it.chords.size }
        val header = card().apply { setPadding(dp(12), dp(8), dp(12), dp(8)); orientation = LinearLayout.VERTICAL }
        val titleRow = LinearLayout(requireContext()).apply { orientation = LinearLayout.HORIZONTAL; gravity = android.view.Gravity.CENTER_VERTICAL }
        titleRow.addView(label("MEIN SONGBOOK", 21f, Color.WHITE), LinearLayout.LayoutParams(0, dp(32), 1f))
        titleRow.addView(label(if (youtubeConnected) "● YOUTUBE" else "YOUTUBE OFFLINE", 10f,
            if (youtubeConnected) Color.rgb(112,190,139) else Color.LTGRAY).apply {
            gravity = android.view.Gravity.CENTER; setPadding(dp(7), dp(4), dp(7), dp(4)); setBackgroundColor(Color.rgb(38,40,43))
        })
        header.addView(titleRow)
        val statsRow = LinearLayout(requireContext()).apply { orientation = LinearLayout.HORIZONTAL; gravity = android.view.Gravity.CENTER_VERTICAL }
        fun statCell(value: String, caption: String): LinearLayout = LinearLayout(requireContext()).apply {
            orientation = LinearLayout.HORIZONTAL; gravity = android.view.Gravity.CENTER_VERTICAL
            addView(label(value, 16f, Color.rgb(224,177,128)))
            addView(label(caption, 11f, Color.LTGRAY))
        }
        statsRow.addView(statCell(allSongs.size.toString(), " Songs"), LinearLayout.LayoutParams(0, dp(28), 1f))
        statsRow.addView(statCell(totalChords.toString(), " Akkorde"), LinearLayout.LayoutParams(0, dp(28), 1f))
        statsRow.addView(statCell(db.importedPdfs().size.toString(), " PDFs"), LinearLayout.LayoutParams(0, dp(28), 1f))
        header.addView(statsRow)
        root.addView(header)

        val toolbar = LinearLayout(requireContext()).apply { orientation = LinearLayout.HORIZONTAL; gravity = android.view.Gravity.CENTER_VERTICAL }
        val import = button("＋ PDF importieren").apply { textSize = 13f; minHeight = dp(40); minimumHeight = dp(40); setPadding(dp(8), 0, dp(8), 0) }
        import.setOnClickListener { importPdf.launch(arrayOf("application/pdf")) }
        toolbar.addView(import, LinearLayout.LayoutParams(0, dp(42), 1f).apply { rightMargin = dp(6) })
        val youtube = button(if (youtubeConnected) "✓ YouTube" else "▶ YouTube verbinden").apply {
            textSize = 12f; minHeight = dp(40); minimumHeight = dp(40); setPadding(dp(6), 0, dp(6), 0)
        }
        youtube.setOnClickListener {
            if (youtubeConnected) {
                AlertDialog.Builder(requireContext()).setTitle("YouTube verbunden")
                    .setMessage("Das YouTube-Konto ist verbunden. Nach einem App-Neustart kann eine erneute Autorisierung nötig sein.")
                    .setPositiveButton("Erneut autorisieren") { _, _ -> authorizeYoutube() }
                    .setNegativeButton("Schließen", null).show()
            } else authorizeYoutube()
        }
        toolbar.addView(youtube, LinearLayout.LayoutParams(0, dp(42), 1f))
        root.addView(toolbar)

        val pendingSource = youtubePrefs.getString("pending_pdf_uri", null)
        if (!pendingSource.isNullOrBlank() && youtubeConnected) {
            val pendingCount = db.unlinkedForSource(pendingSource).size
            if (pendingCount > 0) {
                val resume = button("YouTube-Verknüpfung fortsetzen · " + pendingCount + " offen").apply { textSize = 12f; minHeight = dp(38); minimumHeight = dp(38) }
                resume.setOnClickListener { startYoutubeAutoLinking(pendingSource) }
                root.addView(resume, LinearLayout.LayoutParams(-1, dp(40)).apply { topMargin = dp(3) })
            }
        }

        val sectionRow = LinearLayout(requireContext()).apply { orientation = LinearLayout.HORIZONTAL; gravity = android.view.Gravity.CENTER_VERTICAL }
        sectionRow.addView(label("MEINE SONGS", 14f, Color.rgb(218,169,112)), LinearLayout.LayoutParams(0, dp(30), 1f))
        sectionRow.addView(label(allSongs.size.toString() + " Titel", 11f, Color.LTGRAY))
        root.addView(sectionRow)
        val search = EditText(requireContext()).apply {
            hint = "Song oder Künstler suchen"; setSingleLine(); textSize = 14f
            setTextColor(Color.WHITE); setHintTextColor(Color.GRAY); setPadding(dp(12), 0, dp(12), 0)
            inputType = InputType.TYPE_CLASS_TEXT; setBackgroundColor(Color.rgb(31,33,38))
        }
        root.addView(search, LinearLayout.LayoutParams(-1, dp(42)).apply { bottomMargin = dp(5) })

        val content = LinearLayout(requireContext()).apply { orientation = LinearLayout.VERTICAL; setPadding(0, dp(2), 0, dp(12)) }
        val listScroll = ScrollView(requireContext()).apply { isFillViewport = false; isVerticalScrollBarEnabled = true; overScrollMode = View.OVER_SCROLL_IF_CONTENT_SCROLLS }
        listScroll.addView(content, LinearLayout.LayoutParams(-1, ViewGroup.LayoutParams.WRAP_CONTENT))
        root.addView(listScroll, LinearLayout.LayoutParams(-1, 0, 1f))

        fun render(q: String = "") {
            content.removeAllViews()
            val pdfs = db.importedPdfs()
            if (pdfs.isNotEmpty()) {
                content.addView(label("MEINE PDFs", 11f, Color.rgb(205,145,91)), LinearLayout.LayoutParams(-1, dp(25)))
                pdfs.forEach { pdf ->
                    val pdfRow = LinearLayout(requireContext()).apply {
                        orientation = LinearLayout.HORIZONTAL; gravity = android.view.Gravity.CENTER_VERTICAL
                        setPadding(dp(9), dp(3), dp(5), dp(3)); setBackgroundColor(Color.rgb(25,29,34))
                    }
                    val pdfInfo = LinearLayout(requireContext()).apply { orientation = LinearLayout.VERTICAL }
                    pdfInfo.addView(label("▤  " + pdf.displayName, 12f, Color.WHITE).apply { maxLines = 1; ellipsize = android.text.TextUtils.TruncateAt.END })
                    pdfInfo.addView(label(pdf.songCount.toString() + " erkannte Songs", 10f, Color.LTGRAY))
                    pdfRow.addView(pdfInfo, LinearLayout.LayoutParams(0, dp(42), 1f))
                    val remove = button("Entfernen").apply { textSize = 10f; minHeight = dp(32); minimumHeight = dp(32); setPadding(dp(5), 0, dp(5), 0) }
                    remove.setOnClickListener {
                        AlertDialog.Builder(requireContext()).setTitle("PDF entfernen?")
                            .setMessage("\"" + pdf.displayName + "\" wird aus der PDF-Liste entfernt. Songs, die ausschließlich aus diesem PDF stammen, werden ebenfalls aus deinem Songbook entfernt. Die Originaldatei bleibt auf deinem Gerät erhalten.")
                            .setNegativeButton("Abbrechen", null)
                            .setPositiveButton("Entfernen") { _, _ ->
                                db.removePdf(pdf.uri)
                                runCatching { requireContext().contentResolver.releasePersistableUriPermission(Uri.parse(pdf.uri), Intent.FLAG_GRANT_READ_URI_PERMISSION) }
                                buildHome()
                                Toast.makeText(requireContext(), "PDF entfernt.", Toast.LENGTH_SHORT).show()
                            }.show()
                    }
                    pdfRow.addView(remove)
                    content.addView(pdfRow, LinearLayout.LayoutParams(-1, dp(50)).apply { bottomMargin = dp(4) })
                }
                content.addView(label("SONGTITEL", 11f, Color.rgb(205,145,91)), LinearLayout.LayoutParams(-1, dp(25)).apply { topMargin = dp(3) })
            }
            val filtered = allSongs.filter { q.isBlank() || (it.title + " " + it.artist).contains(q, true) }
            if (filtered.isEmpty()) content.addView(label(
                if (q.isBlank()) "Noch keine Songs importiert. Starte mit „PDF importieren“." else "Keine passenden Songs gefunden.",
                13f, Color.LTGRAY
            ))
            filtered.take(500).forEach { song ->
                val item = LinearLayout(requireContext()).apply {
                    orientation = LinearLayout.HORIZONTAL; gravity = android.view.Gravity.CENTER_VERTICAL
                    setPadding(dp(9), dp(3), dp(5), dp(3)); setBackgroundColor(Color.rgb(24,27,32))
                }
                val info = LinearLayout(requireContext()).apply { orientation = LinearLayout.VERTICAL }
                info.addView(label(song.title, 15f, Color.WHITE).apply { maxLines = 1; ellipsize = android.text.TextUtils.TruncateAt.END })
                info.addView(label(song.artist + "  ·  " + song.chords.size + " Akkorde", 11f, Color.LTGRAY).apply { maxLines = 1 })
                item.addView(info, LinearLayout.LayoutParams(0, dp(52), 1f))
                val open = button("Öffnen").apply { textSize = 10f; minHeight = dp(34); minimumHeight = dp(34); setPadding(dp(4), 0, dp(4), 0) }
                open.setOnClickListener { showSong(song) }
                item.addView(open, LinearLayout.LayoutParams(dp(66), dp(36)).apply { leftMargin = dp(4) })
                val yt = button(if (song.youtubeId.isNullOrBlank()) "YouTube" else "▶").apply {
                    textSize = 10f; minHeight = dp(34); minimumHeight = dp(34); setPadding(dp(3), 0, dp(3), 0)
                }
                yt.setOnClickListener { openYoutube(song) }
                item.addView(yt, LinearLayout.LayoutParams(dp(58), dp(36)).apply { leftMargin = dp(4) })
                content.addView(item, LinearLayout.LayoutParams(-1, dp(60)).apply { bottomMargin = dp(4) })
            }
        }
        search.addTextChangedListener(SimpleTextWatcher { render(it) })
        render()
    }
'''
s = s[:start] + new + s[end:]
path.write_text(s, encoding="utf-8")
(root / "SONGBOOK_COMPACT_HOME_UI_V1.txt").write_text(
    "SaitenWerk Songbook compact home UI V1\nCompact header/statistics and toolbar; maximized searchable song list; imported PDFs shown as compact removable rows inside Meine Songs.\n",
    encoding="utf-8"
)
print("SONGBOOK-COMPACT-HOME-UI: PASS")
