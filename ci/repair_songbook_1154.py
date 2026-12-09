#!/usr/bin/env python3
"""Saitenwerk Songbook repair 1154: viewport, bounded import, deterministic offline sync."""
from pathlib import Path
import os
root=Path(os.environ["PROJECT_DIR"])
p=root/"app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
g=root/"app/src/main/java/de/saitenwerk/app/SongbookMelodyGenerator.kt"
s=p.read_text(encoding="utf-8")
m=g.read_text(encoding="utf-8")

if "SAITENWERK_SONGBOOK_VIEWPORT_TOP_V2" not in s:
    anchor='''            root.addView(missing)
        }

        root.addView(currentChord, LinearLayout.LayoutParams(-1, dp(42).toInt()).apply { topMargin = dp(5); bottomMargin = dp(5) })
'''
    insert='''            root.addView(missing)
        }

        // SAITENWERK_SONGBOOK_VIEWPORT_TOP_V2
        val lyrics = LinearLayout(requireContext()).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(8), dp(8), dp(8), dp(28))
        }
        scroll.addView(lyrics)
        root.addView(label("LIEDTEXT", 12f, Color.rgb(224,157,91)))
        root.addView(scroll, LinearLayout.LayoutParams(-1, 0, 1f))
        root.addView(currentChord, LinearLayout.LayoutParams(-1, dp(38).toInt()).apply { topMargin = dp(3); bottomMargin = dp(3) })
'''
    if anchor not in s: raise SystemExit("Songbook viewport insertion anchor missing")
    s=s.replace(anchor,insert,1)
    old='''        scroll
        // SAITENWERK_LYRICS_EMPTY_STATE_V1
        root.addView(label("LIEDTEXT", 12f, Color.rgb(224,157,91)))
        if (lines.isEmpty()) root.addView(label(
            "Für diesen Song wurde im PDF kein lesbarer Liedtext gespeichert. Bitte den PDF-Importbericht prüfen.",
            14f, Color.LTGRAY))
        val lyrics = LinearLayout(requireContext()).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(8), dp(10), dp(8), dp(36))
        }
        scroll.addView(lyrics)
        root.addView(scroll, LinearLayout.LayoutParams(-1, 0, 1f))

'''
    if old not in s: raise SystemExit("Old Songbook viewport block missing")
    s=s.replace(old,"        // Lyrics viewport is mounted above the transport controls.\n\n",1)
    s=s.replace("playerCard.addView(web, LinearLayout.LayoutParams(-1, dp(160)))","playerCard.addView(web, LinearLayout.LayoutParams(-1, dp(120)))",1)
    s=s.replace("LinearLayout.LayoutParams(-1, dp(44)))\n        root.addView(playerCard)","LinearLayout.LayoutParams(-1, dp(38)))\n        root.addView(playerCard)",1)
    s=s.replace("        var scrollHeaderIndex = 0\n","""        if (lines.isEmpty()) lyrics.addView(label(
            "Für diesen Song wurde im PDF kein lesbarer Liedtext gespeichert. Bitte den PDF-Importbericht prüfen.",
            14f, Color.LTGRAY), 0)
        var scrollHeaderIndex = 0
""",1)
    s += "\n// SAITENWERK_SONGBOOK_VIEWPORT_TOP_V2\n"

if "SAITENWERK_SONGBOOK_LOCAL_SYNC_OWNERSHIP_V2" not in s:
    s=s.replace("        var activeLine = -1\n","        var activeLine = -1\n        var localPlaybackActive = false\n",1)
    s=s.replace("activity?.runOnUiThread { applyVideoTime(seconds) }","activity?.runOnUiThread { if (!localPlaybackActive) applyVideoTime(seconds) }",1)
    s=s.replace("""if (seconds != null && seconds.isFinite() && seconds >= 0.0) {
                        applyVideoTime(seconds)
                    }""","""if (!localPlaybackActive && seconds != null && seconds.isFinite() && seconds >= 0.0) {
                        applyVideoTime(seconds)
                    }""",1)
    s += "\n// SAITENWERK_SONGBOOK_LOCAL_SYNC_OWNERSHIP_V2\n"

