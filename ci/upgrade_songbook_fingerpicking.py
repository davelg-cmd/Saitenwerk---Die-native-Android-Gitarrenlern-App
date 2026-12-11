#!/usr/bin/env python3
"""Adds a score-aware fingerpicked accompaniment for Der Mond ist aufgegangen."""
import os
from pathlib import Path

root = Path(os.environ["PROJECT_DIR"])
rhythm_path = root / "app/src/main/java/de/saitenwerk/app/SongbookRhythmAnalyzer.kt"
ui_path = root / "app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
rhythm = rhythm_path.read_text(encoding="utf-8")
ui = ui_path.read_text(encoding="utf-8")

def replace_once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count == 1:
        return source.replace(old, new, 1)
    if count == 0 and new in source:
        return source
    raise SystemExit(f"{label}: expected one anchor or existing replacement, found {count}")

rhythm = replace_once(
    rhythm,
    '"der mond ist aufgegangen" to FolkSource("4/4", 84),',
    '"der mond ist aufgegangen" to FolkSource("4/4", 96),',
    "practice tempo"
) if '"der mond ist aufgegangen" to FolkSource("4/4", 84),' in rhythm or '"der mond ist aufgegangen" to FolkSource("4/4", 96),' in rhythm else rhythm

# Use the exact normalized title; the arrangement is not applied to arbitrary PDF songs.
method = '''    /** True only for the title whose calm 4/4 folk setting is arranged as fingerpicking. */
    fun usesMoonFingerpicking(song: SongbookSong): Boolean =
        normalize(song.title) == "der mond ist aufgegangen"

    /** Eighth-note arpeggio: bass, G, B, high-e, D, B, G, B. */
    fun fingerpickStringIndex(shape: ChordShape, step: Int): Int? {
        val bass = shape.frets.indexOfFirst { it >= 0 }
        if (bass !in 0..5) return null
        val pattern = intArrayOf(bass, 3, 4, 5, 2, 4, 3, 4)
        val preferred = pattern[((step % pattern.size) + pattern.size) % pattern.size]
        if (shape.frets.getOrNull(preferred)?.let { it >= 0 } == true) return preferred
        return intArrayOf(4, 3, 5, 2, bass).firstOrNull {
            shape.frets.getOrNull(it)?.let { fret -> fret >= 0 } == true
        }
    }

'''
if "fun usesMoonFingerpicking(" not in rhythm:
    anchor = "    fun analyze(song: SongbookSong): SongbookRhythmPlan {"
    if rhythm.count(anchor) != 1:
        raise SystemExit("SongbookRhythmAnalyzer insertion anchor missing or duplicated")
    rhythm = rhythm.replace(anchor, method + anchor, 1)

old_name = '            if (source != null) "Volkslied · Bass/Akkord" else "Einfaches Übungsmuster · Bass/Akkord",'
new_name = '''            when {
                usesMoonFingerpicking(song) -> "Volkslied · Fingerpicking"
                source != null -> "Volkslied · Bass/Akkord"
                else -> "Einfaches Übungsmuster · Bass/Akkord"
            },'''
rhythm = replace_once(rhythm, old_name, new_name, "arrangement label")

old_playback = '''            val strum = rhythmPlan.hits.firstOrNull { it.step == localStep % rhythmPlan.stepsPerBar }
            if (strum != null && lineChords.isNotEmpty()) {
                val chordIndex = (beatInLine * lineChords.size / beatsInLine.coerceAtLeast(1)).toInt().coerceIn(0, lineChords.lastIndex)
                val shape = ChordLibrary.all.firstOrNull { it.name.equals(lineChords[chordIndex], ignoreCase = true) }
                if (shape != null) GuitarAudioEngine.playBassOrChord(
                    requireContext(), shape, bassOnly = strum.bassOnly,
                    downstroke = strum.downstroke,
                    volume = if (strum.accent) 0.42f else 0.30f, fadeMs = 650L
                )
            }
'''
new_playback = '''            if (lineChords.isNotEmpty()) {
                val chordIndex = (beatInLine * lineChords.size / beatsInLine.coerceAtLeast(1)).toInt().coerceIn(0, lineChords.lastIndex)
                val shape = ChordLibrary.all.firstOrNull { it.name.equals(lineChords[chordIndex], ignoreCase = true) }
                if (shape != null && SongbookRhythmAnalyzer.usesMoonFingerpicking(song)) {
                    val pluckStep = localStep % rhythmPlan.stepsPerBar
                    val stringIndex = SongbookRhythmAnalyzer.fingerpickStringIndex(shape, pluckStep)
                    if (stringIndex != null) {
                        val bassAccent = pluckStep == 0 || pluckStep == 4
                        // Let the recorded string sample ring naturally; no short fade/stop that creates clicks.
                        GuitarAudioEngine.playString(
                            requireContext(), stringIndex, shape.frets[stringIndex],
                            if (bassAccent) 0.44f else 0.27f
                        )
                    }
                } else {
                    val strum = rhythmPlan.hits.firstOrNull { it.step == localStep % rhythmPlan.stepsPerBar }
                    if (strum != null && shape != null) GuitarAudioEngine.playBassOrChord(
                        requireContext(), shape, bassOnly = strum.bassOnly,
                        downstroke = strum.downstroke,
                        volume = if (strum.accent) 0.42f else 0.30f, fadeMs = 650L
                    )
                }
            }
'''
ui = replace_once(ui, old_playback, new_playback, "song playback arrangement")

rhythm_path.write_text(rhythm, encoding="utf-8")
ui_path.write_text(ui, encoding="utf-8")

checks = {
    "title-specific arrangement": "normalize(song.title) == \"der mond ist aufgegangen\"" in rhythm,
    "96 BPM practice value": '"der mond ist aufgegangen" to FolkSource("4/4", 96)' in rhythm,
    "eight-note fingerpicking pattern": "intArrayOf(bass, 3, 4, 5, 2, 4, 3, 4)" in rhythm,
    "natural sample decay": "GuitarAudioEngine.playString(" in ui and "playStringForDuration" not in ui[ui.find("usesMoonFingerpicking(song)"):ui.find("applyVideoTime(songPositionSeconds")],
    "legacy accompaniment preserved": "GuitarAudioEngine.playBassOrChord(" in ui,
    "only one helper": rhythm.count("fun usesMoonFingerpicking(") == 1 and rhythm.count("fun fingerpickStringIndex(") == 1,
}
failed = [name for name, ok in checks.items() if not ok]
if failed:
    raise SystemExit("FINGER-PICKING VALIDATION FAILED: " + ", ".join(failed))
print("SONGBOOK FINGERPICKING: PASS – title-specific 4/4 arpeggio, 96 BPM practice tempo, natural string decay, and legacy PDF accompaniment retained.")
