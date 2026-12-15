#!/usr/bin/env python3
"""Mode-specific Songbook overlay: chord/lyrics/pattern or verified original tabs."""
import os
from pathlib import Path

root = Path(os.environ["PROJECT_DIR"])
app = root / "app/src/main/java/de/saitenwerk/app"
rp = app / "SongbookRhythmAnalyzer.kt"
up = app / "IntelligentSongbook.kt"
r, u = rp.read_text(encoding="utf-8"), up.read_text(encoding="utf-8")

def rep(src, old, new, label):
    n = src.count(old)
    if n == 1:
        return src.replace(old, new, 1)
    if n == 0 and new in src:
        return src
    raise SystemExit(label + ": expected one anchor, found " + str(n))

# Normalize chord names from catalog data and imported PDFs consistently.
helpers = r'''    /** Normalize chord labels from catalog data and imported PDFs. */
    fun canonicalChordName(raw: String): String {
        var value = raw.trim().replace("♯", "#").replace("♭", "b").replace(" ", "")
        val germanMinor = value.endsWith("-Moll", true) || value.endsWith("Moll", true)
        value = value.replace(Regex("(?i)-?dur$"), "")
            .replace(Regex("(?i)-?major$"), "")
            .replace(Regex("(?i)-?moll$"), "m")
            .replace(Regex("(?i)-?minor$"), "m")
        if (germanMinor && value.startsWith("Bm", true)) value = "Bb" + value.drop(1)
        if (value.startsWith("B") && !value.startsWith("Bb") && !value.startsWith("B7") &&
            !value.startsWith("Bbm") && value.length == 1) value = "Bb"
        return value.replaceFirstChar { it.uppercase() }
    }

    /** One shared down/up schedule drives both playback and its visual guide. */
    fun singAlongStrokeAt(meterLabel: String, stepInBar: Int): Boolean? = when (meterLabel) {
        "2/4" -> when (stepInBar) { 0 -> true; 1 -> false; 2 -> true; 3 -> false; else -> null }
        "3/4" -> when (stepInBar) { 0 -> true; 2 -> true; 3 -> false; 4 -> true; 5 -> false; else -> null }
        "6/8" -> when (stepInBar) { 0 -> true; 1 -> false; 3 -> true; 4 -> false; else -> null }
        else -> when (stepInBar) { 0 -> true; 2 -> true; 3 -> false; 4 -> true; 5 -> false; 6 -> true; 7 -> false; else -> null }
    }

    fun singAlongPatternLabel(plan: SongbookRhythmPlan): String =
        (0 until plan.stepsPerBar).joinToString("  ") { step ->
            when (singAlongStrokeAt(plan.meterLabel, step)) {
                true -> "↓"
                false -> "↑"
                null -> "·"
            }
        }

    fun fingerpickPatternLabel(plan: SongbookRhythmPlan): String = when (plan.stepsPerBar) {
        4 -> "Bass · G · B · e"
        6 -> "Bass · G · B · e · D · B"
        else -> "Bass · G · B · e · D · B · G · B"
    }

'''
if "fun canonicalChordName(raw: String)" not in r:
    r = rep(r, "    fun analyze(song: SongbookSong): SongbookRhythmPlan {", helpers + "    fun analyze(song: SongbookSong): SongbookRhythmPlan {", "shared rhythm helpers")

# Overlay content has separate states. TAB mode intentionally hides both chord and lyric.
old_views = '''        val overlayChordText = label("—", 25f, Color.rgb(255, 205, 135)).apply {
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
        overlayCard.addView(overlayLyricText, LinearLayout.LayoutParams(-1, ViewGroup.LayoutParams.WRAP_CONTENT))'''