a=s.find("        // SAITENWERK_SONGBOOK_OFFLINE_PLAYER_V1")
b=s.find("\n        val manual = button(\"Zeitmarke für aktuelle Zeile setzen\")",a)
if a<0 or b<0: raise SystemExit("Offline player block boundaries missing")
if "SAITENWERK_SONGBOOK_OFFLINE_PLAYER_V2" not in s:
    player=r'''        // SAITENWERK_SONGBOOK_OFFLINE_PLAYER_V2
        var localBpm = 78
        var localBeat = 0
        var localPlaying = false
        var localStartElapsedRealtime = 0L
        val localLineStartBeats = SongbookMelodyGenerator.lineStartBeats(lines)
        val totalLocalBeats = SongbookMelodyGenerator.totalBeats(lines)
        val generatedNotes = SongbookMelodyGenerator.generate(visibleSongChords, lines.joinToString("\n"), song.id)
        val notesByBeat = generatedNotes.groupBy { it.startBeat.toInt() }
        val localChordsByLine = lines.mapIndexed { lineIndex, line ->
            val positioned = Regex("""^\[\[CHORDS:([^]]+)]]""").find(line)?.groupValues?.getOrNull(1)
                ?.split(",")?.map { it.substringBefore("@").trim() }?.filter { it.isNotBlank() }.orEmpty()
            val fallback = chordMap.optString(lineIndex.toString(), "").split("·").map { it.trim() }.filter { it.isNotBlank() }
            when {
                positioned.isNotEmpty() -> positioned
                fallback.isNotEmpty() -> fallback
                song.chords.isNotEmpty() -> listOf(song.chords[(lineIndex / 2).coerceAtMost(song.chords.lastIndex)])
                else -> listOf(listOf("C", "Am", "F", "G")[lineIndex % 4])
            }
        }
        val localPlayerCard = card().apply { setPadding(dp(10), dp(6), dp(10), dp(6)) }
        localPlayerCard.addView(label("GITARREN-PLAYER · OFFLINE", 11f, Color.rgb(224,157,91)))
        localPlayerCard.addView(label(
            if (visibleSongChords.isEmpty()) "Neu komponierte Melodie · Vorschlagsakkorde C–Am–F–G."
            else "Neu komponierte Melodie · erkannte Song-Akkorde.",
            9f, Color.LTGRAY
        ))
        val localControls = LinearLayout(requireContext()).apply { orientation = LinearLayout.HORIZONTAL }
        val localPlayButton = button("▶  Start")
        val localStopButton = button("■  Stopp")
        localControls.addView(localPlayButton, LinearLayout.LayoutParams(0, dp(38), 1f).apply { rightMargin = dp(5) })
        localControls.addView(localStopButton, LinearLayout.LayoutParams(0, dp(38), 1f))
        localPlayerCard.addView(localControls)
        val tempoRow = LinearLayout(requireContext()).apply { orientation = LinearLayout.HORIZONTAL; gravity = android.view.Gravity.CENTER_VERTICAL }
        val tempoLabel = label("78 BPM", 10f, Color.rgb(255,205,135)).apply { minWidth = dp(48) }
        val tempo = android.widget.SeekBar(requireContext()).apply { max = 100; progress = 18; contentDescription = "Songtempo in BPM" }
        tempoRow.addView(tempoLabel)
        tempoRow.addView(tempo, LinearLayout.LayoutParams(0, dp(30), 1f))
        localPlayerCard.addView(tempoRow)
        root.addView(localPlayerCard)

        fun pauseLocalPlayback(reset: Boolean = false) {
            localPlaying = false
            localPlaybackActive = false
            localSongPlaybackToken++
            localSongPlaybackTask?.let { localSongPlaybackHandler.removeCallbacks(it) }
            localSongPlaybackTask = null
            GuitarAudioEngine.stopAll()
            if (reset) localBeat = 0
            localPlayButton.text = if (reset) "▶  Start" else "▶  Fortsetzen"
            if (reset) status?.text = "Gitarren-Playback gestoppt."
        }
        fun scheduleLocalBeat(token: Int) {
            if (!localPlaying || token != localSongPlaybackToken) return
            if (localBeat >= totalLocalBeats || lines.isEmpty()) {
                pauseLocalPlayback(reset = true)
                status?.text = "Gitarren-Playback abgeschlossen."
                localPlayButton.text = "↻  Erneut abspielen"
                return
            }
            val beat = localBeat
            val lineIndex = localLineStartBeats.indexOfLast { it <= beat }.coerceIn(0, lines.lastIndex)
            val beatInLine = beat - localLineStartBeats[lineIndex]
            val beatsInLine = SongbookMelodyGenerator.beatsForLine(lines[lineIndex])
            val lineChords = localChordsByLine.getOrNull(lineIndex).orEmpty()
            val chordIndex = if (lineChords.isEmpty()) -1 else
                (beatInLine * lineChords.size / beatsInLine.coerceAtLeast(1)).coerceIn(0, lineChords.lastIndex)
            if (chordIndex >= 0 && beatInLine % 2 == 0) {
                val chordName = lineChords[chordIndex]
                val shape = ChordLibrary.all.firstOrNull { it.name.equals(chordName, ignoreCase = true) }
                if (shape != null) GuitarAudioEngine.playChord(requireContext(), shape, downstroke = (beatInLine % 4 == 0), volume = 0.38f)
            }
            notesByBeat[beat]?.forEach { note ->
                GuitarAudioEngine.playString(requireContext(), note.stringIndex, note.fret, 0.46f, 150L)
            }
            val previousLine = activeLine
            activeLine = lineIndex
            songbookActiveLine = lineIndex
            if (previousLine != lineIndex) {
                refreshRows()
                if (autoScroll && lineIndex in rows.indices) scroll.post {
                    if (localPlaying && activeLine == lineIndex)
                        scroll.smoothScrollTo(0, (rows[lineIndex].top - scroll.height / 3).coerceAtLeast(0))
                }
            }
            val activeChord = lineChords.getOrNull(chordIndex).orEmpty()
            currentChord.text = "AKKORD JETZT: " + activeChord.ifBlank { "—" }
            chordDiagram.setChord(activeChord)
            status?.text = "Gitarren-Playback · Zeile " + (lineIndex + 1) + "/" + lines.size + " · " + localBpm + " BPM"
            localBeat++
            val beatMillis = 60000.0 / localBpm.coerceIn(60, 160)
            val nextDeadline = localStartElapsedRealtime + (localBeat * beatMillis).toLong()
            val delay = (nextDeadline - android.os.SystemClock.elapsedRealtime()).coerceAtLeast(0L)
            val next = Runnable { scheduleLocalBeat(token) }
            localSongPlaybackTask = next
            localSongPlaybackHandler.postDelayed(next, delay)
        }
        localPlayButton.setOnClickListener {
            if (localPlaying) pauseLocalPlayback(reset = false) else {
                if (lines.isEmpty() || totalLocalBeats <= 0) {
                    status?.text = "Für diesen Song ist kein lesbarer Liedtext vorhanden."
                    return@setOnClickListener
                }
                if (localBeat >= totalLocalBeats) localBeat = 0
                localPlaying = true
                localPlaybackActive = true
                web?.evaluateJavascript("if(window.pauseVideo){window.pauseVideo();} else if(window.player && player.pauseVideo){player.pauseVideo();}", null)
                localStartElapsedRealtime = android.os.SystemClock.elapsedRealtime() -
                    (localBeat * 60000L / localBpm.coerceIn(60, 160))
                localSongPlaybackToken++
                val token = localSongPlaybackToken
                localPlayButton.text = "Ⅱ  Pause"
                scheduleLocalBeat(token)
            }
        }
        localStopButton.setOnClickListener { pauseLocalPlayback(reset = true) }
        tempo.setOnSeekBarChangeListener(object : android.widget.SeekBar.OnSeekBarChangeListener {
            override fun onProgressChanged(seekBar: android.widget.SeekBar?, progress: Int, fromUser: Boolean) {
                localBpm = (progress + 60).coerceIn(60, 160)
                tempoLabel.text = "$localBpm BPM"
                if (localPlaying) localStartElapsedRealtime = android.os.SystemClock.elapsedRealtime() -
                    (localBeat * 60000L / localBpm)
            }
            override fun onStartTrackingTouch(seekBar: android.widget.SeekBar?) = Unit
            override fun onStopTrackingTouch(seekBar: android.widget.SeekBar?) = Unit
        })
'''
    s=s[:a]+player+s[b:]

