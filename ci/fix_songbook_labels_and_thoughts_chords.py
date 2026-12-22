#!/usr/bin/env python3
"""Clarify song controls and correct the score-based chords for Die Gedanken sind frei."""
import os
from pathlib import Path

path = Path(os.environ["PROJECT_DIR"]) / "app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
s = path.read_text(encoding="utf-8")

old_seed = '""",listOf("C", "G7", "G", "F"),"SsW-6Klbyto",95),'
new_seed = '""",listOf("C", "G7", "E7", "Am", "F"),"SsW-6Klbyto",95),'
if old_seed in s:
    s = s.replace(old_seed, new_seed, 1)
elif new_seed not in s:
    print("THOUGHTS SONG: catalog seed differs from the legacy anchor; the explicit line-by-line progression below remains authoritative")

old_map = '''        val chordMap = org.json.JSONObject().apply {
            lines.forEachIndexed { index, line ->
                val match = Regex("""^\\[\\[CHORDS:([^]]+)]]""").find(line)
                val chordNames = match?.groupValues?.getOrNull(1)?.split(",")
                    ?.map { it.substringBefore("@").trim() }?.filter { it.isNotBlank() }.orEmpty()
                if (chordNames.isNotEmpty()) put(index.toString(), chordNames.joinToString(" · "))
            }
        }
        val visibleSongChords = (song.chords + lines.flatMap { line ->
            Regex("""^\\[\\[CHORDS:([^]]+)]]""").find(line)?.groupValues?.getOrNull(1)
                ?.split(",")?.map { it.substringBefore("@").trim() }.orEmpty()
        }).filter { it.isNotBlank() }.distinct()'''
new_map = '''        val chordMap = org.json.JSONObject().apply {
            lines.forEachIndexed { index, line ->
                val match = Regex("""^\\[\\[CHORDS:([^]]+)]]""").find(line)
                val chordNames = match?.groupValues?.getOrNull(1)?.split(",")
                    ?.map { it.substringBefore("@").trim() }?.filter { it.isNotBlank() }.orEmpty()
                if (chordNames.isNotEmpty()) put(index.toString(), chordNames.joinToString(" · "))
            }
        }
        val isGedankenSindFrei = song.title.trim().equals("Die Gedanken sind frei", ignoreCase = true)
        val gedankenChordProgression = listOf(
            // CC0 C-major score: C | G7 | C | C-G7-C | E7-Am | G7-C | F | C-G7-C.
            listOf("C"), listOf("G7"), listOf("C"), listOf("C", "G7", "C"),
            listOf("E7", "Am"), listOf("G7", "C"), listOf("F"), listOf("C", "G7", "C"),
            // The same eight-line melody/harmony is repeated for stanza two.
            listOf("C"), listOf("G7"), listOf("C"), listOf("C", "G7", "C"),
            listOf("E7", "Am"), listOf("G7", "C"), listOf("F"), listOf("C", "G7", "C")
        )
        if (isGedankenSindFrei) {
            chordMap.keys().asSequence().toList().forEach { chordMap.remove(it) }
            gedankenChordProgression.forEachIndexed { index, chordNames ->
                if (index in lines.indices) chordMap.put(index.toString(), chordNames.joinToString(" · "))
            }
        }
        val visibleSongChords = if (isGedankenSindFrei) {
            listOf("C", "G7", "E7", "Am", "F")
        } else (song.chords + lines.flatMap { line ->
            Regex("""^\\[\\[CHORDS:([^]]+)]]""").find(line)?.groupValues?.getOrNull(1)
                ?.split(",")?.map { it.substringBefore("@").trim() }.orEmpty()
        }).filter { it.isNotBlank() }.distinct()'''
if old_map in s:
    s = s.replace(old_map, new_map, 1)
elif "val gedankenChordProgression = listOf(" not in s:
    raise SystemExit("THOUGHTS SONG: chord map anchor mismatch")

old_line_chords = '''            when {
                positioned.isNotEmpty() -> positioned
                fallback.isNotEmpty() -> fallback
                song.chords.isNotEmpty() -> listOf(song.chords[(lineIndex / 2).coerceAtMost(song.chords.lastIndex)])
                else -> listOf(listOf("C", "Am", "F", "G")[lineIndex % 4])
            }'''
new_line_chords = '''            when {
                isGedankenSindFrei -> gedankenChordProgression.getOrNull(lineIndex).orEmpty()
                positioned.isNotEmpty() -> positioned
                fallback.isNotEmpty() -> fallback
                song.chords.isNotEmpty() -> listOf(song.chords[(lineIndex / 2).coerceAtMost(song.chords.lastIndex)])
                else -> listOf(listOf("C", "Am", "F", "G")[lineIndex % 4])
            }'''
if old_line_chords in s:
    s = s.replace(old_line_chords, new_line_chords, 1)
elif "isGedankenSindFrei -> gedankenChordProgression.getOrNull(lineIndex).orEmpty()" not in s:
    raise SystemExit("THOUGHTS SONG: line chord priority anchor mismatch")

