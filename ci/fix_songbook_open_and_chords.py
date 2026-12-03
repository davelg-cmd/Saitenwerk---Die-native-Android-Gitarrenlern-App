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
            val chordRow = LinearLayout(requireContext()).apply {
                orientation = LinearLayout.HORIZONTAL
                setPadding(0, dp(4), dp(8), dp(8))
            }
            song.chords.distinct().take(24).forEach { chord ->
                val chordLabel = label(chord, 14f, Color.rgb(255, 190, 112)).apply {
                    setPadding(dp(10), dp(8), dp(10), dp(8))
                    background = android.graphics.drawable.GradientDrawable().apply {
                        setColor(Color.rgb(20, 38, 51))
                        cornerRadius = dp(12).toFloat()
                        setStroke(dp(1), Color.rgb(139, 94, 58))
                    }
                }
                chordRow.addView(chordLabel, LinearLayout.LayoutParams(
                    ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT
                ).apply { rightMargin = dp(8) })
            }
            val chordScroll = android.widget.HorizontalScrollView(requireContext()).apply {
                isHorizontalScrollBarEnabled = false
                addView(chordRow)
            }
            root.addView(chordScroll, LinearLayout.LayoutParams(-1, dp(52)))
        }

'''
if 'addText("AKKORDE", 13f, Color.rgb(225, 160, 96), 4)' not in s:
    s = s[:pos] + chord_block + s[pos:]

# Give the lyrics list a heading and explain empty extraction results.
lyrics_match = re.search(r"(?m)^\s*scroll\s*=\s*ScrollView\(requireContext\(\)\)", s[show_start:])
if not lyrics_match:
    lyrics_match = re.search(r"ScrollView\(requireContext\(\)\)", s[show_start:])
if not lyrics_match:
    raise SystemExit("FEHLER: ScrollView im Songdetail nicht gefunden.")
lyrics_pos = show_start + lyrics_match.start()
if 'addText("LIEDTEXT", 13f, Color.rgb(225, 160, 96), 4)' not in s[show_start:lyrics_pos]:
    lyrics_block = '''        addText("LIEDTEXT", 13f, Color.rgb(225, 160, 96), 4)
        if (lines.isEmpty()) {
            addText("Für diesen Song wurden keine Liedtextzeilen aus dem PDF übernommen.", 14f, Color.LTGRAY, 8)
        }
'''
    s = s[:lyrics_pos] + lyrics_block + s[lyrics_pos:]


# Render imported positioned chord markers as chord rows above their lyric line.
# The importer stores timing/position metadata as [[CHORDS:...]]; never expose
# that internal marker as visible lyric text.
if "renderSongbookLines(lines, org.json.JSONObject(), rows, scroll)" not in s:
    s = s.replace(
        "val rows = mutableListOf<TextView>()",
        "val rows = mutableListOf<View>()",
        1
    )
    s = s.replace(
        "view.setTextColor(if (index == activeLine) Color.WHITE else Color.LTGRAY)",
        "",
        1
    )
    start = s.find("        lines.forEachIndexed { index, line ->", s.find("private fun showSong("))
    end_marker = "        if (times.length() == 0 && !song.youtubeId.isNullOrBlank() && lines.isNotEmpty()) {"
    end = s.find(end_marker, start)
    if start < 0 or end < 0:
        raise SystemExit("FEHLER: Lyrics-Zeilenblock in showSong() nicht gefunden.")
    replacement = """        renderSongbookLines(lines, org.json.JSONObject(), rows, scroll) { index ->
            activeLine = index
            refreshRows()
            if (index < rows.size) {
                scroll.smoothScrollTo(0, (rows[index].top - scroll.height / 3).coerceAtLeast(0))
            }
            web?.evaluateJavascript(
                "window.seekTo && window.seekTo(" + times.optDouble(index.toString(), 0.0) + ");",
                null
            )
        }

"""
    s = s[:start] + replacement + s[end:]

checks = [
    "card.setOnClickListener { showSong(song) }",
    'addText("AKKORDE", 13f, Color.rgb(225, 160, 96), 4)',
    'addText("LIEDTEXT", 13f, Color.rgb(225, 160, 96), 4)',
]
missing = [x for x in checks if x not in s]
if missing:
    raise SystemExit("FEHLER: Validierung fehlgeschlagen: " + "; ".join(missing))
target.write_text(s, encoding="utf-8")
print("SONGBOOK OPEN + CONTENT: PASS")