# Final TOC entry has no next-song boundary: cap its trailing appendix/index tail.
if "SAITENWERK_PDF_FINAL_SONG_BOUND_V2" not in s:
    s=s.replace('''        usable.forEachIndexed { index, pair ->
            if (index % 5 == 0 || index == usable.lastIndex) {
                progress("Songtexte und Akkorde werden zusammengeführt: Song " + (index + 1) + " von " + usable.size,
                    index + 1, usable.size.coerceAtLeast(1))
            }
''','''        usable.forEachIndexed { index, pair ->
            progress("Songtexte und Akkorde werden zusammengeführt: Song " + (index + 1) + " von " + usable.size,
                index + 1, usable.size.coerceAtLeast(1))
''',1)
    old='''            val nextPage = nextPair?.second ?: (lastPdfPage + 1)
            if (nextPage > startPage + 1) {
                for (page in (startPage + 1) until nextPage) {
                    pages[page]?.lines()?.let { bodyLines += it }
                }
            }
'''
    new='''            // The final TOC entry has no following song boundary. Never absorb an unbounded appendix.
            val nextPage = nextPair?.second ?: minOf(lastPdfPage + 1, startPage + 13)
            if (nextPage > startPage + 1) {
                for (page in (startPage + 1) until nextPage) {
                    if (index == usable.lastIndex) progress(
                        "Letzter Song: PDF-Seite " + page + " von " + (nextPage - 1) + " wird ergänzt…",
                        page - startPage, (nextPage - startPage - 1).coerceAtLeast(1)
                    )
                    pages[page]?.lines()?.let { bodyLines += it }
                }
            }
'''
    if old not in s: raise SystemExit("Final PDF song boundary anchor missing")
    s=s.replace(old,new,1)
    s=s.replace('''            if (body.isNotBlank()) {
                result += SongbookSong(
                    title = title.take(120), artist = artist.take(100), lyrics = body,
                    chords = extractChords(body), source = source
                )
            }
        }
        return result.takeIf { it.size >= 3 } ?: emptyList()
''','''            if (body.isNotBlank()) {
                progress("Song " + (index + 1) + " von " + usable.size + ": Akkorde und Textstruktur werden abgeschlossen…",
                    index + 1, usable.size.coerceAtLeast(1))
                result += SongbookSong(
                    title = title.take(120), artist = artist.take(100), lyrics = body,
                    chords = extractChords(body), source = source
                )
            }
        }
        progress("PDF-Songaufteilung abgeschlossen: " + result.size + " Songs", usable.size, usable.size.coerceAtLeast(1))
        // SAITENWERK_PDF_FINAL_SONG_BOUND_V2
        return result.takeIf { it.size >= 3 } ?: emptyList()
''',1)
    s += "\n// SAITENWERK_PDF_FINAL_SONG_BOUND_V2\n"

