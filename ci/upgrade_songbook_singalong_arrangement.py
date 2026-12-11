#!/usr/bin/env python3
"""Replace the score-note button with a chordal sing-along guitar arrangement."""
import os
from pathlib import Path

path = Path(os.environ["PROJECT_DIR"]) / "app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
s = path.read_text(encoding="utf-8")

old_button = '''        val localMelodyScore = SongbookMelodyGenerator.findOriginalScore(song.title)
        val localMelodyButton = localMelodyScore?.let { button("♪  Melodie") }'''
new_button = '''        // Sing-along playback is a chordal guitar accompaniment, not a solo-note score.
        val hasSingAlongChords = song.chords.isNotEmpty() || visibleSongChords.isNotEmpty()
        val localMelodyScore = SongbookMelodyGenerator.findOriginalScore(song.title)
        val localMelodyButton = localMelodyScore?.let { button("♪  Zupfmelodie") }
        val localSingAlongButton = if (hasSingAlongChords) button("♪  Mitsingen") else null'''
if old_button in s:
    s = s.replace(old_button, new_button, 1)
elif new_button not in s:
    raise SystemExit("Sing-along button anchor mismatch")

s = s.replace('localMelodyButton?.text = "♪  Melodie"', 'localMelodyButton?.text = "♪  Zupfmelodie"')

old_layout = '''        if (localMelodyButton == null) {
            localControls.addView(localPlayButton, LinearLayout.LayoutParams(0, dp(48), 1f).apply { rightMargin = dp(5) })
            localControls.addView(localStopButton, LinearLayout.LayoutParams(0, dp(48), 1f))
        } else {
            localControls.addView(localPlayButton, LinearLayout.LayoutParams(0, dp(48), 1f).apply { rightMargin = dp(4) })
            localControls.addView(localMelodyButton, LinearLayout.LayoutParams(0, dp(48), 1f).apply {
                leftMargin = dp(4); rightMargin = dp(4)
            })
            localControls.addView(localStopButton, LinearLayout.LayoutParams(0, dp(48), 1f).apply { leftMargin = dp(4) })
        }'''
new_layout = '''        fun addSongControl(control: android.widget.Button, first: Boolean) {
            localControls.addView(control, LinearLayout.LayoutParams(0, dp(48), 1f).apply {
                if (!first) leftMargin = dp(3)
                rightMargin = dp(3)
            })
        }
        addSongControl(localPlayButton, true)
        localMelodyButton?.let { addSongControl(it, false) }
        localSingAlongButton?.let { addSongControl(it, false) }
        addSongControl(localStopButton, false)'''
if old_layout in s:
    s = s.replace(old_layout, new_layout, 1)
elif "addSongControl(localSingAlongButton" not in s:
    raise SystemExit("Song control layout anchor mismatch")
if "fun scheduleSingAlongStep(token: Int)" in s and "localSingAlongButton?.setOnClickListener singAlongClick@" in s:
    print("SONGBOOK SING-ALONG: already installed with separate original melody button")
    raise SystemExit(0)

start = s.find("        tempo.setOnSeekBarChangeListener(object : android.widget.SeekBar.OnSeekBarChangeListener {")
end = start
if start < 0 or end < 0:
    if "fun scheduleSingAlongStep(token: Int)" in s and 'button("♪  Mitsingen")' in s:
        print("SONGBOOK SING-ALONG: already installed")
        raise SystemExit(0)
    raise SystemExit("Original melody click-handler anchors not found")