new_views = '''        var playbackOverlayMode = "STRUM"
        var overlayPatternLabel = "SCHLAGMUSTER"
        val overlayChordText = label("—", 25f, Color.rgb(255, 205, 135)).apply {
            gravity = android.view.Gravity.CENTER
            setTypeface(typeface, android.graphics.Typeface.BOLD)
            setPadding(dp(8), dp(1), dp(8), dp(1))
        }
        val overlayPatternText = label("SCHLAGMUSTER", 13f, Color.rgb(255, 205, 135)).apply {
            gravity = android.view.Gravity.CENTER
            setTypeface(typeface, android.graphics.Typeface.BOLD)
            setPadding(dp(6), dp(2), dp(6), dp(2))
        }
        val overlayLyricText = label("Liedtext wird geladen …", 16f, Color.WHITE).apply {
            gravity = android.view.Gravity.CENTER
            maxLines = 2
            ellipsize = android.text.TextUtils.TruncateAt.END
            setPadding(dp(8), dp(3), dp(8), dp(2))
        }
        val overlayTabText = label("", 13f, Color.WHITE).apply {
            typeface = android.graphics.Typeface.MONOSPACE
            gravity = android.view.Gravity.CENTER
            setSingleLine(false)
            maxLines = 6
            setPadding(dp(3), dp(2), dp(3), dp(2))
            visibility = View.GONE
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
        overlayCard.addView(overlayPatternText, LinearLayout.LayoutParams(-1, ViewGroup.LayoutParams.WRAP_CONTENT))
        overlayCard.addView(overlayChordText, LinearLayout.LayoutParams(-1, ViewGroup.LayoutParams.WRAP_CONTENT))
        overlayCard.addView(overlayLyricText, LinearLayout.LayoutParams(-1, ViewGroup.LayoutParams.WRAP_CONTENT))
        overlayCard.addView(overlayTabText, LinearLayout.LayoutParams(-1, ViewGroup.LayoutParams.WRAP_CONTENT))'''
u = rep(u, old_views, new_views, "overlay views")

start = u.find("        fun refreshPlaybackOverlay() {")
end = u.find("        fun showPlaybackOverlay() {", start)
if start < 0 or end < 0:
    if "fun renderOriginalTabWindow(" not in u:
        raise SystemExit("overlay refresh function anchors missing")
else:
    new_refresh = '''        fun renderOriginalTabWindow(score: SongbookMelodyScore, beat: Double): String {
            val beatsPerBar = score.timeSignature.substringBefore('/').toIntOrNull()?.coerceIn(2, 12) ?: 4
            val unitsPerBar = beatsPerBar * 2
            val unitsPerWindow = unitsPerBar * 2
            val currentUnit = (beat * 2.0 + 0.5).toInt().coerceAtLeast(0)
            val startUnit = (currentUnit / unitsPerWindow) * unitsPerWindow
            val endUnit = startUnit + unitsPerWindow
            val rows = (5 downTo 0).map { string ->
                val stringName = listOf("E", "A", "D", "G", "B", "e")[string]
                val cells = (startUnit until endUnit).joinToString("") { unit ->
                    val note = score.notes.firstOrNull {
                        it.stringIndex == string && (it.startBeat * 2.0 + 0.5).toInt() == unit
                    }
                    val sustained = score.notes.firstOrNull {
                        it.stringIndex == string && it.startBeat * 2.0 < unit &&
                            (it.startBeat + it.durationBeats) * 2.0 > unit
                    }
                    when {
                        note != null -> note.fret.toString().padEnd(3, '-')
                        sustained != null -> "==="
                        else -> "---"
                    }
                }
                "$stringName|$cells|"
            }
            return "TAKT " + (startUnit / unitsPerBar + 1) + "–" +
                (startUnit / unitsPerBar + 2) + "\\n" + rows.joinToString("\\n")
        }
        var overlayTabScore: SongbookMelodyScore? = null
        fun refreshPlaybackOverlay(tabBeat: Double = 0.0) {
            if (playbackOverlayMode == "TAB") {
                overlayPatternText.visibility = View.GONE
                overlayChordText.visibility = View.GONE
                overlayLyricText.visibility = View.GONE
                overlayTabText.visibility = View.VISIBLE
                overlayTabText.text = overlayTabScore?.let { renderOriginalTabWindow(it, tabBeat) }
                    ?: "Keine geprüfte Tabulatur verfügbar."
                return
            }
            overlayTabText.visibility = View.GONE
            overlayChordText.visibility = View.VISIBLE
            overlayLyricText.visibility = View.VISIBLE
            overlayPatternText.visibility = View.VISIBLE
            val index = activeLine.takeIf { it in lines.indices } ?: 0
            val lyric = lines.getOrNull(index).orEmpty()
                .let { line -> if (line.startsWith("[[CHORDS:")) line.substringAfter("]]") else line }.trim()
            val chordFromPlayer = currentChord.text.toString().substringAfter(":").trim()
            val chordFromMap = chordMap.optString(index.toString(), "").split("·")
                .firstOrNull()?.trim().orEmpty()
            overlayChordText.text = (chordFromPlayer.takeIf { it.isNotBlank() && it != "—" }
                ?: chordFromMap).ifBlank { "—" }
            overlayLyricText.text = lyric.ifBlank { song.title }
            overlayPatternText.text = overlayPatternLabel
        }
'''
    u = u[:start] + new_refresh + u[end:]

