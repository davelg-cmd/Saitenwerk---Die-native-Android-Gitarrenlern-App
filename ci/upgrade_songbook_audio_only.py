#!/usr/bin/env python3
"""Replace the Songbook video surface with licensed audio-only playback."""
from pathlib import Path
import os
import re
import shutil

root = Path(os.environ["PROJECT_DIR"])
java = root / "app/src/main/java/de/saitenwerk/app"
songbook = java / "IntelligentSongbook.kt"
source = songbook.read_text(encoding="utf-8")
marker = "// SAITENWERK_AUDIO_ONLY_V1"

if marker in source:
    show_start = source.find("private fun showSong(song: SongbookSong)")
    show_end = source.find("\n    private fun ", show_start + 10)
    show = source[show_start:show_end]
    if "SongbookAudioCatalog.search(song)" not in show or "MediaPlayer" not in show or "WebView" in show:
        raise SystemExit("Audio-only marker found, but implementation is incomplete.")
    print("SONGBOOK AUDIO-ONLY: PASS – already applied.")
    raise SystemExit(0)

template = Path("ci/templates/SongbookAudioCatalog.kt")
if not template.is_file():
    raise SystemExit("Audio catalog template missing.")
shutil.copyfile(template, java / "SongbookAudioCatalog.kt")

if "import android.media.MediaPlayer" not in source:
    source = source.replace("import android.webkit.WebView\n", "import android.media.MediaPlayer\n", 1)
if "private var songbookAudioPlayer: MediaPlayer? = null" not in source:
    anchor = "    private var songSyncActive = false\n"
    if anchor not in source:
        raise SystemExit("Songbook lifecycle anchor missing.")
    source = source.replace(anchor, anchor + "    private var songbookAudioPlayer: MediaPlayer? = null\n", 1)

if "private fun releaseSongbookAudioPlayer()" not in source:
    anchor = "    override fun onDestroyView() {\n"
    helper = """    private fun releaseSongbookAudioPlayer() {
        songbookAudioPlayer?.let { player ->
            runCatching { player.setOnPreparedListener(null) }
            runCatching { player.setOnCompletionListener(null) }
            runCatching { player.setOnErrorListener(null) }
            runCatching { player.stop() }
            runCatching { player.reset() }
            runCatching { player.release() }
        }
        songbookAudioPlayer = null
    }

"""
    if anchor not in source:
        raise SystemExit("onDestroyView anchor missing.")
    source = source.replace(anchor, helper + anchor, 1)
source = source.replace("    override fun onDestroyView() {\n        songSyncActive = false",
                        "    override fun onDestroyView() {\n        releaseSongbookAudioPlayer()\n        songSyncActive = false", 1)
source = source.replace("    private fun buildHome() {\n        songDetailOpen = false",
                        "    private fun buildHome() {\n        releaseSongbookAudioPlayer()\n        songDetailOpen = false", 1)

# Remove visible YouTube status, connect/resume controls and list shortcuts.
source, n = re.subn(
    r'        val status = premiumText\(if \(youtubeConnected\).*?\n        titleRow\.addView\(status\)',
    '''        val status = premiumText("●  AUDIO-ONLY", 9f, Color.rgb(218, 164, 105), true).apply {
            gravity = android.view.Gravity.CENTER
            setPadding(dp(9), dp(7), dp(9), dp(7))
            background = shape(Color.rgb(42, 37, 31), Color.rgb(126, 91, 53), 20)
        }
        titleRow.addView(status)''', source, count=1, flags=re.S)
if n != 1:
    raise SystemExit("Songbook status chip not found.")
source, n = re.subn(
    r'        val youtube = button\(if \(youtubeConnected\).*?\n        root\.addView\(actions, LinearLayout\.LayoutParams\(-1, dp\(48\)\)\.apply \{ bottomMargin = dp\(8\) \}\)\n',
    '        root.addView(actions, LinearLayout.LayoutParams(-1, dp(48)).apply { bottomMargin = dp(8) })\n',
    source, count=1, flags=re.S)
if n != 1:
    raise SystemExit("YouTube connect button not found.")
