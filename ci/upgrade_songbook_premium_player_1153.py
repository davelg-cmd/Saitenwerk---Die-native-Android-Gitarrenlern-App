#!/usr/bin/env python3
"""Rebuild the Songbook detail layout and add a real offline guitar playback timeline."""
from pathlib import Path
import os

root = Path(os.environ["PROJECT_DIR"])
ui_path = root / "app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
melody_path = root / "app/src/main/java/de/saitenwerk/app/SongbookMelodyGenerator.kt"
ui = ui_path.read_text(encoding="utf-8")
melody = melody_path.read_text(encoding="utf-8")

if "SAITENWERK_SONGBOOK_LOCAL_PLAYER_LIFECYCLE_V1" not in ui:
    anchor = "    private val melodyHandler=Handler(Looper.getMainLooper())\n"
    if anchor not in ui:
        raise SystemExit("Songbook lifecycle anchor missing")
    ui = ui.replace(anchor, anchor + '''    private val localSongPlaybackHandler = Handler(Looper.getMainLooper())
    private var localSongPlaybackTask: Runnable? = null
    private var localSongPlaybackToken = 0

    private fun stopSongbookPlayback() {
        localSongPlaybackToken++
        localSongPlaybackTask?.let { localSongPlaybackHandler.removeCallbacks(it) }
        localSongPlaybackTask = null
        runCatching { GuitarAudioEngine.stopAll() }
    }
    // SAITENWERK_SONGBOOK_LOCAL_PLAYER_LIFECYCLE_V1
''', 1)

if "stopSongbookPlayback()\n        songSyncActive = false" not in ui:
    ui = ui.replace("    override fun onDestroyView() {\n        songSyncActive = false", "    override fun onDestroyView() {\n        stopSongbookPlayback()\n        songSyncActive = false", 1)
if "    private fun buildHome() {\n        stopSongbookPlayback()" not in ui:
    ui = ui.replace("    private fun buildHome() {\n        songDetailOpen = false", "    private fun buildHome() {\n        stopSongbookPlayback()\n        songDetailOpen = false", 1)
if "    private fun showSong(song: SongbookSong) {\n        stopSongbookPlayback()" not in ui:
    ui = ui.replace("    private fun showSong(song: SongbookSong) {\n        songDetailOpen = true", "    private fun showSong(song: SongbookSong) {\n        stopSongbookPlayback()\n        songDetailOpen = true", 1)

if "SAITENWERK_SONGBOOK_VISIBLE_CHORD_UNION_V1" not in ui:
    anchor = r'''        val chordMap = org.json.JSONObject().apply {
            lines.forEachIndexed { index, line ->
                val match = Regex("""^\[\[CHORDS:([^]]+)]]""").find(line)
                val chordNames = match?.groupValues?.getOrNull(1)?.split(",")
                    ?.map { it.substringBefore("@").trim() }?.filter { it.isNotBlank() }.orEmpty()
                if (chordNames.isNotEmpty()) put(index.toString(), chordNames.joinToString(" · "))
            }
        }
'''
    if anchor not in ui:
        raise SystemExit("Song chord map anchor missing")
    insert = anchor + r'''        val visibleSongChords = (song.chords + lines.flatMap { line ->
            Regex("""^\[\[CHORDS:([^]]+)]]""").find(line)?.groupValues?.getOrNull(1)
                ?.split(",")?.map { it.substringBefore("@").trim() }.orEmpty()
        }).filter { it.isNotBlank() }.distinct()
        // SAITENWERK_SONGBOOK_VISIBLE_CHORD_UNION_V1
'''
    ui = ui.replace(anchor, insert, 1)
ui = ui.replace('''        if (song.chords.isNotEmpty()) {
            val chordCard = card()
            chordCard.addView(label("AKKORDE DIESES SONGS", 12f, Color.rgb(224,157,91)))
            chordCard.addView(label(song.chords.distinct().joinToString("     ·     "), 18f, Color.WHITE))
''', '''        if (visibleSongChords.isNotEmpty()) {
            val chordCard = card()
            chordCard.addView(label("AKKORDE DIESES SONGS", 12f, Color.rgb(224,157,91)))
            chordCard.addView(label(visibleSongChords.joinToString("     ·     "), 18f, Color.WHITE))
''', 1)

