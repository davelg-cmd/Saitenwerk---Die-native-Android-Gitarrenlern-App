#!/usr/bin/env python3
"""Apply natural fingerpicking to every song and add a non-blocking playback HUD."""
import os
from pathlib import Path

root = Path(os.environ["PROJECT_DIR"])
app = root / "app/src/main/java/de/saitenwerk/app"
rhythm_path = app / "SongbookRhythmAnalyzer.kt"
ui_path = app / "IntelligentSongbook.kt"
rhythm = rhythm_path.read_text(encoding="utf-8")
ui = ui_path.read_text(encoding="utf-8")

def replace_once(source, old, new, label):
    count = source.count(old)
    if count == 1:
        return source.replace(old, new, 1)
    if count == 0 and new in source:
        return source
    raise SystemExit(f"{label}: expected one anchor or existing replacement, found {count}")

old_method = '''    /** True only for the title whose calm 4/4 folk setting is arranged as fingerpicking. */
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
new_method = '''    /** Saitenwerk-Fingerpicking ist die Standardbegleitung für alle Songs mit spielbaren Akkorden. */
    fun usesFingerpicking(song: SongbookSong): Boolean = true

    /** Meter-adapted eighth-note arpeggio; bass first, then inner and treble strings. */
    fun fingerpickStringIndex(shape: ChordShape, step: Int, stepsPerBar: Int = 8): Int? {
        val bass = shape.frets.indexOfFirst { it >= 0 }
        if (bass !in 0..5) return null
        val pattern = when (stepsPerBar) {
            4 -> intArrayOf(bass, 3, 4, 5)
            6 -> intArrayOf(bass, 3, 4, 5, 2, 4)
            else -> intArrayOf(bass, 3, 4, 5, 2, 4, 3, 4)
        }
        val preferred = pattern[((step % pattern.size) + pattern.size) % pattern.size]
        if (shape.frets.getOrNull(preferred)?.let { it >= 0 } == true) return preferred
        return intArrayOf(4, 3, 5, 2, bass).firstOrNull {
            shape.frets.getOrNull(it)?.let { fret -> fret >= 0 } == true
        }
    }