source, n = re.subn(
    r'        val pendingSource = youtubePrefs\.getString\("pending_pdf_uri", null\).*?\n        val sectionRow =',
    '        val sectionRow =', source, count=1, flags=re.S)
if n != 1:
    raise SystemExit("YouTube continuation card not found.")
source, n = re.subn(
    r'                val yt = button\(if \(song\.youtubeId\.isNullOrBlank\(\)\).*?\n                item\.addView\(yt, LinearLayout\.LayoutParams\(dp\(39\), dp\(34\)\)\.apply \{ leftMargin = dp\(5\) \}\)\n',
    '', source, count=1, flags=re.S)
if n != 1:
    raise SystemExit("YouTube song-list shortcut not found.")

# PDF import stays offline and no longer asks for YouTube authorization.
source, n = re.subn(
    r'                    if\(youtubeAccessToken\.isNullOrBlank\(\)\) \{.*?\n                    \}\n                \}\n            \} catch\(t:Throwable\)',
    '''                    AlertDialog.Builder(requireContext(), R.style.ThemeOverlay_Saitenwerk_Dialog)
                        .setTitle("PDF importiert")
                        .setMessage(savedCount.toString()+" Songs erkannt und gespeichert.\\\\n\\\\nDie passende Audioaufnahme kann über einen lizenzierten Audiokatalog gesucht werden.")
                        .setPositiveButton("Songbook öffnen"){_,_-> buildHome() }
                        .show()
                }
            } catch(t:Throwable)''', source, count=1, flags=re.S)
if n != 1:
    raise SystemExit("PDF import prompt not found.")

show_start = source.find("private fun showSong(song: SongbookSong)")
player_start = source.find("        if (!song.youtubeId.isNullOrBlank()) {", show_start)
player_end = source.find("\n        root.addView(currentChord,", player_start)
if show_start < 0 or player_start < 0 or player_end < 0:
    raise SystemExit("Song detail video player block not found.")

