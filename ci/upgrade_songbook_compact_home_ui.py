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
        root.setPadding(dp(14), dp(10), dp(14), dp(10))
        root.setBackgroundColor(Color.rgb(15, 18, 22))

        val allSongs = db.all()
        val totalChords = allSongs.sumOf { it.chords.size }
        val copper = Color.rgb(218, 164, 105)
        val muted = Color.rgb(158, 165, 174)
        val panelColor = Color.rgb(27, 31, 37)
        val rowColor = Color.rgb(23, 27, 33)

        fun shape(fill: Int, stroke: Int = Color.TRANSPARENT, radius: Int = 14): android.graphics.drawable.GradientDrawable =
            android.graphics.drawable.GradientDrawable().apply {
                setColor(fill)
                cornerRadius = dp(radius).toFloat()
                if (stroke != Color.TRANSPARENT) setStroke(dp(1), stroke)
            }

        fun premiumText(value: String, size: Float, color: Int, bold: Boolean = false): TextView =
            label(value, size, color).apply {
                if (bold) setTypeface(typeface, android.graphics.Typeface.BOLD)
                includeFontPadding = true
            }

        // Premium-Kopfbereich: klare Hierarchie, dezente Kupferakzente und kompakte Kennzahlen.
        val hero = LinearLayout(requireContext()).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(16), dp(12), dp(16), dp(12))
            background = shape(Color.rgb(29, 33, 39), Color.rgb(91, 69, 49), 17)
            elevation = dp(2).toFloat()
        }
        val titleRow = LinearLayout(requireContext()).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = android.view.Gravity.CENTER_VERTICAL
        }
        val titleStack = LinearLayout(requireContext()).apply { orientation = LinearLayout.VERTICAL }
        titleStack.addView(premiumText("MEIN SONGBOOK", 19f, Color.WHITE, true))
        titleStack.addView(premiumText("Deine Songs. Deine Musik.", 11f, muted))
        titleRow.addView(titleStack, LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f))
        val status = premiumText(if (youtubeConnected) "●  VERBUNDEN" else "○  OFFLINE", 9f,
            if (youtubeConnected) Color.rgb(125, 196, 145) else muted, true).apply {
            gravity = android.view.Gravity.CENTER
            setPadding(dp(9), dp(7), dp(9), dp(7))
            background = shape(Color.rgb(37, 45, 42), Color.rgb(69, 91, 76), 20)
        }
        titleRow.addView(status)
        hero.addView(titleRow)

        val statsRow = LinearLayout(requireContext()).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = android.view.Gravity.CENTER_VERTICAL
        }
        fun stat(value: String, caption: String): LinearLayout = LinearLayout(requireContext()).apply {
            orientation = LinearLayout.VERTICAL
            gravity = android.view.Gravity.CENTER
            setPadding(dp(5), dp(7), dp(5), dp(5))
            background = shape(Color.rgb(36, 40, 46), Color.rgb(57, 55, 51), 10)
            addView(premiumText(value, 17f, copper, true).apply { gravity = android.view.Gravity.CENTER })
            addView(premiumText(caption, 9f, muted).apply { gravity = android.view.Gravity.CENTER })
        }
        statsRow.addView(stat(allSongs.size.toString(), "SONGS"), LinearLayout.LayoutParams(0, dp(48), 1f).apply { rightMargin = dp(5) })
        statsRow.addView(stat(totalChords.toString(), "AKKORDE"), LinearLayout.LayoutParams(0, dp(48), 1f).apply { rightMargin = dp(5) })
        statsRow.addView(stat(db.importedPdfs().size.toString(), "PDFS"), LinearLayout.LayoutParams(0, dp(48), 1f))
        hero.addView(statsRow, LinearLayout.LayoutParams(-1, dp(48)).apply { topMargin = dp(10) })
        root.addView(hero, LinearLayout.LayoutParams(-1, ViewGroup.LayoutParams.WRAP_CONTENT).apply { bottomMargin = dp(10) })

        // Primäre Aktion gut erkennbar, YouTube bewusst sekundär.
        val actions = LinearLayout(requireContext()).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = android.view.Gravity.CENTER_VERTICAL
        }
        val import = button("＋  PDF analysieren").apply {
            textSize = 13f
            minHeight = dp(44); minimumHeight = dp(44)
            setPadding(dp(10), 0, dp(10), 0)
            background = shape(Color.rgb(151, 99, 55), Color.rgb(224, 177, 123), 12)
            setTextColor(Color.WHITE)
            setTypeface(typeface, android.graphics.Typeface.BOLD)
        }
        import.setOnClickListener { importPdf.launch(arrayOf("application/pdf")) }
        actions.addView(import, LinearLayout.LayoutParams(0, dp(44), 1.25f).apply { rightMargin = dp(7) })
        val youtube = button(if (youtubeConnected) "✓  YouTube" else "▶  Verbinden").apply {
            textSize = 12f
            minHeight = dp(44); minimumHeight = dp(44)
            setPadding(dp(7), 0, dp(7), 0)
            background = shape(Color.rgb(35, 40, 47), Color.rgb(104, 83, 62), 12)
            setTextColor(copper)
        }
        youtube.setOnClickListener {
            if (youtubeConnected) {
                AlertDialog.Builder(requireContext()).setTitle("YouTube verbunden")
                    .setMessage("Das YouTube-Konto ist verbunden. Nach einem App-Neustart kann eine erneute Autorisierung nötig sein.")
                    .setPositiveButton("Erneut autorisieren") { _, _ -> authorizeYoutube() }
                    .setNegativeButton("Schließen", null).show()
            } else authorizeYoutube()
        }
        actions.addView(youtube, LinearLayout.LayoutParams(0, dp(44), 0.9f))
        root.addView(actions, LinearLayout.LayoutParams(-1, dp(44)).apply { bottomMargin = dp(8) })

        val pendingSource = youtubePrefs.getString("pending_pdf_uri", null)
        if (!pendingSource.isNullOrBlank() && youtubeConnected) {
            val pendingCount = db.unlinkedForSource(pendingSource).size
            if (pendingCount > 0) {
                val resume = button("↻  YouTube-Verknüpfung fortsetzen · $pendingCount offen").apply {
                    textSize = 11f; minHeight = dp(38); minimumHeight = dp(38)
                    background = shape(Color.rgb(42, 39, 32), Color.rgb(126, 91, 53), 10)
                    setTextColor(copper)
                }
                resume.setOnClickListener { startYoutubeAutoLinking(pendingSource) }
                root.addView(resume, LinearLayout.LayoutParams(-1, dp(40)).apply { bottomMargin = dp(8) })
            }
        }

        val sectionRow = LinearLayout(requireContext()).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = android.view.Gravity.CENTER_VERTICAL
            setPadding(dp(2), dp(2), dp(2), dp(4))
        }
        sectionRow.addView(premiumText("MEINE SONGS", 14f, copper, true),
            LinearLayout.LayoutParams(0, dp(30), 1f))
        sectionRow.addView(premiumText(allSongs.size.toString() + " Titel", 10f, muted))
        root.addView(sectionRow)

        val search = EditText(requireContext()).apply {
            hint = "⌕  Song oder Künstler suchen"
            setSingleLine()
            textSize = 13f
            setTextColor(Color.WHITE)
            setHintTextColor(Color.rgb(132, 140, 150))
            setPadding(dp(13), 0, dp(13), 0)
            inputType = InputType.TYPE_CLASS_TEXT
            background = shape(Color.rgb(27, 31, 37), Color.rgb(75, 66, 56), 11)
        }
        root.addView(search, LinearLayout.LayoutParams(-1, dp(43)).apply { bottomMargin = dp(7) })

        val content = LinearLayout(requireContext()).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(0, dp(2), 0, dp(12))
        }
        val listScroll = ScrollView(requireContext()).apply {
            isFillViewport = false
            isVerticalScrollBarEnabled = true
            overScrollMode = View.OVER_SCROLL_IF_CONTENT_SCROLLS
        }
        listScroll.addView(content, LinearLayout.LayoutParams(-1, ViewGroup.LayoutParams.WRAP_CONTENT))
        root.addView(listScroll, LinearLayout.LayoutParams(-1, 0, 1f))

        fun render(q: String = "") {
            content.removeAllViews()
            val pdfs = db.importedPdfs()
            if (pdfs.isNotEmpty()) {
                val pdfHeading = LinearLayout(requireContext()).apply {
                    orientation = LinearLayout.HORIZONTAL
                    gravity = android.view.Gravity.CENTER_VERTICAL
                    setPadding(dp(2), dp(3), dp(2), dp(5))
                }
                pdfHeading.addView(premiumText("MEINE PDFs", 10f, copper, true),
                    LinearLayout.LayoutParams(0, dp(24), 1f))
                pdfHeading.addView(premiumText(pdfs.size.toString() + " Quellen", 9f, muted))
                content.addView(pdfHeading)
                pdfs.forEach { pdf ->
                    val pdfRow = LinearLayout(requireContext()).apply {
                        orientation = LinearLayout.HORIZONTAL
                        gravity = android.view.Gravity.CENTER_VERTICAL
                        setPadding(dp(10), dp(5), dp(7), dp(5))
                        background = shape(panelColor, Color.rgb(57, 62, 69), 11)
                    }
                    val pdfIcon = premiumText("PDF", 9f, copper, true).apply {
                        gravity = android.view.Gravity.CENTER
                        background = shape(Color.rgb(48, 39, 31), Color.rgb(111, 81, 52), 7)
                    }
                    pdfRow.addView(pdfIcon, LinearLayout.LayoutParams(dp(37), dp(35)).apply { rightMargin = dp(9) })
                    val pdfInfo = LinearLayout(requireContext()).apply { orientation = LinearLayout.VERTICAL }
                    pdfInfo.addView(premiumText(pdf.displayName, 11f, Color.WHITE, true).apply {
                        maxLines = 1; ellipsize = android.text.TextUtils.TruncateAt.END
                    })
                    pdfInfo.addView(premiumText(pdf.songCount.toString() + " erkannte Songs", 9f, muted))
                    pdfRow.addView(pdfInfo, LinearLayout.LayoutParams(0, dp(40), 1f))
                    val remove = button("Entfernen").apply {
                        textSize = 9f; minHeight = dp(31); minimumHeight = dp(31)
                        setPadding(dp(5), 0, dp(5), 0)
                        background = shape(Color.rgb(43, 35, 34), Color.rgb(105, 68, 61), 8)
                        setTextColor(Color.rgb(224, 151, 133))
                    }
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
                    content.addView(pdfRow, LinearLayout.LayoutParams(-1, dp(54)).apply { bottomMargin = dp(5) })
                }
                content.addView(View(requireContext()).apply {
                    setBackgroundColor(Color.rgb(54, 57, 62))
                }, LinearLayout.LayoutParams(-1, dp(1)).apply { topMargin = dp(5); bottomMargin = dp(8) })
            }

            val filtered = allSongs.filter {
                q.isBlank() || (it.title + " " + it.artist).contains(q, true)
            }
            if (filtered.isEmpty()) {
                val empty = LinearLayout(requireContext()).apply {
                    orientation = LinearLayout.VERTICAL
                    gravity = android.view.Gravity.CENTER
                    setPadding(dp(20), dp(24), dp(20), dp(24))
                    background = shape(panelColor, Color.rgb(69, 61, 52), 14)
                }
                empty.addView(premiumText(if (q.isBlank()) "Dein Songbook wartet auf Musik" else "Keine Treffer gefunden",
                    14f, Color.WHITE, true).apply { gravity = android.view.Gravity.CENTER })
                empty.addView(premiumText(
                    if (q.isBlank()) "Importiere dein erstes PDF und lass die Songs analysieren."
                    else "Passe deinen Suchbegriff an.",
                    11f, muted).apply { gravity = android.view.Gravity.CENTER; setPadding(0, dp(6), 0, 0) })
                if (q.isBlank()) {
                    val emptyImport = button("＋  PDF analysieren").apply {
                        textSize = 11f; minHeight = dp(36); minimumHeight = dp(36)
                    }
                    emptyImport.setOnClickListener { importPdf.launch(arrayOf("application/pdf")) }
                    empty.addView(emptyImport, LinearLayout.LayoutParams(dp(170), dp(38)).apply { topMargin = dp(12) })
                }
                content.addView(empty, LinearLayout.LayoutParams(-1, ViewGroup.LayoutParams.WRAP_CONTENT)
                    .apply { topMargin = dp(5) })
            }

            filtered.take(500).forEachIndexed { index, song ->
                val item = LinearLayout(requireContext()).apply {
                    orientation = LinearLayout.HORIZONTAL
                    gravity = android.view.Gravity.CENTER_VERTICAL
                    setPadding(dp(9), dp(5), dp(7), dp(5))
                    background = shape(rowColor, Color.rgb(48, 53, 60), 11)
                    isClickable = true
                    isFocusable = true
                }
                val number = premiumText(String.format("%02d", index + 1), 10f, copper, true).apply {
                    gravity = android.view.Gravity.CENTER
                    background = shape(Color.rgb(45, 39, 32), Color.rgb(87, 69, 51), 8)
                }
                item.addView(number, LinearLayout.LayoutParams(dp(34), dp(36)).apply { rightMargin = dp(9) })
                val info = LinearLayout(requireContext()).apply { orientation = LinearLayout.VERTICAL }
                info.addView(premiumText(song.title, 13f, Color.WHITE, true).apply {
                    maxLines = 1; ellipsize = android.text.TextUtils.TruncateAt.END
                })
                info.addView(premiumText(song.artist + "  ·  " + song.chords.size + " Akkorde", 10f, muted).apply {
                    maxLines = 1; ellipsize = android.text.TextUtils.TruncateAt.END
                })
                item.addView(info, LinearLayout.LayoutParams(0, dp(44), 1f))
                item.setOnClickListener { showSong(song) }

                val open = button("Öffnen").apply {
                    textSize = 9f; minHeight = dp(32); minimumHeight = dp(32)
                    setPadding(dp(5), 0, dp(5), 0)
                    background = shape(Color.rgb(65, 48, 35), Color.rgb(143, 101, 62), 8)
                    setTextColor(Color.rgb(244, 215, 184))
                }
                open.setOnClickListener { showSong(song) }
                item.addView(open, LinearLayout.LayoutParams(dp(62), dp(34)).apply { leftMargin = dp(5) })

                val yt = button(if (song.youtubeId.isNullOrBlank()) "YT" else "▶").apply {
                    textSize = 10f; minHeight = dp(32); minimumHeight = dp(32)
                    setPadding(dp(3), 0, dp(3), 0)
                    background = shape(Color.rgb(34, 40, 45), Color.rgb(68, 78, 82), 8)
                    setTextColor(Color.rgb(170, 195, 199))
                }
                yt.setOnClickListener { openYoutube(song) }
                item.addView(yt, LinearLayout.LayoutParams(dp(39), dp(34)).apply { leftMargin = dp(5) })
                content.addView(item, LinearLayout.LayoutParams(-1, dp(54)).apply { bottomMargin = dp(5) })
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
