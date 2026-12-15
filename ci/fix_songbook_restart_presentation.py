from pathlib import Path
import os

root = Path(os.environ["PROJECT_DIR"])
path = root / "app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
source = path.read_text(encoding="utf-8")

old = '''                    val lyricRowsReady = overlayLyricViews.isNotEmpty() &&
                        overlayLyricViews.all { it.isLaidOut && it.height > 0 }
                    val presentationReady = playbackOverlay.isShowing &&
                        overlayFrame.isLaidOut && overlayFrame.width > 0 && overlayFrame.height > 0 &&
                        overlayLyricScroller.isLaidOut && overlayLyricScroller.height > 0 &&
                        lyricRowsReady'''
new = '''                    // A long LinearLayout inside a ScrollView may not report every
                    // off-screen lyric row as laid out immediately after PopupWindow
                    // dismissal/re-show. Only the visible presentation and first lyric
                    // row are required before audio starts; waiting for every row can
                    // time out after switching accompaniment modes.
                    val firstLyricRowReady = overlayLyricViews.firstOrNull()?.let {
                        it.isLaidOut && it.height > 0
                    } == true
                    val lyricRowsReady = overlayLyricStack.height > 0 && firstLyricRowReady
                    val presentationReady = playbackOverlay.isShowing &&
                        overlayFrame.isLaidOut && overlayFrame.width > 0 && overlayFrame.height > 0 &&
                        overlayLyricScroller.isLaidOut && overlayLyricScroller.height > 0 &&
                        lyricRowsReady'''
if source.count(old) == 0 and new in source:
    pass
elif source.count(old) != 1:
    raise SystemExit(f"presentation readiness anchor expected once, found {source.count(old)}")
else:
    source = source.replace(old, new, 1)

old2 = '''                    val shape = ChordLibrary.all.firstOrNull { it.name.equals(canonicalChord, ignoreCase = true) }
                    if (shape != null && SongbookRhythmAnalyzer.usesFingerpicking(song)) {
                        val stringIndex = SongbookRhythmAnalyzer.fingerpickStringIndex(shape, stepInBar, rhythmPlan.stepsPerBar)
                        if (stringIndex != null) {
                            val bassAccent = stepInBar == 0 || stepInBar == 4
                            GuitarAudioEngine.playString(
                                requireContext(), stringIndex, shape.frets[stringIndex],
                                if (bassAccent) 0.44f else 0.27f
                            )
                        }
                    } else {
                        val strum = rhythmPlan.hits.firstOrNull { it.step == stepInBar }
                        if (strum != null && shape != null) GuitarAudioEngine.playBassOrChord(
                            requireContext(), shape, bassOnly = strum.bassOnly,
                            downstroke = strum.downstroke,
                            volume = if (strum.accent) 0.42f else 0.30f, fadeMs = 650L
                        )
                    }'''
new2 = '''                    val shape = ChordLibrary.all.firstOrNull {
                        SongbookRhythmAnalyzer.canonicalChordName(it.name).equals(canonicalChord, ignoreCase = true)
                    } ?: ChordLibrary.all.firstOrNull {
                        it.name.equals(lineChords[chordIndex], ignoreCase = true)
                    }
                    if (shape != null && SongbookRhythmAnalyzer.usesFingerpicking(song)) {
                        val stringIndex = SongbookRhythmAnalyzer.fingerpickStringIndex(shape, stepInBar, rhythmPlan.stepsPerBar)
                        if (stringIndex != null) {
                            val bassAccent = stepInBar == 0 || stepInBar == 4
                            GuitarAudioEngine.playString(
                                requireContext(), stringIndex, shape.frets[stringIndex],
                                if (bassAccent) 0.44f else 0.27f
                            )
                        } else {
                            // A playable chord must still sound even if a custom voicing
                            // has no string at the preferred picking position.
                            GuitarAudioEngine.playChord(requireContext(), shape, downstroke = true, volume = 0.34f)
                        }
                    } else {
                        val strum = rhythmPlan.hits.firstOrNull { it.step == stepInBar }
                        if (shape != null && strum != null) GuitarAudioEngine.playBassOrChord(
                            requireContext(), shape, bassOnly = strum.bassOnly,
                            downstroke = strum.downstroke,
                            volume = if (strum.accent) 0.42f else 0.30f, fadeMs = 650L
                        )
                    }'''
if source.count(old2) == 0 and new2 in source:
    pass
elif source.count(old2) != 1:
    raise SystemExit(f"accompaniment chord lookup anchor expected once, found {source.count(old2)}")
else:
    source = source.replace(old2, new2, 1)

marker = "// SAITENWERK_SONGBOOK_RESTART_PRESENTATION_AUDIO_FALLBACK_V1"
if marker not in source:
    source += chr(10) + marker + chr(10)

checks = {
    "no all-rows layout wait": "overlayLyricViews.all { it.isLaidOut && it.height > 0 }" not in source,
    "first visible lyric row required": "overlayLyricViews.firstOrNull()?.let" in source,
    "lyric stack readiness checked": "overlayLyricStack.height > 0 && firstLyricRowReady" in source,
    "canonical chord voicing lookup": "SongbookRhythmAnalyzer.canonicalChordName(it.name).equals(canonicalChord" in source,
    "raw chord fallback": "it.name.equals(lineChords[chordIndex], ignoreCase = true)" in source,
    "picking fallback chord sound": "GuitarAudioEngine.playChord(requireContext(), shape, downstroke = true, volume = 0.34f)" in source,
    "patch marker": marker in source,
}
failed = [name for name, ok in checks.items() if not ok]
if failed:
    raise SystemExit("SONGBOOK RESTART AUDIO/PRESENTATION VALIDATION FAILED: " + ", ".join(failed))

path.write_text(source, encoding="utf-8")
print("SONGBOOK RESTART AUDIO/PRESENTATION: PASS")
print("Overlay readiness now waits for the visible lyric row instead of every off-screen row; accompaniment resolves canonical chord voicings and has a playable fallback.")