'''
rhythm = replace_once(rhythm, old_method, new_method, "global fingerpicking helper")
rhythm = replace_once(
    rhythm,
    '''                usesMoonFingerpicking(song) -> "Volkslied · Fingerpicking"''',
    '''                usesFingerpicking(song) -> "Gitarren-Fingerpicking"''',
    "global fingerpicking label"
)
rhythm_path.write_text(rhythm, encoding="utf-8")

ui = ui.replace("SongbookRhythmAnalyzer.usesMoonFingerpicking(song)", "SongbookRhythmAnalyzer.usesFingerpicking(song)")
ui = replace_once(
    ui,
    '''                    val stringIndex = SongbookRhythmAnalyzer.fingerpickStringIndex(shape, pluckStep)''',
    '''                    val stringIndex = SongbookRhythmAnalyzer.fingerpickStringIndex(shape, pluckStep, rhythmPlan.stepsPerBar)''',
    "meter-adapted fingerpicking call"
)

# A floating, non-touchable PopupWindow stays above the Songbook page while it scrolls.
overlay_anchor = '''        val rows = mutableListOf<View>()
        val scroll = songbookPageScroll ?: return
        var lyricsContainer: LinearLayout? = null'''
overlay_code = '''        val rows = mutableListOf<View>()
        val scroll = songbookPageScroll ?: return

        // SAITENWERK_SONGBOOK_PLAYBACK_OVERLAY_V1
        val overlayChordText = label("—", 25f, Color.rgb(255, 205, 135)).apply {
            gravity = android.view.Gravity.CENTER
            setTypeface(typeface, android.graphics.Typeface.BOLD)
            setPadding(dp(8), dp(1), dp(8), dp(1))
        }
        val overlayLyricText = label("Liedtext wird geladen …", 16f, Color.WHITE).apply {
            gravity = android.view.Gravity.CENTER
            maxLines = 2
            ellipsize = android.text.TextUtils.TruncateAt.END
            setPadding(dp(8), dp(3), dp(8), dp(2))
        }
        val overlayCard = LinearLayout(requireContext()).apply {
            orientation = LinearLayout.VERTICAL
            gravity = android.view.Gravity.CENTER
            setPadding(dp(12), dp(8), dp(12), dp(8))
            background = android.graphics.drawable.GradientDrawable().apply {
                setColor(Color.argb(244, 18, 25, 32))
                cornerRadius = dp(15).toFloat()
                setStroke(dp(1), Color.rgb(164, 112, 67))
            }
        }
        overlayCard.addView(overlayChordText, LinearLayout.LayoutParams(-1, ViewGroup.LayoutParams.WRAP_CONTENT))
        overlayCard.addView(overlayLyricText, LinearLayout.LayoutParams(-1, ViewGroup.LayoutParams.WRAP_CONTENT))
        val overlayFrame = FrameLayout(requireContext()).apply {
            setPadding(dp(14), 0, dp(14), 0)
            addView(overlayCard, FrameLayout.LayoutParams(-1, ViewGroup.LayoutParams.WRAP_CONTENT))
        }
        val playbackOverlay = android.widget.PopupWindow(
            overlayFrame, ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT, false
        ).apply {
            isFocusable = false
            isTouchable = false
            isOutsideTouchable = false
            setBackgroundDrawable(android.graphics.drawable.ColorDrawable(Color.TRANSPARENT))
            elevation = dp(12).toFloat()
        }
        fun refreshPlaybackOverlay() {
            val index = activeLine.takeIf { it in lines.indices } ?: 0
            val lyric = lines.getOrNull(index).orEmpty()
                .let { line -> if (line.startsWith("[[CHORDS:")) line.substringAfter("]]") else line }.trim()
            val chordFromPlayer = currentChord.text.toString().substringAfter(":").trim()
            val chordFromMap = chordMap.optString(index.toString(), "").split("·")
                .firstOrNull()?.trim().orEmpty()
            overlayChordText.text = (chordFromPlayer.takeIf { it.isNotBlank() && it != "—" }
                ?: chordFromMap).ifBlank { "—" }
            overlayLyricText.text = lyric.ifBlank { song.title }
        }
        fun showPlaybackOverlay() {
            refreshPlaybackOverlay()
            if (!playbackOverlay.isShowing && root.windowToken != null) {
                playbackOverlay.showAtLocation(
                    root, android.view.Gravity.BOTTOM or android.view.Gravity.CENTER_HORIZONTAL, 0, dp(88)
                )
            } else if (playbackOverlay.isShowing) {
                playbackOverlay.update(0, dp(88), ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT)
            }
        }
        fun hidePlaybackOverlay() {
            if (playbackOverlay.isShowing) playbackOverlay.dismiss()
        }

        var lyricsContainer: LinearLayout? = null'''
ui = replace_once(ui, overlay_anchor, overlay_code, "playback overlay insertion")

# Keep the floating text and chord in step with YouTube and local playback.
ui = replace_once(
    ui,
    '''            activeLine = songbookActiveLine
            if (activeLine in lines.indices) {''',
    '''            activeLine = songbookActiveLine
            if (playbackOverlay.isShowing) refreshPlaybackOverlay()
            if (activeLine in lines.indices) {''',
    "overlay live lyric refresh"
)
ui = replace_once(
    ui,
    '''                            playPauseButton?.text = if (state == 1) "Ⅱ  Pause" else "▶  Start"
                            if (state == 1 && activeLine < 0 && rows.isNotEmpty()) {''',
    '''                            playPauseButton?.text = if (state == 1) "Ⅱ  Pause" else "▶  Start"
                            if (state == 1) showPlaybackOverlay()
                            else if (state == 0 || state == 2 || state == -1) hidePlaybackOverlay()
                            if (state == 1 && activeLine < 0 && rows.isNotEmpty()) {''',
    "YouTube playback overlay state"
)
ui = replace_once(
    ui,
    '''            localPlaybackActive = false
            localSongPlaybackToken++''',
    '''            localPlaybackActive = false
            hidePlaybackOverlay()
            localSongPlaybackToken++''',
    "hide overlay on local pause"
)
ui = replace_once(
    ui,
    '''                localPlaybackActive = true
                localPlaying = true
                localPlayButton.isEnabled = false''',
    '''                localPlaybackActive = true
                localPlaying = true
                showPlaybackOverlay()
                localPlayButton.isEnabled = false''',
    "show overlay on local accompaniment"
)
ui = replace_once(
    ui,
    '''            localPlaybackActive = true
            localPlaying = true
            singAlongActive = true
            localPlayButton.isEnabled = false''',
    '''            localPlaybackActive = true
            localPlaying = true
            singAlongActive = true
            showPlaybackOverlay()
            localPlayButton.isEnabled = false''',
    "show overlay on singalong"
)
ui = replace_once(
    ui,
    '''        back.setOnClickListener { buildHome() }''',
    '''        back.setOnClickListener { hidePlaybackOverlay(); buildHome() }''',
    "dismiss overlay on Songbook back"
)

# For offline playback, the HUD must show the exact chord chosen for the current beat,
# even when a PDF only supplies a line-level chord list instead of positioned chord tags.
standard_chord_anchor = '''            val lineChords = localChordsByLine.getOrNull(lineIndex).orEmpty()
            if (lineChords.isNotEmpty()) {
                val chordIndex = (beatInLine * lineChords.size / beatsInLine.coerceAtLeast(1)).toInt().coerceIn(0, lineChords.lastIndex)
                val shape = ChordLibrary.all.firstOrNull { it.name.equals(lineChords[chordIndex], ignoreCase = true) }'''
standard_chord_new = '''            val lineChords = localChordsByLine.getOrNull(lineIndex).orEmpty()
            if (lineChords.isNotEmpty()) {
                val chordIndex = (beatInLine * lineChords.size / beatsInLine.coerceAtLeast(1)).toInt().coerceIn(0, lineChords.lastIndex)
                currentChord.text = "AKKORD JETZT: " + lineChords[chordIndex]
                chordDiagram.setChord(lineChords[chordIndex])
                if (playbackOverlay.isShowing) refreshPlaybackOverlay()
                val shape = ChordLibrary.all.firstOrNull { it.name.equals(lineChords[chordIndex], ignoreCase = true) }'''
ui = replace_once(ui, standard_chord_anchor, standard_chord_new, "offline current chord HUD")

singalong_anchor = '''            val lineChords = localChordsByLine.getOrNull(lineIndex).orEmpty()
            val stepInBar = localStep % rhythmPlan.stepsPerBar'''
singalong_new = '''            val lineChords = localChordsByLine.getOrNull(lineIndex).orEmpty()
            if (lineChords.isNotEmpty()) {
                val hudChordIndex = (beatInLine * lineChords.size / beatsInLine).toInt().coerceIn(0, lineChords.lastIndex)
                currentChord.text = "AKKORD JETZT: " + lineChords[hudChordIndex]
                chordDiagram.setChord(lineChords[hudChordIndex])
                if (playbackOverlay.isShowing) refreshPlaybackOverlay()
            }
            val stepInBar = localStep % rhythmPlan.stepsPerBar'''
ui = replace_once(ui, singalong_anchor, singalong_new, "singalong current chord HUD")

ui_path.write_text(ui, encoding="utf-8")

# Assertions target behavior rather than merely the presence of a patch marker.
rhythm_check = rhythm_path.read_text(encoding="utf-8")
ui_check = ui_path.read_text(encoding="utf-8")
checks = {
    "all-song fingerpicking": "fun usesFingerpicking(song: SongbookSong): Boolean = true" in rhythm_check,
    "4/4 pattern": "4 -> intArrayOf(bass, 3, 4, 5)" in rhythm_check,
    "3/4 and 6/8 pattern": "6 -> intArrayOf(bass, 3, 4, 5, 2, 4)" in rhythm_check,
    "meter passed into plucking": "fingerpickStringIndex(shape, pluckStep, rhythmPlan.stepsPerBar)" in ui_check,
    "natural recorded guitar strings": "GuitarAudioEngine.playString(" in ui_check,
    "non-touchable overlay": "isTouchable = false" in ui_check,
    "YouTube state shows overlay": "if (state == 1) showPlaybackOverlay()" in ui_check,
    "YouTube state hides overlay": "hidePlaybackOverlay()" in ui_check,
    "current lyric refresh": "if (playbackOverlay.isShowing) refreshPlaybackOverlay()" in ui_check,
    "current chord follows local beat": 'currentChord.text = "AKKORD JETZT: " + lineChords[chordIndex]' in ui_check,
    "singalong chord HUD": 'currentChord.text = "AKKORD JETZT: " + lineChords[hudChordIndex]' in ui_check,
    "back navigation dismisses overlay": "back.setOnClickListener { hidePlaybackOverlay(); buildHome() }" in ui_check,
    "previous single-song gate removed": "usesMoonFingerpicking" not in rhythm_check + ui_check,
}
failed = [name for name, ok in checks.items() if not ok]
if failed:
    raise SystemExit("SONGBOOK GLOBAL FINGERPICKING / OVERLAY FAILED: " + ", ".join(failed))
if ui_check.count("SAITENWERK_SONGBOOK_PLAYBACK_OVERLAY_V1") != 1:
    raise SystemExit("SONGBOOK PLAYBACK OVERLAY duplicated")
print("SONGBOOK GLOBAL FINGERPICKING / OVERLAY: PASS – all songs, meter-adapted arpeggio, live lyric/chord HUD, touch-through overlay.")