if "showGeneratedMelody(song, lyrics, visibleSongChords)" not in ui:
    ui = ui.replace("        showGeneratedMelody(song)\n        val hasPositionedChords", "        showGeneratedMelody(song, lyrics, visibleSongChords)\n        val hasPositionedChords", 1)
if "private fun showGeneratedMelody(song:SongbookSong, target: LinearLayout, chordNames: List<String>)" not in ui:
    ui = ui.replace("    private fun showGeneratedMelody(song:SongbookSong) {", "    private fun showGeneratedMelody(song:SongbookSong, target: LinearLayout, chordNames: List<String>) {", 1)
ui = ui.replace("        root.addView(panel)\n    }\n\n    private fun openYoutube(song: SongbookSong)", "        target.addView(panel, LinearLayout.LayoutParams(-1, ViewGroup.LayoutParams.WRAP_CONTENT).apply { topMargin = dp(12) })\n    }\n\n    private fun openYoutube(song: SongbookSong)", 1)

if 'lyric.isNotBlank() && !lyric.equals(song.title.trim(), ignoreCase = true)' not in ui:
    ui = ui.replace(
        '        val lines = song.lyrics.lines().map { it.trimEnd() }.filter { it.isNotBlank() }\n',
        '''        val lines = song.lyrics.lines().map { it.trimEnd() }.filter { line ->
            val lyric = line.replaceFirst(Regex("""^\[\[CHORDS:[^]]+]]"""), "").trim()
            lyric.isNotBlank() && !lyric.equals(song.title.trim(), ignoreCase = true)
        }
''', 1
    )
ui = ui.replace(
    '        val generatedNotes = SongbookMelodyGenerator.generate(song.chords, song.lyrics, song.id)\n',
    '        val generatedNotes = SongbookMelodyGenerator.generate(visibleSongChords, lines.joinToString("\\n"), song.id)\n', 1
)
if 'melodyToken++\n        melodyHandler.removeCallbacksAndMessages(null)' not in ui:
    ui = ui.replace(
        '        localSongPlaybackTask = null\n        runCatching { GuitarAudioEngine.stopAll() }\n',
        '        localSongPlaybackTask = null\n        melodyToken++\n        melodyHandler.removeCallbacksAndMessages(null)\n        runCatching { GuitarAudioEngine.stopAll() }\n', 1
    )
if 'Keine Zeitmarken vorhanden · ' not in ui:
    ui = ui.replace(
        '                "Keine Zeitmarken vorhanden – automatische Synchronisierung wird versucht",\n',
        '                "Keine Zeitmarken vorhanden · " + lines.size + " Textzeilen · " + visibleSongChords.size + " Akkorde",\n', 1
    )
if 'val melodyLyrics = song.lyrics.lines()' not in ui:
    old = '''    private fun showGeneratedMelody(song:SongbookSong, target: LinearLayout, chordNames: List<String>) {
        val prefs=requireContext().getSharedPreferences("songbook_melodies_v1",Context.MODE_PRIVATE)
'''
    new = '''    private fun showGeneratedMelody(song:SongbookSong, target: LinearLayout, chordNames: List<String>) {
        val melodyLyrics = song.lyrics.lines().filter { line ->
            val lyric = line.replaceFirst(Regex("""^\[\[CHORDS:[^]]+]]"""), "").trim()
            lyric.isNotBlank() && !lyric.equals(song.title.trim(), ignoreCase = true)
        }.joinToString("\\n")
        val prefs=requireContext().getSharedPreferences("songbook_melodies_v1",Context.MODE_PRIVATE)
'''
    if old not in ui:
        raise SystemExit("Melody panel start anchor missing in source")
    ui = ui.replace(old, new, 1)
start = ui.find('    private fun showGeneratedMelody(song:SongbookSong, target: LinearLayout, chordNames: List<String>) {')
end = ui.find('\n    private fun openYoutube(song: SongbookSong)', start)
if start < 0 or end < 0:
    raise SystemExit("Melody panel method boundaries missing")
