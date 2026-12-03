#!/usr/bin/env python3
from pathlib import Path
import os
import re

root = Path(os.environ["PROJECT_DIR"])
target = root / "app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
if not target.is_file():
    raise SystemExit("FEHLER: IntelligentSongbook.kt fehlt.")
s = target.read_text(encoding="utf-8")

old = '''                val open = button("Song öffnen  ›").apply { tag = "saitenwerk-primary"; setOnClickListener { showSong(song) } }
                card.addView(open, LinearLayout.LayoutParams(-1, dp(44).toInt().toInt().toInt()).apply { topMargin = dp(12).toInt() })
                content.addView(card, LinearLayout.LayoutParams(-1, dp(150).toInt().toInt().toInt()).apply { bottomMargin = dp(9).toInt() })'''
new = '''                val open = button("Song öffnen  ›").apply { tag = "saitenwerk-primary"; setOnClickListener { showSong(song) } }
                card.addView(open, LinearLayout.LayoutParams(-1, dp(44).toInt().toInt().toInt()).apply { topMargin = dp(12).toInt() })
                // Ganze Karte als grosse, leicht treffbare Öffnen-Fläche.
                card.isClickable = true
                card.isFocusable = true
                card.setOnClickListener { showSong(song) }
                top.setOnClickListener { showSong(song) }
                meta.setOnClickListener { showSong(song) }
                cover.setOnClickListener { showSong(song) }
                content.addView(card, LinearLayout.LayoutParams(-1, ViewGroup.LayoutParams.WRAP_CONTENT).apply { bottomMargin = dp(9).toInt() })'''
if old not in s:
    raise SystemExit("FEHLER: Songkarten-Aufbau nicht gefunden.")
if "card.setOnClickListener { showSong(song) }" not in s:
    s = s.replace(old, new, 1)

# Locate the actual YouTube section inside showSong(). Use a literal anchor
# so regular-expression escaping cannot make the patch miss.
show_match = re.search(r"(?m)^[ \t]*(?:private[ \t]+)?fun[ \t]+showSong[ \t]*\(", s)
if not show_match:
    raise SystemExit("FEHLER: showSong() nicht gefunden.")
show_start = show_match.start()
needle = "if (!song.youtubeId.isNullOrBlank()) {"
pos = s.find(needle, show_start)
if pos < 0:
    raise SystemExit("FEHLER: YouTube-Bereich innerhalb showSong() nicht gefunden.")
pos = s.rfind("\n", 0, pos) + 1
replacement = r'''        // Erkannte Akkorde samt Griffbildern direkt im Songdetail anzeigen.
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
                    setBackgroundColor(Color.rgb(20, 38, 51))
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
        if (lines.isEmpty()) {
            addText("Für diesen Song wurden keine Liedtextzeilen aus dem PDF übernommen.", 14f, Color.LTGRAY, 8)
        }

'''
if 'addText("AKKORDE", 13f, Color.rgb(225, 160, 96), 4)' not in s:
    s = s[:pos] + replacement + s[pos:]
if 'addText("AKKORDE", 13f, Color.rgb(225, 160, 96), 4)' not in s:
    s = s[:pos] + replacement + s[pos:]
if 'addText("AKKORDE", 13f, Color.rgb(225, 160, 96), 4)' not in s:
    s = s.replace(anchor, replacement, 1)

anchor = '''        scroll = ScrollView(requireContext())
        val lyrics = LinearLayout(requireContext()).apply {'''
replacement = '''        addText("LIEDTEXT", 13f, Color.rgb(225, 160, 96), 4)
        scroll = ScrollView(requireContext())
        val lyrics = LinearLayout(requireContext()).apply {'''
if anchor not in s:
    raise SystemExit("FEHLER: Liedtext-Scrollbereich nicht gefunden.")
if 'addText("LIEDTEXT", 13f, Color.rgb(225, 160, 96), 4)' not in s:
    s = s.replace(anchor, replacement, 1)

anchor = '''            val row = TextView(requireContext()).apply {
                text = line
                textSize = 17f'''
replacement = r'''            val chordPattern = Regex("""\[([A-H](?:#|b)?(?:maj7|maj9|m7b5|m7|m9|sus2|sus4|add9|dim7|dim|aug|7|6|5|9|11|13|m)?)\]""", RegexOption.IGNORE_CASE)
            val chordNames = chordPattern.findAll(line).map { it.groupValues[1] }.distinct().toList()
            if (chordNames.isNotEmpty()) {
                val inlineChords = LinearLayout(requireContext()).apply {
                    orientation = LinearLayout.HORIZONTAL
                    setPadding(dp(12), dp(5), dp(12), dp(0))
                }
                chordNames.forEach { chord ->
                    inlineChords.addView(label(chord, 12f, Color.rgb(255, 190, 112)).apply {
                        setPadding(dp(5), dp(2), dp(9), dp(2))
                    })
                }
                lyrics.addView(inlineChords)
            }
            val row = TextView(requireContext()).apply {
                text = chordPattern.replace(line, "").trim()
                textSize = 17f'''
if anchor not in s:
    raise SystemExit("FEHLER: Lyrics-Zeilenrenderer nicht gefunden.")
if "val chordNames = chordPattern.findAll(line)" not in s:
    s = s.replace(anchor, replacement, 1)

target.write_text(s, encoding="utf-8")
for required in [
    "card.setOnClickListener { showSong(song) }",
    'addText("AKKORDE", 13f, Color.rgb(225, 160, 96), 4)',
    'addText("LIEDTEXT", 13f, Color.rgb(225, 160, 96), 4)',
    "val chordNames = chordPattern.findAll(line)",
    "SongbookChordDiagram(requireContext()).apply { setChord(chord) }",
]:
    if required not in s:
        raise SystemExit("FEHLER: Prüfung fehlt: " + required)
print("SONGBOOK OPEN + CONTENT: PASS")