player = r'''        val audioCard = card()
        audioCard.addView(label("AUDIOPLAYER · NUR TON", 11f, Color.rgb(218, 164, 105)))
        audioCard.addView(label("Kein Video wird geladen. Es werden ausschließlich lizenzierte Audioquellen verwendet.", 12f, Color.LTGRAY))
        val audioStatus = label("Noch keine Audioaufnahme ausgewählt.", 12f, Color.rgb(194, 198, 203))
        audioCard.addView(audioStatus)
        val audioActions = LinearLayout(requireContext()).apply { orientation = LinearLayout.HORIZONTAL }
        val searchAudio = button("⌕  Audioaufnahme suchen").apply {
            textSize = 12f
            setTextColor(Color.rgb(255, 205, 135))
        }
        val playAudio = button("▶  Start").apply { textSize = 12f; isEnabled = false }
        audioActions.addView(searchAudio, LinearLayout.LayoutParams(0, dp(46), 1.4f).apply { rightMargin = dp(6) })
        audioActions.addView(playAudio, LinearLayout.LayoutParams(0, dp(46), 0.8f))
        audioCard.addView(audioActions)
        root.addView(audioCard)

        var audioSearchInProgress = false
        fun startAudioTrack(track: SongbookAudioTrack) {
            if (!track.isAuthorizedPlayableSource()) {
                audioStatus.text = "Keine gültige HTTPS-Wiedergabe- oder Rechtefreigabe."
                return
            }
            val trackKey = "\${track.providerId}:\${track.recordingId}"
            if (prefs.getString("audio_track_\${song.id}", null) != trackKey) {
                times.keys().asSequence().toList().forEach { times.remove(it) }
                playbackTimes.keys().asSequence().toList().forEach { playbackTimes.remove(it) }
                prefs.edit().putString(timeKey, "{}").putString("audio_track_\${song.id}", trackKey).apply()
            }
            releaseSongbookAudioPlayer()
            val player = MediaPlayer()
            songbookAudioPlayer = player
            audioStatus.text = "Audioaufnahme wird geladen: \${track.title} · \${track.artist}"
            playAudio.isEnabled = false
            try {
                player.setDataSource(requireContext().applicationContext, Uri.parse(track.streamUri))
                player.setOnPreparedListener { ready ->
                    if (!isAdded || songbookAudioPlayer !== ready) return@setOnPreparedListener
                    ready.start()
                    playAudio.text = "Ⅱ  Pause"
                    playAudio.isEnabled = true
                    audioStatus.text = "Audio läuft · \${track.title} · \${track.artist} · \${track.providerId}"
                    if (activeLine < 0 && rows.isNotEmpty()) {
                        activeLine = 0
                        refreshRows()
                    }
                    val audioPoll = object : Runnable {
                        override fun run() {
                            val active = songbookAudioPlayer
                            if (!songSyncActive || active == null || !isAdded) return
                            if (runCatching { active.isPlaying }.getOrDefault(false)) {
                                applyAudioTime(active.currentPosition.toDouble() / 1000.0)
                            }
                            if (songSyncActive && songbookAudioPlayer === active && isAdded) {
                                songSyncHandler.postDelayed(this, 100L)
                            }
                        }
                    }
                    songSyncPoll?.let { songSyncHandler.removeCallbacks(it) }
                    songSyncPoll = audioPoll
                    songSyncHandler.postDelayed(audioPoll, 100L)
                    executor.execute {
                        val timed = SongbookAudioCatalog.loadTimedLyrics(track)
                        if (timed != null && timed.lines.isNotEmpty()) {
                            val aligned = SongbookAudioTiming.align(lines, timed)
                            activity?.runOnUiThread {
                                if (!isAdded || songbookAudioPlayer !== ready) return@runOnUiThread
                                if (aligned.isNotEmpty()) {
                                    aligned.forEach { (key, millis) ->
                                        times.put(key, millis.toDouble() / 1000.0)
                                        playbackTimes.put(key, millis.toDouble() / 1000.0)
                                    }
                                    prefs.edit().putString(timeKey, times.toString()).apply()
                                    audioStatus.text = "Audio läuft · \${track.title} · \${aligned.size} echte Zeitmarken geladen"
                                } else {
                                    audioStatus.text = "Audio läuft · keine ausreichend passenden Text-Zeitmarken"
                                }
                            }
                        }
                    }
                }
                player.setOnCompletionListener {
                    playAudio.text = "↻  Erneut"
                    audioStatus.text = "Wiedergabe beendet · \${track.title}"
                }
                player.setOnErrorListener { _, what, extra ->
                    audioStatus.text = "Audioquelle nicht abspielbar (\$what/\$extra). Bitte andere Aufnahme wählen."
                    playAudio.isEnabled = false
                    releaseSongbookAudioPlayer()
                    true
                }
                player.prepareAsync()
            } catch (error: Throwable) {
                audioStatus.text = "Audio konnte nicht gestartet werden: \${error.message ?: "unbekannter Fehler"}"
                releaseSongbookAudioPlayer()
            }
        }

        searchAudio.setOnClickListener {
            if (audioSearchInProgress) return@setOnClickListener
            if (SongbookAudioCatalog.providers.isEmpty()) {
                audioStatus.text = "Audiokatalog noch nicht verbunden. Für Suche und Wiedergabe wird ein lizenzierter Anbieterzugang benötigt."
                AlertDialog.Builder(requireContext(), R.style.ThemeOverlay_Saitenwerk_Dialog)
                    .setTitle("Audiokatalog noch nicht verbunden")
                    .setMessage("SaitenWerk sucht nach passenden Aufnahmen bei angebundenen, lizenzierten Audiopartnern. Dafür muss zunächst der kommerzielle Anbieterzugang eingerichtet werden. Es wird kein YouTube-Video als Ersatz geladen.")
                    .setPositiveButton("OK", null)
                    .show()
                return@setOnClickListener
            }
            audioSearchInProgress = true
            searchAudio.isEnabled = false
            audioStatus.text = "Suche passende Audioaufnahmen …"
            executor.execute {
                val candidates = SongbookAudioCatalog.search(song)
                activity?.runOnUiThread {
                    audioSearchInProgress = false
                    if (!isAdded) return@runOnUiThread
                    searchAudio.isEnabled = true
                    if (candidates.isEmpty()) {
                        audioStatus.text = "Keine lizenzierte, abspielbare Aufnahme gefunden."
                    } else {
                        val options = candidates.take(8).map { track ->
                            val score = SongbookAudioCatalog.matchScore(song.title, song.artist, track)
                            "\${track.title} · \${track.artist} — \${track.providerId} · \$score%"
                        }.toTypedArray()
                        AlertDialog.Builder(requireContext(), R.style.ThemeOverlay_Saitenwerk_Dialog)
                            .setTitle("Passende Audioaufnahme auswählen")
                            .setItems(options) { _, which -> startAudioTrack(candidates[which]) }
                            .setNegativeButton("Abbrechen", null)
                            .show()
                    }
                }
            }
        }
        playAudio.setOnClickListener {
            val player = songbookAudioPlayer
            if (player == null) {
                audioStatus.text = "Bitte zuerst eine Audioaufnahme auswählen."
            } else if (runCatching { player.isPlaying }.getOrDefault(false)) {
                player.pause()
                playAudio.text = "▶  Weiter"
            } else {
                runCatching { player.start() }.onSuccess { playAudio.text = "Ⅱ  Pause" }
                    .onFailure { audioStatus.text = "Wiedergabe konnte nicht fortgesetzt werden." }
            }
        }
'''
source = source[:player_start] + player + source[player_end:]