old_controls = '''        val localControls = LinearLayout(requireContext()).apply { orientation = LinearLayout.HORIZONTAL }
        val localPlayButton = button("▶  Begleitung")
        val localStopButton = button("■  Stopp")
        // Sing-along playback is a chordal guitar accompaniment, not a solo-note score.
        val hasSingAlongChords = song.chords.isNotEmpty() || visibleSongChords.isNotEmpty()
        val localMelodyScore = SongbookMelodyGenerator.findOriginalScore(song.title)
        val localMelodyButton = localMelodyScore?.let { button("♪  Zupfmelodie") }
        val localSingAlongButton = if (hasSingAlongChords) button("♪  Mitsingen") else null
        fun addSongControl(control: android.widget.Button, first: Boolean) {
            localControls.addView(control, LinearLayout.LayoutParams(0, dp(48), 1f).apply {
                if (!first) leftMargin = dp(3)
                rightMargin = dp(3)
            })
        }
        addSongControl(localPlayButton, true)
        localMelodyButton?.let { addSongControl(it, false) }
        localSingAlongButton?.let { addSongControl(it, false) }
        addSongControl(localStopButton, false)'''
new_controls = '''        // SAITENWERK_SONGBOOK_CLEAR_CONTROL_LABELS_V1
        val localControls = LinearLayout(requireContext()).apply { orientation = LinearLayout.VERTICAL }
        val localPlayButton = button("▶  Akkordbegleitung")
        val localStopButton = button("■  Stopp")
        val hasSingAlongChords = song.chords.isNotEmpty() || visibleSongChords.isNotEmpty()
        val localMelodyScore = SongbookMelodyGenerator.findOriginalScore(song.title)
        val localMelodyButton = localMelodyScore?.let { button("♪  Originalmelodie zupfen") }
        val localSingAlongButton = if (hasSingAlongChords) button("♪  Gesang mit Akkorden") else null
        val songControlButtons = listOfNotNull(localPlayButton, localMelodyButton, localSingAlongButton, localStopButton)
        songControlButtons.chunked(2).forEachIndexed { rowIndex, rowButtons ->
            val row = LinearLayout(requireContext()).apply { orientation = LinearLayout.HORIZONTAL }
            rowButtons.forEach { control ->
                row.addView(control, LinearLayout.LayoutParams(0, dp(50), 1f).apply {
                    leftMargin = dp(3)
                    rightMargin = dp(3)
                })
            }
            localControls.addView(row, LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT
            ).apply { if (rowIndex > 0) topMargin = dp(6) })
        }'''
if old_controls in s:
    s = s.replace(old_controls, new_controls, 1)
elif "SAITENWERK_SONGBOOK_CLEAR_CONTROL_LABELS_V1" not in s:
    raise SystemExit("SONG CONTROLS: layout anchor mismatch")

for old, new in [
    ('"♪  Zupfmelodie"', '"♪  Original zupfen"'),
    ('"Ⅱ  Melodie"', '"Ⅱ  Original zupfen"'),
    ('"♪  Melodie"', '"♪  Original zupfen"'),
    ('"♪  Mitsingen"', '"♪  Akkorde zum Gesang"'),
    ('"…  Mitsingen"', '"…  Akkorde zum Gesang"'),
    ('"Ⅱ  Mitsingen"', '"Ⅱ  Akkorde zum Gesang"'),
    ('"♪  Original zupfen"', '"♪  Originalmelodie zupfen"'),
    ('"Ⅱ  Original zupfen"', '"Ⅱ  Originalmelodie zupfen"'),
    ('"♪  Akkorde zum Gesang"', '"♪  Gesang mit Akkorden"'),
    ('"Ⅱ  Akkorde zum Gesang"', '"Ⅱ  Gesang mit Akkorden"'),
    ('"Sing-along pausiert."', '"Gesangsbegleitung pausiert."'),
    ('"Sing-along-Begleitung abgeschlossen."', '"Gesangsbegleitung abgeschlossen."'),
    ('"Mitsingen · Zeile "', '"Gesangsbegleitung · Zeile "'),
    ('"Sing-along · Akkordbegleitung · "', '"Gesangsbegleitung · Akkorde · "')
]:
    s = s.replace(old, new)

checks = {
    "line chord progression": "gedankenChordProgression.forEachIndexed" in s,
    "E7 and Am transitions": 'listOf("E7", "Am")' in s,
    "final C cadence": 'listOf("C", "G7", "C")' in s,
    "correct chord set, no F7": 'listOf("C", "G7", "E7", "Am", "F")' in s,
    "clear rhythm label": 'button("▶  Akkordbegleitung")' in s,
    "clear original melody label": 'button("♪  Originalmelodie zupfen")' in s,
    "clear sing-along label": 'button("♪  Gesang mit Akkorden")' in s,
    "two-row phone layout": "songControlButtons.chunked(2)" in s,
    "original note score retained": "score.notes.forEach" in s,
    "chordal sing-along retained": "GuitarAudioEngine.playChord(" in s
}
missing = [name for name, ok in checks.items() if not ok]
if missing:
    raise SystemExit("SONGBOOK LABEL/CHORD VALIDATION FAILED: " + ", ".join(missing))
path.write_text(s, encoding="utf-8")
print("SONGBOOK LABEL/CHORD FIX: PASS – clear two-row controls and line-specific C-major chord progression.")