part = ui[start:end]
part = part.replace('SongbookMelodyGenerator.generate(song.chords, song.lyrics, song.id)', 'SongbookMelodyGenerator.generate(chordNames, melodyLyrics, song.id)')
part = part.replace('SongbookMelodyGenerator.generate(song.chords,song.lyrics,song.id)', 'SongbookMelodyGenerator.generate(chordNames,melodyLyrics,song.id)')
part = part.replace('SongbookMelodyGenerator.generate(song.chords,song.lyrics,song.id+System.currentTimeMillis())', 'SongbookMelodyGenerator.generate(chordNames,melodyLyrics,song.id+System.currentTimeMillis())')
part = part.replace('if(song.chords.isEmpty()) panel.addView(label(', 'if(chordNames.isEmpty()) panel.addView(label(')
ui = ui[:start] + part + ui[end:]

if "SAITENWERK_SONGBOOK_LAYOUT_COMPACT_V1" not in ui:
    ui = ui.replace("        if (visibleSongChords.isNotEmpty()) {\n            val chordCard = card()", "        var songChordSummary: LinearLayout? = null\n        if (visibleSongChords.isNotEmpty()) {\n            val chordCard = card()", 1)
    ui = ui.replace("            root.addView(chordCard)\n            if (lines.isNotEmpty()", "            songChordSummary = chordCard\n            if (lines.isNotEmpty()", 1)
    ui = ui.replace("playerCard.addView(web, LinearLayout.LayoutParams(-1, dp(220)))", "playerCard.addView(web, LinearLayout.LayoutParams(-1, dp(160)))", 1)
    start = ui.find("            // SAITENWERK_MANUAL_YOUTUBE_LINK_INPUT_V3\n        val manualYoutubeInput = EditText(requireContext()).apply {")
    end_marker = "        playerCard.addView(youtubeActions)\n"
    end = ui.find(end_marker, start)
    if start < 0 or end < 0:
        raise SystemExit("YouTube manual editor block missing for compact layout")
    end += len(end_marker)
    ui = ui[:start] + '''            val youtubeActions = LinearLayout(requireContext()).apply { orientation = LinearLayout.HORIZONTAL }
            val searchVideo = button("YouTube suchen")
            searchVideo.setOnClickListener { searchYoutubeForSong(song) }
            val editVideoLink = button("Link bearbeiten")
            editVideoLink.setOnClickListener { showManualYoutubeLink(song) }
            youtubeActions.addView(searchVideo, LinearLayout.LayoutParams(0, dp(44), 1f).apply { rightMargin = dp(5) })
            youtubeActions.addView(editVideoLink, LinearLayout.LayoutParams(0, dp(44), 1f))
            playerCard.addView(youtubeActions, LinearLayout.LayoutParams(-1, dp(44)))
''' + ui[end:]
    old_missing = """            val missing = card()
            missing.addView(label("Für dieses Lied ist noch kein YouTube-Video verknüpft.", 14f, Color.LTGRAY))
            val find = button("YouTube öffnen")
            find.setOnClickListener { openYoutube(song) }
            missing.addView(find)
            root.addView(missing)
"""
    new_missing = """            val missing = card()
            val actions = LinearLayout(requireContext()).apply { orientation = LinearLayout.HORIZONTAL }
            val searchVideo = button("YouTube suchen")
            searchVideo.setOnClickListener { searchYoutubeForSong(song) }
            val addLink = button("Link eintragen")
            addLink.setOnClickListener { showManualYoutubeLink(song) }
            actions.addView(searchVideo, LinearLayout.LayoutParams(0, dp(44), 1f).apply { rightMargin = dp(5) })
            actions.addView(addLink, LinearLayout.LayoutParams(0, dp(44), 1f))
            missing.addView(actions)
            root.addView(missing)
"""
    if old_missing not in ui:
        raise SystemExit("Missing-video card anchor not found")
    ui = ui.replace(old_missing, new_missing, 1)
    ui = ui.replace("        root.addView(currentChord, LinearLayout.LayoutParams(-1, dp(48).toInt()).apply { topMargin = dp(8); bottomMargin = dp(8) })\n        root.addView(chordDiagram, LinearLayout.LayoutParams(-1, dp(110).toInt()))", "        root.addView(currentChord, LinearLayout.LayoutParams(-1, dp(42).toInt()).apply { topMargin = dp(5); bottomMargin = dp(5) })", 1)
    ui = ui.replace("        controls.addView(playPauseButton, LinearLayout.LayoutParams(0, dp(48).toInt(), 1f))\n        controls.addView(scrollToggle, LinearLayout.LayoutParams(0, dp(48).toInt(), 1f))", "        playPauseButton?.visibility = if (web == null) View.GONE else View.VISIBLE\n        controls.addView(playPauseButton, LinearLayout.LayoutParams(0, dp(44).toInt(), 1f))\n        controls.addView(scrollToggle, LinearLayout.LayoutParams(0, dp(44).toInt(), 1f))", 1)
    ui = ui.replace("""            if (song.chords.isEmpty()) "Neu komponierte Melodie mit einfacher Vorschlagsbegleitung C–Am–F–G."
            else "Neu komponierte Gitarrenmelodie mit den erkannten Song-Akkorden.",
            11f, Color.LTGRAY
""", """            if (visibleSongChords.isEmpty()) "Melodie + Vorschlagsbegleitung C–Am–F–G · neu komponiert."
            else "Melodie + erkannte Song-Akkorde · neu komponiert.",
            10f, Color.LTGRAY
""", 1)
    ui = ui.replace("        val tempoLabel = label(\"92 BPM\", 12f, Color.rgb(255,205,135)).apply { minWidth = dp(58) }\n", "        val tempoLabel = label(\"92 BPM\", 11f, Color.rgb(255,205,135)).apply { minWidth = dp(54) }\n", 1)
    render_anchor = """        renderSongbookLines(lines, chordMap, rows, scroll) { index ->
            activeLine = index
            songbookActiveLine = index
            refreshRows()
            if (index in rows.indices) scroll.smoothScrollTo(0, (rows[index].top - scroll.height / 3).coerceAtLeast(0))
            web?.evaluateJavascript(
                "window.seekTo && window.seekTo(" + times.optDouble(index.toString(), 0.0) + ");",
                null
            )
        }

        // SAITENWERK_MELODY_AFTER_LYRICS_V1
"""
    render_replacement = render_anchor.replace("\n\n        // SAITENWERK_MELODY_AFTER_LYRICS_V1\n", "\n        var scrollHeaderIndex = 0\n        songChordSummary?.let { lyrics.addView(it, scrollHeaderIndex++) }\n        lyrics.addView(chordDiagram, scrollHeaderIndex, LinearLayout.LayoutParams(-1, dp(76)))\n\n        // SAITENWERK_MELODY_AFTER_LYRICS_V1\n")
    if render_anchor not in ui:
        raise SystemExit("Songbook scroll header insertion anchor missing")
    ui = ui.replace(render_anchor, render_replacement, 1)
    ui += "\n// SAITENWERK_SONGBOOK_LAYOUT_COMPACT_V1\n"