# Remove WebView state and rename the playhead callback.
source = source.replace("        var videoDuration = 0.0\n        var autoScroll = true\n        var web: android.webkit.WebView? = null\n", "        var autoScroll = true\n", 1)
source = source.replace("fun applyVideoTime(seconds: Double)", "fun applyAudioTime(seconds: Double)", 1)
source = source.replace("applyVideoTime(", "applyAudioTime(")
source = source.replace("        var playPauseButton: TextView? = null\n", "", 1)

# Replace the old video play/pause controls with the auto-scroll control only.
show_start = source.find("private fun showSong(song: SongbookSong)")
controls_start = source.find("        val controls = LinearLayout(requireContext()).apply { orientation = LinearLayout.HORIZONTAL }", show_start)
controls_end = source.find("        root.addView(controls)", controls_start)
if controls_start < 0 or controls_end < 0:
    raise SystemExit("Legacy video controls not found.")
controls_end += len("        root.addView(controls)")
controls = '''        val controls = LinearLayout(requireContext()).apply { orientation = LinearLayout.HORIZONTAL }
        val scrollToggle = button("↕  Auto-Scroll: AN")
        scrollToggle.setOnClickListener {
            autoScroll = !autoScroll
            scrollToggle.text = if (autoScroll) "↕  Auto-Scroll: AN" else "↕  Auto-Scroll: AUS"
            if (autoScroll && activeLine >= 0 && activeLine < rows.size) {
                val target = (rows[activeLine].top - scroll.height / 3).coerceAtLeast(0)
                scroll.smoothScrollTo(0, target)
            }
        }
        controls.addView(scrollToggle, LinearLayout.LayoutParams(-1, dp(48).toInt()))
        root.addView(controls)'''
source = source[:controls_start] + controls + source[controls_end:]

# Manual marks and row taps now use the native audio playhead.
source, n = re.subn(
    r'        val manual = button\("Zeitmarke für aktuelle Zeile setzen"\)\n        manual\.setOnClickListener \{.*?\n        \}\n        root\.addView\(manual\)',
    '''        val manual = button("Zeitmarke für aktuelle Zeile setzen")
        manual.setOnClickListener {
            val player = songbookAudioPlayer
            if (player == null) {
                status?.text = "Erst eine Audioaufnahme auswählen und starten."
            } else {
                val index = activeLine.coerceIn(0, (lines.size - 1).coerceAtLeast(0))
                val seconds = runCatching { player.currentPosition.toDouble() / 1000.0 }.getOrNull()
                if (seconds != null) {
                    times.put(index.toString(), seconds)
                    playbackTimes.put(index.toString(), seconds)
                    prefs.edit().putString(timeKey, times.toString()).apply()
                    status?.text = "Audio-Zeitmarke für Zeile " + (index + 1) + " gespeichert."
                }
            }
        }
        root.addView(manual)''', source, count=1, flags=re.S)