# Database write progress and built-in catalog protection.
if "SAITENWERK_PDF_IMPORT_PHASES_V2" not in s:
    s=s.replace('''    fun replacePdfSongs(uri: String, songs: List<SongbookSong>): Int {
''','''    fun replacePdfSongs(uri: String, songs: List<SongbookSong>, progress: (String, Int, Int) -> Unit = { _, _, _ -> }): Int {
''',1)
    s=s.replace('''            val newIds = linkedSetOf<Long>()
            songs.forEach { newIds += upsert(it) }
''','''            val newIds = linkedSetOf<Long>()
            songs.forEachIndexed { index, song ->
                progress("Datenbank: Song " + (index + 1) + " von " + songs.size + " wird gespeichert…", index + 1, songs.size.coerceAtLeast(1))
                newIds += upsert(song)
            }
''',1)
    s=s.replace('''if (referenceCount == 0) db.delete("songs", "id=?", arrayOf(id.toString()))''','''if (referenceCount == 0) db.delete("songs", "id=? AND source <> 'builtin:public-domain'", arrayOf(id.toString()))''',1)
    oldcb='''                val songs=SongbookLayoutImporter.importPdf(
                    context.applicationContext,uri,uri.toString()
                ) { message,current,total ->
                    activity.runOnUiThread {
                        if(!activity.isFinishing && statusDialog.isShowing) {
                            statusText.text=message
                            statusProgress.max=total.coerceAtLeast(1)
                            statusProgress.progress=current.coerceIn(0,statusProgress.max)
                        }
                    }
                }
'''
    newcb='''                fun reportImportProgress(message:String,current:Int,total:Int) {
                    activity.runOnUiThread {
                        if(!activity.isFinishing && statusDialog.isShowing) {
                            statusText.text=message
                            statusProgress.max=total.coerceAtLeast(1)
                            statusProgress.progress=current.coerceIn(0,statusProgress.max)
                        }
                    }
                }
                val songs=SongbookLayoutImporter.importPdf(
                    context.applicationContext,uri,uri.toString(), ::reportImportProgress
                )
                reportImportProgress("PDF-Analyse abgeschlossen · " + songs.size + " Songs werden geprüft…", 0, songs.size.coerceAtLeast(1))
'''
    if oldcb not in s: raise SystemExit("PDF import callback anchor missing")
    s=s.replace(oldcb,newcb,1)
    stale='''                activity.runOnUiThread {
                    if(!activity.isFinishing && statusDialog.isShowing) {
                        statusText.text="Liedanfänge werden ausgewertet…"
                        statusProgress.max=100
                        statusProgress.progress=100
                    }
                }
'''
    s=s.replace(stale,"",1)
    s=s.replace('''                val invalidSongs=songs.filter { song ->
''','''                reportImportProgress("Liedtexte, Titel und Akkorde werden geprüft…", 0, songs.size.coerceAtLeast(1))
                val invalidSongs=songs.filter { song ->
''',1)
    s=s.replace('''                val savedCount=db.replacePdfSongs(uri.toString(),songs)
''','''                reportImportProgress("Prüfung abgeschlossen · Songs werden in der Datenbank gespeichert…", 0, songs.size.coerceAtLeast(1))
                val savedCount=db.replacePdfSongs(uri.toString(),songs, ::reportImportProgress)
                reportImportProgress("Datenbankeinträge werden zurückgelesen und geprüft…", 0, 1)
''',1)
    oldmel='''                // SAITENWERK_PERSIST_ALL_IMPORTED_MELODIES_V1
                val melodyPrefs=context.getSharedPreferences("songbook_melodies_v1",Context.MODE_PRIVATE)
                val melodyEditor=melodyPrefs.edit()
                var generatedMelodyCount=0
                persisted.forEach { importedSong ->
                    val generated=SongbookMelodyGenerator.generate(importedSong.chords,importedSong.lyrics,importedSong.id)
                    if(generated.isNotEmpty()) {
                        val notes=org.json.JSONArray()
                        generated.forEach { note -> notes.put(org.json.JSONObject().put("s",note.stringIndex).put("f",note.fret).put("b",note.startBeat).put("d",note.durationBeats).put("m",note.midi)) }
                        melodyEditor.putString("melody_"+importedSong.id,notes.toString())
                        generatedMelodyCount++
                    }
                }
                melodyEditor.apply()
                db.registerPdf(uri.toString(),displayName,savedCount)
'''
    newmel='''                reportImportProgress("Datenbankprüfung erfolgreich · PDF wird abgeschlossen…", 1, 1)
                // Melodies are generated and cached when a song is opened, not in bulk during PDF import.
                db.registerPdf(uri.toString(),displayName,savedCount)
                val generatedMelodyCount = 0
                // SAITENWERK_PDF_IMPORT_PHASES_V2
'''
    if oldmel not in s: raise SystemExit("Bulk melody import block missing")
    s=s.replace(oldmel,newmel,1)
    s=s.replace('''"\\\\n\\\\n" + generatedMelodyCount + " Gitarrenmelodien wurden offline neu komponiert und gespeichert. Fehlende Texte oder Akkorde sind im Diagnosebericht einzeln aufgeführt."''','''"\\\\n\\\\nDie Gitarrenmelodien werden beim Öffnen des jeweiligen Songs offline komponiert. Fehlende Texte oder Akkorde sind im Diagnosebericht einzeln aufgeführt."''',1)
    s=s.replace('''        val melodyVersionKey = "melody_version_" + song.id
        var notes = if (prefs.getInt(melodyVersionKey, 0) < 2) {''','''        val melodyVersionKey = "melody_version_" + song.id
        var notes = if (prefs.getInt(melodyVersionKey, 0) < 3) {''',1)
    s=s.replace('''prefs.edit().putInt(melodyVersionKey, 2).apply()''','''prefs.edit().putInt(melodyVersionKey, 3).apply()''',1)
    s += "\n// SAITENWERK_PDF_IMPORT_PHASES_V2\n"