if "SAITENWERK_SONGBOOK_OFFLINE_PLAYER_V1" not in ui:
    anchor = '''        root.addView(status)

        val manual = button("Zeitmarke für aktuelle Zeile setzen")
'''
    if anchor not in ui:
        raise SystemExit("Songbook status/player insertion anchor missing")
    player = r'''        root.addView(status)

        // SAITENWERK_SONGBOOK_OFFLINE_PLAYER_V1
        var localBpm = 92
        var localBeat = 0
        var localPlaying = false
        val totalLocalBeats = lines.size.coerceAtLeast(1) * 4
        val generatedNotes = SongbookMelodyGenerator.generate(visibleSongChords, lines.joinToString("\n"), song.id)
        val notesByBeat = generatedNotes.groupBy { it.startBeat.toInt() }
        val localChordsByLine = lines.mapIndexed { lineIndex, line ->
            val positioned = Regex("""^\[\[CHORDS:([^]]+)]]""").find(line)?.groupValues?.getOrNull(1)
                ?.split(",")?.map { it.substringBefore("@").trim() }?.filter { it.isNotBlank() }.orEmpty()
            val fallback = chordMap.optString(lineIndex.toString(), "").split("·")
                .map { it.trim() }.filter { it.isNotBlank() }
            when {
                positioned.isNotEmpty() -> positioned
                fallback.isNotEmpty() -> fallback
                song.chords.isNotEmpty() -> listOf(song.chords[(lineIndex / 2).coerceAtMost(song.chords.lastIndex)])
                else -> listOf(listOf("C", "Am", "F", "G")[lineIndex % 4])
            }
        }
        val localPlayerCard = card()
        localPlayerCard.addView(label("GITARREN-PLAYER · OFFLINE", 12f, Color.rgb(224,157,91)))
        localPlayerCard.addView(label(
            if (visibleSongChords.isEmpty()) "Melodie + Vorschlagsbegleitung C–Am–F–G · neu komponiert."
            else "Melodie + erkannte Song-Akkorde · neu komponiert.",
            10f, Color.LTGRAY
        ))
        val localControls = LinearLayout(requireContext()).apply { orientation = LinearLayout.HORIZONTAL }
        val localPlayButton = button("▶  Start")
        val localStopButton = button("■  Stopp")
        localControls.addView(localPlayButton, LinearLayout.LayoutParams(0, dp(44), 1f).apply { rightMargin = dp(5) })
        localControls.addView(localStopButton, LinearLayout.LayoutParams(0, dp(44), 1f))
        localPlayerCard.addView(localControls)
        val tempoRow = LinearLayout(requireContext()).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = android.view.Gravity.CENTER_VERTICAL
        }
        val tempoLabel = label("92 BPM", 11f, Color.rgb(255,205,135)).apply { minWidth = dp(54) }
        val tempo = android.widget.SeekBar(requireContext()).apply {
            max = 120
            progress = 32
            contentDescription = "Songtempo in BPM"
        }
        tempoRow.addView(tempoLabel)
        tempoRow.addView(tempo, LinearLayout.LayoutParams(0, dp(36), 1f))
        localPlayerCard.addView(tempoRow)
        root.addView(localPlayerCard)

        fun installLocalTimeline() {
            playbackTimes.keys().asSequence().toList().forEach { playbackTimes.remove(it) }
            val secondsPerBeat = 60.0 / localBpm.coerceIn(60, 180)
            lines.indices.forEach { index -> playbackTimes.put(index.toString(), index * 4.0 * secondsPerBeat) }
        }
        fun restoreCaptionTimeline() {
            playbackTimes.keys().asSequence().toList().forEach { playbackTimes.remove(it) }
            val keys = times.keys()
            while (keys.hasNext()) {
                val key = keys.next()
                playbackTimes.put(key, times.get(key))
            }
        }
        fun pauseLocalPlayback(reset: Boolean = false) {
            localPlaying = false
            localSongPlaybackToken++
            localSongPlaybackTask?.let { localSongPlaybackHandler.removeCallbacks(it) }
            localSongPlaybackTask = null
            GuitarAudioEngine.stopAll()
            if (reset) localBeat = 0
            restoreCaptionTimeline()
            localPlayButton.text = if (reset) "▶  Start" else "▶  Fortsetzen"
            if (reset) status?.text = "Gitarren-Playback gestoppt."
        }
        fun scheduleLocalBeat(token: Int) {
            if (!localPlaying || token != localSongPlaybackToken) return
            if (localBeat >= totalLocalBeats) {
                pauseLocalPlayback(reset = true)
                status?.text = "Gitarren-Playback abgeschlossen."
                localPlayButton.text = "↻  Erneut abspielen"
                return
            }
            installLocalTimeline()
            val beat = localBeat
            val lineIndex = (beat / 4).coerceIn(0, (lines.size - 1).coerceAtLeast(0))
            val lineChords = localChordsByLine.getOrNull(lineIndex).orEmpty()
            if (lineChords.isNotEmpty()) {
                val chordIndex = ((beat % 4) * lineChords.size / 4).coerceIn(0, lineChords.lastIndex)
                val chordName = lineChords[chordIndex]
                val shape = ChordLibrary.all.firstOrNull { it.name.equals(chordName, ignoreCase = true) }
                if (shape != null) GuitarAudioEngine.playChord(
                    requireContext(), shape, downstroke = (beat % 2 == 0), volume = 0.40f
                )
            }
            notesByBeat[beat]?.forEach { note ->
                GuitarAudioEngine.playString(requireContext(), note.stringIndex, note.fret, 0.48f, 130L)
            }
            val positionSeconds = beat * 60.0 / localBpm.coerceIn(60, 180)
            applyVideoTime(positionSeconds)
            status?.text = "Gitarren-Playback · Zeile " + (lineIndex + 1) + "/" + lines.size + " · " + localBpm + " BPM"
            if (autoScroll && lineIndex in rows.indices && beat % 4 == 0) {
                scroll.post { if (localPlaying) scroll.smoothScrollTo(0, (rows[lineIndex].top - scroll.height / 3).coerceAtLeast(0)) }
            }
            localBeat++
            val next = Runnable { scheduleLocalBeat(token) }
            localSongPlaybackTask = next
            localSongPlaybackHandler.postDelayed(next, (60000L / localBpm.coerceIn(60, 180)).coerceAtLeast(250L))
        }
        localPlayButton.setOnClickListener {
            if (localPlaying) {
                pauseLocalPlayback(reset = false)
            } else {
                if (localBeat >= totalLocalBeats) localBeat = 0
                localPlaying = true
                localSongPlaybackToken++
                val token = localSongPlaybackToken
                localPlayButton.text = "Ⅱ  Pause"
                scheduleLocalBeat(token)
            }
        }
        localStopButton.setOnClickListener { pauseLocalPlayback(reset = true) }
        tempo.setOnSeekBarChangeListener(object : android.widget.SeekBar.OnSeekBarChangeListener {
            override fun onProgressChanged(seekBar: android.widget.SeekBar?, progress: Int, fromUser: Boolean) {
                localBpm = (progress + 60).coerceIn(60, 180)
                tempoLabel.text = "$localBpm BPM"
            }
            override fun onStartTrackingTouch(seekBar: android.widget.SeekBar?) = Unit
            override fun onStopTrackingTouch(seekBar: android.widget.SeekBar?) = Unit
        })

        val manual = button("Zeitmarke für aktuelle Zeile setzen")
'''
    ui = ui.replace(anchor, player, 1)