if n != 1:
    raise SystemExit("Manual audio timestamp control not found.")
source = source.replace('''            web?.evaluateJavascript(
                "window.seekTo && window.seekTo(" + times.optDouble(index.toString(), 0.0) + ");",
                null
            )''', '''            val targetSeconds = times.optDouble(index.toString(), Double.NaN)
            if (targetSeconds.isFinite() && targetSeconds >= 0.0) {
                runCatching { songbookAudioPlayer?.seekTo((targetSeconds * 1000.0).toInt()) }
            }''', 1)

# Remove a stale legacy comment from the home screen before final UI validation.
source = source.replace("// Primäre Aktion gut erkennbar, YouTube bewusst sekundär.",
                        "// PDF-Import ist die primäre Aktion; Audiokatalogsuche erfolgt pro Song.", 1)

# No YouTube caption fetch and no guessed equal-spacing line times.
start = source.find('        val hasPositionedChords = lines.any { it.startsWith("[[CHORDS:") }', source.find("private fun showSong(song: SongbookSong)"))
end = source.find("\n        refreshRows()", start)
if start < 0 or end < 0:
    raise SystemExit("Legacy caption alignment block not found.")
source = source[:start] + '''        if (lineTimeCount() == 0) {
            status?.text = "Keine Audio-Zeitmarken vorhanden. Es werden keine künstlichen Startzeiten erzeugt."
        }
''' + source[end:]

# Remove the video-time polling loop and the embedded YouTube HTML player.
start = source.find('        val liveSyncPoll = object : Runnable {', source.find("private fun showSong(song: SongbookSong)"))
end = source.find("\n    }\n\n    private fun songbookSyncedYoutubeHtml", start)
if start < 0 or end < 0:
    raise SystemExit("Legacy video polling block not found.")
source = source[:start] + source[end:]
source, n = re.subn(
    r'\n    private fun songbookSyncedYoutubeHtml\(id: String\) = """.*?"""\.trimIndent\(\)\n',
    '\n', source, count=1, flags=re.S)
if n != 1:
    raise SystemExit("Legacy embedded video HTML helper not found.")

source = source.replace("if (times.length() > 0)", "if (lineTimeCount() > 0)", 1)
source = source.replace("Keine Zeitmarken vorhanden – automatische Synchronisierung wird versucht",
                        "Keine Audio-Zeitmarken vorhanden – es werden keine geschätzten Startzeiten verwendet", 1)
source = source.replace("package de.saitenwerk.app\n", "package de.saitenwerk.app\n\n" + marker + "\n", 1)

show_start = source.find("private fun showSong(song: SongbookSong)")
show_end = source.find("\n    private fun ", show_start + 10)
show = source[show_start:show_end]
for forbidden in ("WebView", "youtube-nocookie", "songbookSyncedYoutubeHtml", "autoAlignLyricsFromYoutube", "getCurrentTime", "toggleVideo"):
    if forbidden in show:
        raise SystemExit("Video dependency remains in showSong(): " + forbidden)
if "MediaPlayer" not in show or "SongbookAudioCatalog.search(song)" not in show:
    raise SystemExit("Audio player/catalog integration is incomplete.")
home_start = source.find("private fun buildHome()")
home_end = source.find("\n    private fun ", home_start + 10)
home = source[home_start:home_end]
if "YouTube" in home:
    raise SystemExit("Visible YouTube control remains in Songbook home.")

songbook.write_text(source, encoding="utf-8")
print("SONGBOOK AUDIO-ONLY: PASS – native audio player, licensed provider interface, strict timed-lyric matching, no video UI.")
print("ROLLBACK: Legacy database/OAuth helpers retained; separate backup branch preserves the full YouTube build.")