# Share one lyric-aware beat map between the generated notes and player transport.
if "SAITENWERK_MELODY_LYRIC_BEAT_MAP_V2" not in m:
    m=m.replace('''    fun generate(chords:List<String>,lyrics:String,seed:Long):List<SongbookMelodyNote> {
''','''    fun beatsForLine(line:String):Int {
        val clean=line.replaceFirst(Regex("""^\\\\[\\\\[CHORDS:[^]]+]]"""), "")
        val words=Regex("\\\\\\\\S+").findAll(clean).count()
        val letters=clean.count { it.isLetter() }
        return if(words>=6 || letters>=38) 8 else 4
    }
    fun lineStartBeats(lines:List<String>):List<Int> {
        var cursor=0
        return lines.map { line -> cursor.also { cursor += beatsForLine(line) } }
    }
    fun totalBeats(lines:List<String>):Int = lines.sumOf(::beatsForLine)

    fun generate(chords:List<String>,lyrics:String,seed:Long):List<SongbookMelodyNote> {
''',1)
    oldgen='''        val lines=lyrics.lines().map { it.replaceFirst(Regex("""^\\\\[\\\\[CHORDS:[^]]+]]"""), "").trim() }
            .count { it.count(Char::isLetter) >= 2 }.coerceIn(1,256)
        // SAITENWERK_MELODY_FULL_SONG_V2
        repeat(lines) { bar ->
            val chord=progression[bar%progression.size]
            val scale=if(chord.first.contains("m",true)) intArrayOf(0,2,3,5,7,8,10) else intArrayOf(0,2,4,5,7,9,11)
            repeat(4) { beat ->
                val interval=if(beat%2==0) chord.third[(bar+beat)%chord.third.size] else scale[(bar+beat+random.nextInt(2))%scale.size]
                val midi=(60+chord.second+interval+(if(beat==3 && bar%2==1) 12 else 0)).coerceIn(55,79)
                val pos=position(midi)
                result+=SongbookMelodyNote(pos.first,pos.second,bar*4.0+beat,0.82,midi)
            }
        }
'''
    newgen='''        val lyricLines=lyrics.lines().map { it.replaceFirst(Regex("""^\\\\[\\\\[CHORDS:[^]]+]]"""), "").trim() }
            .filter { it.count(Char::isLetter) >= 2 }.take(256)
        // SAITENWERK_MELODY_FULL_SONG_V2
        var beatCursor=0
        lyricLines.forEachIndexed { lineIndex,line ->
            val chord=progression[lineIndex%progression.size]
            val scale=if(chord.first.contains("m",true)) intArrayOf(0,2,3,5,7,8,10) else intArrayOf(0,2,4,5,7,9,11)
            val lineBeats=beatsForLine(line)
            repeat(lineBeats) { beat ->
                val interval=if(beat%2==0) chord.third[(lineIndex+beat/2)%chord.third.size] else scale[(lineIndex+beat+random.nextInt(2))%scale.size]
                val midi=(60+chord.second+interval+(if(beat==lineBeats-1 && lineIndex%2==1) 12 else 0)).coerceIn(55,79)
                val pos=position(midi)
                result+=SongbookMelodyNote(pos.first,pos.second,beatCursor+beat.toDouble(),0.82,midi)
            }
            beatCursor+=lineBeats
        }
        // SAITENWERK_MELODY_LYRIC_BEAT_MAP_V2
'''
    if oldgen not in m: raise SystemExit("Melody generator timeline anchor missing")
    m=m.replace(oldgen,newgen,1)