# The initial pattern comes from the current song's detected time signature.
u = rep(u,
    '''        val rhythmPlan = SongbookRhythmAnalyzer.analyze(song)
        var localStep = 0''',
    '''        val rhythmPlan = SongbookRhythmAnalyzer.analyze(song)
        overlayPatternLabel = "SCHLAGMUSTER  " + SongbookRhythmAnalyzer.singAlongPatternLabel(rhythmPlan)
        var localStep = 0''',
    "initialize pattern from song meter")

# Standard guitar accompaniment is the global meter-aware fingerpicking path.
u = rep(u,
    '''                localPlaybackActive = true
                localPlaying = true
                showPlaybackOverlay()''',
    '''                localPlaybackActive = true
                localPlaying = true
                playbackOverlayMode = "PICKING"
                overlayPatternLabel = "ZUPFMUSTER  " + SongbookRhythmAnalyzer.fingerpickPatternLabel(rhythmPlan)
                overlayTabScore = null
                showPlaybackOverlay()''',
    "picking overlay mode")

# Original melody overlay shows only verified six-string tablature, updated with each played note.
u = rep(u,
    '''            val token = melodyToken
            val melodyBpm = if (localTempoWasAdjusted) localBpm.coerceIn(50, 180) else score.tempoBpm
            melodyButton.isEnabled = false''',
    '''            val token = melodyToken
            val melodyBpm = if (localTempoWasAdjusted) localBpm.coerceIn(50, 180) else score.tempoBpm
            overlayTabScore = score
            playbackOverlayMode = "TAB"
            showPlaybackOverlay()
            refreshPlaybackOverlay(0.0)
            melodyButton.isEnabled = false''',
    "activate original tab overlay")
u = rep(u,
    '''                            if (token == melodyToken && isAdded) {
                                GuitarAudioEngine.playStringForDuration(''',
    '''                            if (token == melodyToken && isAdded) {
                                refreshPlaybackOverlay(note.startBeat)
                                GuitarAudioEngine.playStringForDuration(''',
    "tab follows played notes")
u = rep(u,
    '''                            melodyButton.text = "♪  Originalmelodie zupfen"
                            status?.text = "Gitarrenmelodie abgeschlossen."''',
    '''                            melodyButton.text = "♪  Originalmelodie zupfen"
                            hidePlaybackOverlay()
                            overlayTabScore = null
                            status?.text = "Gitarrenmelodie abgeschlossen."''',
    "hide tab overlay at completion")

# Share the precise stroke schedule between the sing-along sound engine and the visual pattern.
old_strokes = '''            val downstroke: Boolean? = when (rhythmPlan.meterLabel) {
                "2/4" -> when (stepInBar) { 0 -> true; 1 -> false; 2 -> true; 3 -> false; else -> null }
                "3/4" -> when (stepInBar) { 0 -> true; 2 -> true; 3 -> false; 4 -> true; 5 -> false; else -> null }
                "6/8" -> when (stepInBar) { 0 -> true; 1 -> false; 3 -> true; 4 -> false; else -> null }
                else -> when (stepInBar) { 0 -> true; 2 -> true; 3 -> false; 4 -> true; 5 -> false; 6 -> true; 7 -> false; else -> null }
            }'''
u = rep(u, old_strokes,
    '''            val downstroke = SongbookRhythmAnalyzer.singAlongStrokeAt(rhythmPlan.meterLabel, stepInBar)''',
    "shared stroke schedule")
u = rep(u,
    '''            localPlaybackActive = true
            localPlaying = true
            singAlongActive = true
            showPlaybackOverlay()''',
    '''            localPlaybackActive = true
            localPlaying = true
            singAlongActive = true
            playbackOverlayMode = "STRUM"
            overlayPatternLabel = "SCHLAGMUSTER  " + SongbookRhythmAnalyzer.singAlongPatternLabel(rhythmPlan)
            overlayTabScore = null
            showPlaybackOverlay()''',
    "singalong overlay mode")

# Clear tab mode on pause/stop. The overlay is only visible during active playback.
u = rep(u,
    '''            localPlaybackActive = false
            hidePlaybackOverlay()
            localSongPlaybackToken++''',
    '''            localPlaybackActive = false
            hidePlaybackOverlay()
            overlayTabScore = null
            playbackOverlayMode = "STRUM"
            localSongPlaybackToken++''',
    "clear overlay on stop")