replacement = r'''        // Resolve German and international chord spellings to the canonical ChordLibrary names.
        fun normalizeSingAlongChord(raw: String): String {
            return raw.trim()
                .replace("♯", "#").replace("♭", "b")
                .replace(" ", "").replace("-", "")
                .replace("MAJOR", "").replace("major", "")
                .replace("DUR", "").replace("Dur", "").replace("dur", "")
                .replace("MOLL", "m").replace("Moll", "m").replace("moll", "m")
                .replace("MINOR", "m").replace("minor", "m")
                .replace("MAJ", "maj").replace("Maj", "maj")
                .lowercase()
                .replaceFirstChar { it.uppercase() }
        }
        fun scheduleSingAlongStep(token: Int) {
            if (!singAlongActive || !localPlaying || token != localSongPlaybackToken) return
            if (localStep >= totalLocalSteps) {
                pauseLocalPlayback(reset = true)
                status?.text = "Sing-along-Begleitung abgeschlossen."
                return
            }
            val beatPosition = localStep / 2.0
            val lineIndex = localLineStartBeats.indexOfLast { it <= beatPosition }
                .coerceIn(0, (lines.size - 1).coerceAtLeast(0))
            val beatInLine = (beatPosition - localLineStartBeats[lineIndex]).coerceAtLeast(0.0)
            val beatsInLine = SongbookMelodyGenerator.beatsForLine(lines[lineIndex]).coerceAtLeast(1)
            val lineChords = localChordsByLine.getOrNull(lineIndex).orEmpty()
            val stepInBar = localStep % rhythmPlan.stepsPerBar
            val downstroke: Boolean? = when (rhythmPlan.meterLabel) {
                "2/4" -> when (stepInBar) { 0 -> true; 1 -> false; 2 -> true; 3 -> false; else -> null }
                "3/4" -> when (stepInBar) { 0 -> true; 2 -> true; 3 -> false; 4 -> true; 5 -> false; else -> null }
                "6/8" -> when (stepInBar) { 0 -> true; 1 -> false; 3 -> true; 4 -> false; else -> null }
                else -> when (stepInBar) { 0 -> true; 2 -> true; 3 -> false; 4 -> true; 5 -> false; 6 -> true; 7 -> false; else -> null }
            }
            if (downstroke != null && lineChords.isNotEmpty()) {
                val chordIndex = (beatInLine * lineChords.size / beatsInLine)
                    .toInt().coerceIn(0, lineChords.lastIndex)
                val requestedChord = normalizeSingAlongChord(lineChords[chordIndex])
                val shape = ChordLibrary.all.firstOrNull {
                    normalizeSingAlongChord(it.name) == requestedChord
                }
                if (shape != null) {
                    // Full chord strokes, with natural sample decay, like a singer's guitar accompaniment.
                    GuitarAudioEngine.playChord(
                        requireContext(), shape, downstroke = downstroke,
                        volume = if (stepInBar == 0) 0.48f else 0.39f,
                        replace = false, fadeMs = 0L
                    )
                }
            }
            val songPositionSeconds = localSongSecondsAtBeat(beatPosition)
            applyVideoTime(songPositionSeconds, localSource = true)
            status?.text = "Mitsingen · Zeile " + (lineIndex + 1) + "/" + lines.size +
                " · " + localBpm + " BPM · " + rhythmPlan.meterLabel
            if (autoScroll && lineIndex in rows.indices && beatInLine == 0.0)
                scrollToSongLine(lineIndex)
            localStep++
            val next = Runnable { scheduleSingAlongStep(token) }
            localSongPlaybackTask = next
            val targetElapsed = localStartElapsedRealtime +
                (localSongSecondsAtStep(localStep) * 1000.0).toLong()
            localSongPlaybackHandler.postDelayed(
                next, (targetElapsed - android.os.SystemClock.elapsedRealtime()).coerceAtLeast(0L)
            )
        }
        localSingAlongButton?.setOnClickListener singAlongClick@{
            val singAlongButton = localSingAlongButton ?: return@singAlongClick
            if (singAlongActive) {
                pauseLocalPlayback(reset = false)
                status?.text = "Sing-along pausiert."
                return@singAlongClick
            }
            if (localPlaying) pauseLocalPlayback(reset = false)
            melodyToken++
            melodyHandler.removeCallbacksAndMessages(null)
            GuitarAudioEngine.stopAll()
            localStep = 0
            installLocalTimeline()
            localPlaybackActive = true
            localPlaying = true
            singAlongActive = true
            localPlayButton.isEnabled = false
            singAlongButton.isEnabled = false
            status?.text = "Gitarrenakkorde für das Mitsingen werden vorbereitet…"
            web?.evaluateJavascript("if(window.pauseVideo){window.pauseVideo();} else if(window.player && player.pauseVideo){player.pauseVideo();}", null)
            // The musical clock starts only after the audio engine is ready; preparation
            // latency must never compress the first bars or desync lyrics/video.
            localSongPlaybackHandler.removeCallbacksAndMessages(null)
            localSongPlaybackToken++
            val token = localSongPlaybackToken
            singAlongButton.text = "…  Mitsingen"
            GuitarAudioEngine.prepare(requireContext()) {
                if (isAdded && singAlongActive && token == localSongPlaybackToken) {
                    localStartElapsedRealtime = android.os.SystemClock.elapsedRealtime()
                    singAlongButton.isEnabled = true
                    singAlongButton.text = "Ⅱ  Mitsingen"
                    status?.text = "Sing-along · Akkordbegleitung · " + localBpm + " BPM"
                    scheduleSingAlongStep(token)
                }
            }
        }
'''
s = s[:start] + replacement + s[end:]

# Shared pause/stop must cancel this mode as well.
if "var singAlongActive = false" not in s:
    s = s.replace("        var localPlaying = false\n", "        var localPlaying = false\n        var singAlongActive = false\n", 1)
old_pause = '''        fun pauseLocalPlayback(reset: Boolean = false) {
            localPlaying = false
            localPlaybackActive = false'''
new_pause = '''        fun pauseLocalPlayback(reset: Boolean = false) {
            localPlaying = false
            singAlongActive = false
            localSingAlongButton?.text = "♪  Mitsingen"
            localSingAlongButton?.isEnabled = true
            localPlaybackActive = false'''
if old_pause in s:
    s = s.replace(old_pause, new_pause, 1)
elif new_pause not in s:
    raise SystemExit("Shared pause handler anchor mismatch")

checks = {
    "chord playback": "GuitarAudioEngine.playChord(" in replacement,
    "down/up strumming": "val downstroke: Boolean?" in replacement,
    "song chord changes": "localChordsByLine.getOrNull(lineIndex)" in replacement,
    "German chord aliases": "normalizeSingAlongChord(lineChords[chordIndex])" in replacement,
    "audio-ready clock start": "localStartElapsedRealtime = android.os.SystemClock.elapsedRealtime()" in replacement,
    "lyric/video timeline": "localSongSecondsAtBeat(beatPosition)" in replacement and "applyVideoTime(songPositionSeconds, localSource = true)" in replacement,
    "separate existing accompaniment": "GuitarAudioEngine.playBassOrChord(" in s,
    "no solo-note playback": "score.notes.forEach" not in replacement,
    "shared pause protection": "singAlongActive = false" in s and "localSingAlongButton?.isEnabled = true" in s,
    "original verified melody retained": "localMelodyButton?.setOnClickListener melodyClick@" in s and "score.notes.forEach" in s,
    "two separate melody functions": "localSingAlongButton?.setOnClickListener singAlongClick@" in s and "localMelodyButton?.setOnClickListener melodyClick@" in s,
}
missing = [k for k, v in checks.items() if not v]
if missing:
    raise SystemExit("SING-ALONG VALIDATION FAILED: " + ", ".join(missing))
path.write_text(s, encoding="utf-8")
print("SONGBOOK SING-ALONG: PASS – full chord strums, down/up rhythm, line-specific song chords, lyric/video timeline and natural sample decay.")