p.write_text(s,encoding="utf-8")
g.write_text(m,encoding="utf-8")
checks={
 "viewport before transport":"SAITENWERK_SONGBOOK_VIEWPORT_TOP_V2" in s and s.find("SAITENWERK_SONGBOOK_VIEWPORT_TOP_V2")<s.find("root.addView(currentChord"),
 "one weighted lyrics viewport":s.count("root.addView(scroll, LinearLayout.LayoutParams(-1, 0, 1f))")==1,
 "offline player owns lyric sync":"localPlaybackActive" in s and "if (!localPlaybackActive) applyVideoTime(seconds)" in s and "applyVideoTime(positionSeconds)" not in s,
 "lyric beat offsets shared":"lineStartBeats(lines)" in s and "indexOfLast { it <= beat }" in s and "SAITENWERK_MELODY_LYRIC_BEAT_MAP_V2" in m,
 "absolute beat scheduler":"localStartElapsedRealtime + (localBeat * beatMillis).toLong()" in s,
 "final song bounded":"minOf(lastPdfPage + 1, startPage + 13)" in s,
 "progress through database":"Datenbank: Song" in s and "PDF-Analyse abgeschlossen" in s and "Datenbankeinträge werden zurückgelesen" in s,
 "lazy melody generation":"Die Gitarrenmelodien werden beim Öffnen" in s and "SAITENWERK_PERSIST_ALL_IMPORTED_MELODIES_V1" not in s,
 "built-in songs protected":"id=? AND source <> 'builtin:public-domain'" in s,
}
failed=[k for k,v in checks.items() if not v]
if failed: raise SystemExit("Songbook 1154 checks failed: "+", ".join(failed))
print("SONGBOOK REPAIR 1154: PASS")