if "manual.visibility = if (web == null) View.GONE else View.VISIBLE" not in ui:
    ui = ui.replace("        root.addView(manual)\n\n        scroll", "        manual.visibility = if (web == null) View.GONE else View.VISIBLE\n        root.addView(manual)\n\n        scroll", 1)

if "SAITENWERK_MELODY_FULL_SONG_V2" not in melody:
    melody = melody.replace('''        val lines=lyrics.lines().count{it.isNotBlank()}.coerceIn(8,32)
''', '''        val lines=lyrics.lines().map { it.replaceFirst(Regex("""^\[\[CHORDS:[^]]+]]"""), "").trim() }
            .count { it.count(Char::isLetter) >= 2 }.coerceIn(1,256)
        // SAITENWERK_MELODY_FULL_SONG_V2
''', 1)
    old_tab = '''    fun tab(notes:List<SongbookMelodyNote>):String {
        if(notes.isEmpty()) return "Keine Akkorde für eine Melodie erkannt."
        return (5 downTo 0).joinToString("\\n") { string ->
            val label=listOf("e","B","G","D","A","E")[5-string]
            label+"|"+notes.joinToString("|") { n->if(n.stringIndex==string) n.fret.toString().padStart(2,'-') else "--" }+"|"
        }
    }
'''
    new_tab = '''    fun tab(notes:List<SongbookMelodyNote>):String {
        if(notes.isEmpty()) return "Keine Melodienoten vorhanden."
        val visible = notes.filter { it.startBeat.toInt() in 0..31 }.groupBy { it.startBeat.toInt() }
        val lastBeat = visible.keys.maxOrNull() ?: return "Keine Melodienoten vorhanden."
        val rows = (5 downTo 0).map { string ->
            val tuning = listOf("E", "A", "D", "G", "B", "e")[string]
            val bars = (0..lastBeat).chunked(4).joinToString("|") { beats ->
                beats.joinToString("") { beat ->
                    val note = visible[beat]?.firstOrNull { it.stringIndex == string }
                    if (note == null) "---" else note.fret.toString().padEnd(3, '-')
                }
            }
            tuning + "|" + bars + "|"
        }
        return rows.joinToString("\\n") + if (notes.any { it.startBeat.toInt() > 31 }) "\\n… weitere Takte im Player" else ""
    }
'''
    if old_tab not in melody:
        raise SystemExit("TAB renderer anchor missing")
    melody = melody.replace(old_tab, new_tab, 1)

