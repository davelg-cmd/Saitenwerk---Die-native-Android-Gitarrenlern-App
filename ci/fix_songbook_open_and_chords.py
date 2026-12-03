#!/usr/bin/env python3
from pathlib import Path
import os
import re

root = Path(os.environ["PROJECT_DIR"])
target = root / "app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
if not target.is_file():
    raise SystemExit("FEHLER: IntelligentSongbook.kt fehlt.")
s = target.read_text(encoding="utf-8")

# Expand the song cards and make their visible surface open the song.
if "card.setOnClickListener { showSong(song) }" not in s:
    old = '''                val open = button("Song öffnen  ›").apply { tag = "saitenwerk-primary"; setOnClickListener { showSong(song) } }
                card.addView(open, LinearLayout.LayoutParams(-1, dp(44).toInt().toInt().toInt()).apply { topMargin = dp(12).toInt() })
                content.addView(card, LinearLayout.LayoutParams(-1, dp(150).toInt().toInt().toInt()).apply { bottomMargin = dp(9).toInt() })'''
    if old not in s:
        raise SystemExit("FEHLER: Songkarten-Aufbau nicht gefunden.")
    new = '''                val open = button("Song öffnen  ›").apply { tag = "saitenwerk-primary"; setOnClickListener { showSong(song) } }
                card.addView(open, LinearLayout.LayoutParams(-1, dp(44).toInt().toInt().toInt()).apply { topMargin = dp(12).toInt() })
                card.isClickable = true
                card.isFocusable = true
                card.setOnClickListener { showSong(song) }
                top.setOnClickListener { showSong(song) }
                meta.setOnClickListener { showSong(song) }
                content.addView(card, LinearLayout.LayoutParams(-1, ViewGroup.LayoutParams.WRAP_CONTENT).apply { bottomMargin = dp(9).toInt() })'''
    s = s.replace(old, new, 1)

# Insert at the real YouTube conditional inside showSong(). This is a stable,
# verified anchor from the current source, unlike title formatting blocks.
show_start = s.find("private fun showSong(")
if show_start < 0:
    raise SystemExit("FEHLER: showSong() nicht gefunden.")
# Anchor the chord UI immediately after the artist line in showSong().
show_lines = s[show_start:].splitlines(keepends=True)
artist_offset = 0
for line in show_lines:
    if "addText(song.artist," in line:
        artist_offset += len(line)
        break
    artist_offset += len(line)
else:
    raise SystemExit("FEHLER: Künstlerzeile im Songdetail nicht gefunden.")
pos = show_start + artist_offset

chord_block = '''        // Akkorde aus dem importierten Song direkt in der Songansicht anzeigen.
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

'''
if 'addText("AKKORDE", 13f, Color.rgb(225, 160, 96), 4)' not in s:
    s = s[:pos] + chord_block + s[pos:]

# Give the lyrics list a heading and explain empty extraction results.
lyrics_anchor = "        scroll = ScrollView(requireContext())"
lyrics_pos = s.find(lyrics_anchor, show_start)
if lyrics_pos < 0:
    raise SystemExit("FEHLER: ScrollView im Songdetail nicht gefunden.")
if 'addText("LIEDTEXT", 13f, Color.rgb(225, 160, 96), 4)' not in s[show_start:lyrics_pos]:
    lyrics_block = '''        addText("LIEDTEXT", 13f, Color.rgb(225, 160, 96), 4)
        if (lines.isEmpty()) {
            addText("Für diesen Song wurden keine Liedtextzeilen aus dem PDF übernommen.", 14f, Color.LTGRAY, 8)
        }
'''
    s = s[:lyrics_pos] + lyrics_block + s[lyrics_pos:]

# Strip inline chord tokens from lyrics and show them as copper chord labels.
row_anchor = "            val row = TextView(requireContext()).apply {\n                text = line\n                textSize = 17f"
if "val inlineChords = chordPattern.findAll(line)" not in s:
    if row_anchor not in s:
        raise SystemExit("FEHLER: Lyrics-Zeilenrenderer nicht gefunden.")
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
    s = s.replace(row_anchor, row_replacement, 1)

checks = [
    "card.setOnClickListener { showSong(song) }",
    'addText("AKKORDE", 13f, Color.rgb(225, 160, 96), 4)',
    'addText("LIEDTEXT", 13f, Color.rgb(225, 160, 96), 4)',
    "val inlineChords = chordPattern.findAll(line)",
    "SongbookChordDiagram(requireContext()).apply { setChord(chord) }",
]
missing = [x for x in checks if x not in s]
if missing:
    raise SystemExit("FEHLER: Validierung fehlgeschlagen: " + "; ".join(missing))
target.write_text(s, encoding="utf-8")
print("SONGBOOK OPEN + CONTENT: PASS")
, s[show_start:])
if not artist_match:
    raise SystemExit("FEHLER: Künstlerzeile im Songdetail nicht gefunden.")
pos = show_start + artist_match.end()
if pos < len(s) and s[pos] == "\\n":
    pos += 1
chord_block = '''        // Akkorde aus dem importierten Song direkt in der Songansicht anzeigen.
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

'''
if 'addText("AKKORDE", 13f, Color.rgb(225, 160, 96), 4)' not in s:
    s = s[:pos] + chord_block + s[pos:]

# Give the lyrics list a heading and explain empty extraction results.
lyrics_anchor = "        scroll = ScrollView(requireContext())"
lyrics_pos = s.find(lyrics_anchor, show_start)
if lyrics_pos < 0:
    raise SystemExit("FEHLER: ScrollView im Songdetail nicht gefunden.")
if 'addText("LIEDTEXT", 13f, Color.rgb(225, 160, 96), 4)' not in s[show_start:lyrics_pos]:
    lyrics_block = '''        addText("LIEDTEXT", 13f, Color.rgb(225, 160, 96), 4)
        if (lines.isEmpty()) {
            addText("Für diesen Song wurden keine Liedtextzeilen aus dem PDF übernommen.", 14f, Color.LTGRAY, 8)
        }
'''
    s = s[:lyrics_pos] + lyrics_block + s[lyrics_pos:]

# Strip inline chord tokens from lyrics and show them as copper chord labels.
row_anchor = "            val row = TextView(requireContext()).apply {\n                text = line\n                textSize = 17f"
if "val inlineChords = chordPattern.findAll(line)" not in s:
    if row_anchor not in s:
        raise SystemExit("FEHLER: Lyrics-Zeilenrenderer nicht gefunden.")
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
    s = s.replace(row_anchor, row_replacement, 1)

checks = [
    "card.setOnClickListener { showSong(song) }",
    'addText("AKKORDE", 13f, Color.rgb(225, 160, 96), 4)',
    'addText("LIEDTEXT", 13f, Color.rgb(225, 160, 96), 4)',
    "val inlineChords = chordPattern.findAll(line)",
    "SongbookChordDiagram(requireContext()).apply { setChord(chord) }",
]
missing = [x for x in checks if x not in s]
if missing:
    raise SystemExit("FEHLER: Validierung fehlgeschlagen: " + "; ".join(missing))
target.write_text(s, encoding="utf-8")
print("SONGBOOK OPEN + CONTENT: PASS")
