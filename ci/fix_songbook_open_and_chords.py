#!/usr/bin/env python3
from pathlib import Path
import os

root = Path(os.environ["PROJECT_DIR"])
target = root / "app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
if not target.is_file():
    raise SystemExit("FEHLER: IntelligentSongbook.kt fehlt.")
s = target.read_text(encoding="utf-8")

# Song cards: make the whole visible card an opening target and let it grow
# with its content instead of clipping the action at a fixed height.
old_card = '''                val open = button("Song öffnen  ›").apply { tag = "saitenwerk-primary"; setOnClickListener { showSong(song) } }
                card.addView(open, LinearLayout.LayoutParams(-1, dp(44).toInt().toInt().toInt()).apply { topMargin = dp(12).toInt() })
                content.addView(card, LinearLayout.LayoutParams(-1, dp(150).toInt().toInt().toInt()).apply { bottomMargin = dp(9).toInt() })'''
new_card = '''                val open = button("Song öffnen  ›").apply { tag = "saitenwerk-primary"; setOnClickListener { showSong(song) } }
                card.addView(open, LinearLayout.LayoutParams(-1, dp(44).toInt().toInt().toInt()).apply { topMargin = dp(12).toInt() })
                card.isClickable = true
                card.isFocusable = true
                card.setOnClickListener { showSong(song) }
                top.setOnClickListener { showSong(song) }
                meta.setOnClickListener { showSong(song) }
                cover.setOnClickListener { showSong(song) }
                content.addView(card, LinearLayout.LayoutParams(-1, ViewGroup.LayoutParams.WRAP_CONTENT).apply { bottomMargin = dp(9).toInt() })'''
if "card.setOnClickListener { showSong(song) }" not in s:
    if old_card not in s:
        raise SystemExit("FEHLER: Songkarten-Aufbau nicht gefunden.")
    s = s.replace(old_card, new_card, 1)

# Insert chord display at the stable title/artist anchor. Do not depend on
# YouTube implementation details; those have changed between Songbook versions.
detail_anchor = '''        addText(song.title, 26f, Color.WHITE, 2)
        addText(song.artist, 14f, Color.LTGRAY, 8)

        if (!song.youtubeId.isNullOrBlank()) {'''
detail_replacement = '''        addText(song.title, 26f, Color.WHITE, 2)
        addText(song.artist, 14f, Color.LTGRAY, 8)

        // Akkorde aus dem importierten Song direkt unter Titel und Interpret.
        if (song.chords.isNotEmpty()) {
            addText("AKKORDE", 13f, Color.rgb(225, 160, 96), 4)
            val chordScroll = android.widget.HorizontalScrollView(requireContext()).apply {
                isHorizontalScrollBarEnabled = false
            }
            val chordRow = LinearLayout(requireContext()).apply {
                orientation = LinearLayout.HORIZONTAL
                setPadding(0, dp(4), dp(8), dp(8))
            }
            song.chords.distinct().take(20).forEach { chord ->
                val chordCard = LinearLayout(requireContext()).apply {
                    orientation = LinearLayout.VERTICAL
                    gravity = android.view.Gravity.CENTER
                    setPadding(dp(8), dp(6), dp(8), dp(4))
                    background = bg(Color.rgb(20, 38, 51), Color.rgb(61, 77, 91), 14f)
                }
                chordCard.addView(label(chord, 14f, Color.rgb(255, 190, 112)).apply {
                    gravity = android.view.Gravity.CENTER
                })
                val diagram = SongbookChordDiagram(requireContext()).apply { setChord(chord) }
                chordCard.addView(diagram, LinearLayout.LayoutParams(dp(78), dp(102)))
                chordRow.addView(chordCard, LinearLayout.LayoutParams(dp(96), dp(128)).apply {
                    rightMargin = dp(8)
                })
            }
            chordScroll.addView(chordRow)
            root.addView(chordScroll, LinearLayout.LayoutParams(-1, dp(136)))
        }

        if (!song.youtubeId.isNullOrBlank()) {'''
if 'addText("AKKORDE", 13f, Color.rgb(225, 160, 96), 4)' not in s:
    if detail_anchor not in s:
        raise SystemExit("FEHLER: Titel-/Interpret-Anker in showSong() nicht gefunden.")
    s = s.replace(detail_anchor, detail_replacement, 1)

# Clearly label the lyrics area and explain when the imported PDF contained no
# readable lyric rows; the importer cannot display text that was never extracted.
lyrics_anchor = '''        scroll = ScrollView(requireContext())
        val lyrics = LinearLayout(requireContext()).apply {'''
lyrics_replacement = '''        addText("LIEDTEXT", 13f, Color.rgb(225, 160, 96), 4)
        if (lines.isEmpty()) {
            addText("Für diesen Song wurden keine Liedtextzeilen aus dem PDF übernommen.", 14f, Color.LTGRAY, 8)
        }
        scroll = ScrollView(requireContext())
        val lyrics = LinearLayout(requireContext()).apply {'''
if 'addText("LIEDTEXT", 13f, Color.rgb(225, 160, 96), 4)' not in s:
    if lyrics_anchor not in s:
        raise SystemExit("FEHLER: Liedtext-Scrollbereich nicht gefunden.")
    s = s.replace(lyrics_anchor, lyrics_replacement, 1)

# PDF imports store inline chord markers such as [G] in the lyric text.
# Render those chord names separately and keep the actual lyric line clean.
row_anchor = '''            val row = TextView(requireContext()).apply {
                text = line
                textSize = 17f'''
row_replacement = r'''            val chordPattern = Regex("""\[([A-H](?:#|b)?(?:maj7|maj9|m7b5|m7|m9|sus2|sus4|add9|dim7|dim|aug|7|6|5|9|11|13|m)?)\]""", RegexOption.IGNORE_CASE)
            val inlineChords = chordPattern.findAll(line).map { it.groupValues[1] }.distinct().toList()
            if (inlineChords.isNotEmpty()) {
                val chordLabels = LinearLayout(requireContext()).apply {
                    orientation = LinearLayout.HORIZONTAL
                    setPadding(dp(12), dp(5), dp(12), 0)
                }
                inlineChords.forEach { chord ->
                    chordLabels.addView(label(chord, 12f, Color.rgb(255, 190, 112)).apply {
                        setPadding(dp(5), dp(2), dp(9), dp(2))
                    })
                }
                lyrics.addView(chordLabels)
            }
            val row = TextView(requireContext()).apply {
                text = chordPattern.replace(line, "").trim()
                textSize = 17f'''
if "val inlineChords = chordPattern.findAll(line)" not in s:
    if row_anchor not in s:
        raise SystemExit("FEHLER: Lyrics-Zeilenrenderer nicht gefunden.")
    s = s.replace(row_anchor, row_replacement, 1)

target.write_text(s, encoding="utf-8")
checks = [
    "card.setOnClickListener { showSong(song) }",
    'addText("AKKORDE", 13f, Color.rgb(225, 160, 96), 4)',
    'addText("LIEDTEXT", 13f, Color.rgb(225, 160, 96), 4)',
    "val inlineChords = chordPattern.findAll(line)",
    "SongbookChordDiagram(requireContext()).apply { setChord(chord) }",
]
missing = [item for item in checks if item not in s]
if missing:
    raise SystemExit("FEHLER: Validierung fehlgeschlagen: " + "; ".join(missing))
print("SONGBOOK OPEN + CONTENT: PASS")