if "SAITENWERK_MELODY_CACHE_V2" not in ui:
    old = '''        var notes=read().ifEmpty { SongbookMelodyGenerator.generate(chordNames,melodyLyrics,song.id).also(::save) }
'''
    new = '''        val melodyVersionKey = "melody_version_" + song.id
        var notes = if (prefs.getInt(melodyVersionKey, 0) < 2) {
            SongbookMelodyGenerator.generate(chordNames, melodyLyrics, song.id).also {
                save(it)
                prefs.edit().putInt(melodyVersionKey, 2).apply()
            }
        } else read().ifEmpty { SongbookMelodyGenerator.generate(chordNames, melodyLyrics, song.id).also(::save) }
        // SAITENWERK_MELODY_CACHE_V2
'''
    if old not in ui:
        raise SystemExit("Melody cache anchor missing")
    ui = ui.replace(old, new, 1)

ui_path.write_text(ui, encoding="utf-8")
melody_path.write_text(melody, encoding="utf-8")

checks = {
    "local player lifecycle": "SAITENWERK_SONGBOOK_LOCAL_PLAYER_LIFECYCLE_V1" in ui,
    "offline player controls": "SAITENWERK_SONGBOOK_OFFLINE_PLAYER_V1" in ui and 'button("▶  Start")' in ui,
    "tempo control": 'contentDescription = "Songtempo in BPM"' in ui and "localBpm = (progress + 60)" in ui,
    "shared guitar engine": "GuitarAudioEngine.playChord" in ui and "GuitarAudioEngine.playString" in ui,
    "melody uses extracted line chords": "SongbookMelodyGenerator.generate(visibleSongChords, lines.joinToString" in ui,
    "generated melody inside lyrics scroll": "showGeneratedMelody(song, lyrics, visibleSongChords)" in ui and "target.addView(panel" in ui,
    "all song chords visible": "SAITENWERK_SONGBOOK_VISIBLE_CHORD_UNION_V1" in ui,
    "compact scrollable detail layout": "SAITENWERK_SONGBOOK_LAYOUT_COMPACT_V1" in ui and "lyrics.addView(chordDiagram" in ui,
    "filtered lyric source of truth": "lyric.isNotBlank() && !lyric.equals(song.title.trim(), ignoreCase = true)" in ui,
    "lifecycle stops preview and player": "melodyHandler.removeCallbacksAndMessages(null)" in ui and "stopSongbookPlayback()" in ui,
    "full song melody": "SAITENWERK_MELODY_FULL_SONG_V2" in melody,
    "readable tablature": 'padEnd(3, \'-\')' in melody and "padStart(2,'-')" not in melody,
}
failed = [name for name, ok in checks.items() if not ok]
if failed:
    raise SystemExit("Songbook Premium Player incomplete: " + ", ".join(failed))
print("SONGBOOK PREMIUM PLAYER 1153: PASS – scroll viewport, chord union, full-song TAB, tempo-controlled offline guitar playback and lifecycle validated.")