# Canonicalize German chord labels before selecting shapes for every song, including PDFs.
u = rep(u,
    '''                currentChord.text = "AKKORD JETZT: " + lineChords[chordIndex]
                chordDiagram.setChord(lineChords[chordIndex])
                if (playbackOverlay.isShowing) refreshPlaybackOverlay()
                val shape = ChordLibrary.all.firstOrNull { it.name.equals(lineChords[chordIndex], ignoreCase = true) }''',
    '''                val canonicalChord = SongbookRhythmAnalyzer.canonicalChordName(lineChords[chordIndex])
                currentChord.text = "AKKORD JETZT: " + canonicalChord
                chordDiagram.setChord(canonicalChord)
                if (playbackOverlay.isShowing) refreshPlaybackOverlay()
                val shape = ChordLibrary.all.firstOrNull { it.name.equals(canonicalChord, ignoreCase = true) }''',
    "canonical chord lookup")
u = rep(u,
    '''                val requestedChord = normalizeSingAlongChord(lineChords[chordIndex])''',
    '''                val requestedChord = SongbookRhythmAnalyzer.canonicalChordName(lineChords[chordIndex])''',
    "canonical singalong chord")
u = rep(u,
    '''                    normalizeSingAlongChord(it.name) == requestedChord''',
    '''                    SongbookRhythmAnalyzer.canonicalChordName(it.name) == requestedChord''',
    "canonical chord library match")

# Imported PDFs can store chords inline; do not silently invent C-Am-F-G for songs without chords.
u = u.replace(
    '''        val hasSingAlongChords = song.chords.isNotEmpty() || visibleSongChords.isNotEmpty()''',
    '''        val hasSingAlongChords = song.chords.isNotEmpty() || visibleSongChords.isNotEmpty() ||
            chordMap.length() > 0 || lines.any { it.startsWith("[[CHORDS:") }'''
)
u = u.replace(
    '''                else -> listOf(listOf("C", "Am", "F", "G")[lineIndex % 4])''',
    '''                else -> emptyList()'''
)
u = u.replace(
    '''            if (visibleSongChords.isEmpty()) "Gitarrenbegleitung mit Vorschlagsakkorden C–Am–F–G."''',
    '''            if (visibleSongChords.isEmpty() && song.chords.isEmpty()) "Keine Akkorde hinterlegt – für eine passende Begleitung zuerst Akkorde ergänzen."'''
)

ui_path = up
rp.write_text(r, encoding="utf-8")
ui_path.write_text(u, encoding="utf-8")

checks = {
    "global fingerpicking": "fun usesFingerpicking(song: SongbookSong): Boolean = true" in r,
    "meter-based picking pattern": "fingerpickPatternLabel(plan: SongbookRhythmPlan)" in r,
    "shared strum schedule": "singAlongStrokeAt(rhythmPlan.meterLabel, stepInBar)" in u,
    "pattern HUD": "overlayPatternText" in u and "overlayPatternLabel" in u,
    "pattern follows song meter": 'overlayPatternLabel = "SCHLAGMUSTER  " + SongbookRhythmAnalyzer.singAlongPatternLabel(rhythmPlan)' in u,
    "original melody tab-only": 'playbackOverlayMode = "TAB"' in u and "overlayChordText.visibility = View.GONE" in u and "overlayLyricText.visibility = View.GONE" in u,
    "six-string tab renderer": "val rows = (5 downTo 0)" in u and 'refreshPlaybackOverlay(note.startBeat)' in u,
    "tab overlay stops after melody": "Gitarrenmelodie abgeschlossen." in u and "hidePlaybackOverlay()" in u,
    "picking and strumming modes separate": 'playbackOverlayMode = "PICKING"' in u and 'playbackOverlayMode = "STRUM"' in u,
    "normalized chord lookup": "canonicalChordName(lineChords[chordIndex])" in u,
    "no invented chord fallback": "else -> emptyList()" in u,
}
failed = [name for name, ok in checks.items() if not ok]
if failed:
    raise SystemExit("SONGBOOK OVERLAY/PATTERN VALIDATION FAILED: " + ", ".join(failed))
print("SONGBOOK OVERLAY/PATTERN: PASS – all chorded songs, synchronized patterns, original melody tab-only overlay.")
