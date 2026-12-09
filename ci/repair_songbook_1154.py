#!/usr/bin/env python3
"""Songbook 1156: lyric viewport, PDF completion and deterministic offline synchronization."""
from pathlib import Path
import os

root=Path(os.environ["PROJECT_DIR"])
p=root/"app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
g=root/"app/src/main/java/de/saitenwerk/app/SongbookMelodyGenerator.kt"
s=p.read_text(encoding="utf-8")
m=g.read_text(encoding="utf-8")

def rep(old,new,label,count=1):
    global s
    found=s.count(old)
    if found != count:
        raise SystemExit(f"{label}: expected {count}, found {found}")
    s=s.replace(old,new,count)

# Lyrics get the available height immediately below the video; transport moves into a compact footer.
if "SAITENWERK_SONGBOOK_LYRICS_VIEWPORT_V3" not in s:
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
    new='''        // SAITENWERK_SONGBOOK_LYRICS_VIEWPORT_V3
        val lyrics = LinearLayout(requireContext()).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(8), dp(8), dp(8), dp(24))
        }
        lyrics.addView(label("LIEDTEXT", 12f, Color.rgb(224,157,91)))
        if (lines.isEmpty()) lyrics.addView(label(
            "Für diesen Song wurde im PDF kein lesbarer Liedtext gespeichert. Bitte den PDF-Importbericht prüfen.",
            14f, Color.LTGRAY))
        scroll.addView(lyrics)
        root.addView(scroll, LinearLayout.LayoutParams(-1, 0, 1f))
'''
    rep(old,new,"lyrics viewport")
    rep('playerCard.addView(web, LinearLayout.LayoutParams(-1, dp(160)))',
        'playerCard.addView(web, LinearLayout.LayoutParams(-1, dp(118)))',"video height")
    rep('playerCard.addView(youtubeActions, LinearLayout.LayoutParams(-1, dp(44)))',
        'playerCard.addView(youtubeActions, LinearLayout.LayoutParams(-1, dp(36)))',"video actions height")
    anchor='''        root.addView(currentChord, LinearLayout.LayoutParams(-1, dp(42).toInt()).apply { topMargin = dp(5); bottomMargin = dp(5) })
'''
    rep(anchor,'''        val footer = LinearLayout(requireContext()).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(0, dp(3), 0, 0)
        }
        footer.addView(currentChord, LinearLayout.LayoutParams(-1, dp(30).toInt()).apply { topMargin = dp(2); bottomMargin = dp(2) })
''',"footer")
    rep('''        root.addView(controls)
''','''        footer.addView(controls)
''',"controls footer")
    rep('''        root.addView(status)
''','''        footer.addView(status)
''',"status footer")
    rep('''        root.addView(localPlayerCard)
''','''        footer.addView(localPlayerCard)
''',"offline player footer")
    rep('''        root.addView(manual)
''','''        footer.addView(manual)
        root.addView(footer, LinearLayout.LayoutParams(-1, ViewGroup.LayoutParams.WRAP_CONTENT))
''',"footer mounting")
    # Move the weighted lyrics view above the compact footer, directly after the video card.
    s=s.replace(new,"",1)
    footer_anchor="        val footer = LinearLayout(requireContext()).apply {\n"
    if s.count(footer_anchor)!=1:
        raise SystemExit("lyrics/footer order anchor missing")
    s=s.replace(footer_anchor,new+"\n"+footer_anchor,1)
    rep('LinearLayout.LayoutParams(0, dp(44).toInt(), 1f)',
        'LinearLayout.LayoutParams(0, dp(36).toInt(), 1f)',"main transport height",2)
    rep('localControls.addView(localPlayButton, LinearLayout.LayoutParams(0, dp(44), 1f).apply { rightMargin = dp(5) })',
        'localControls.addView(localPlayButton, LinearLayout.LayoutParams(0, dp(36), 1f).apply { rightMargin = dp(5) })',"offline play height")
    rep('localControls.addView(localStopButton, LinearLayout.LayoutParams(0, dp(44), 1f))',
        'localControls.addView(localStopButton, LinearLayout.LayoutParams(0, dp(36), 1f))',"offline stop height")
    rep('LinearLayout.LayoutParams(0, dp(36), 1f))\n        localPlayerCard.addView(tempoRow)',
        'LinearLayout.LayoutParams(0, dp(28), 1f))\n        localPlayerCard.addView(tempoRow)',"tempo height")
    s += "\n// SAITENWERK_SONGBOOK_LYRICS_VIEWPORT_V3\n"

# While the offline guitar plays, YouTube callbacks and its 250ms poll must not move the lyrics.
if "SAITENWERK_SONGBOOK_LOCAL_SYNC_OWNER_V3" not in s:
    rep('''        var activeLine = -1
        var videoDuration = 0.0
''','''        var activeLine = -1
        var localPlaybackActive = false
        var videoDuration = 0.0
''',"local playback state")
    rep('''        fun applyVideoTime(seconds: Double) {
            val previousLine = activeLine
''','''        fun applyVideoTime(seconds: Double, localSource: Boolean = false) {
            if (localPlaybackActive && !localSource) return
            val previousLine = activeLine
''',"time owner guard")
    rep('''                        activity?.runOnUiThread { applyVideoTime(seconds) }
''','''                        activity?.runOnUiThread { if (!localPlaybackActive) applyVideoTime(seconds) }
''',"WebView callback guard")
    rep('''        var localPlaying = false
        val totalLocalBeats = lines.size.coerceAtLeast(1) * 4
''','''        var localPlaying = false
        val localLineStartBeats = SongbookMelodyGenerator.lineStartBeats(lines)
        val totalLocalBeats = SongbookMelodyGenerator.totalBeats(lines)
        var localStartElapsedRealtime = 0L
''',"shared lyric beat map")
    rep('''        fun installLocalTimeline() {
            playbackTimes.keys().asSequence().toList().forEach { playbackTimes.remove(it) }
            val secondsPerBeat = 60.0 / localBpm.coerceIn(60, 180)
            lines.indices.forEach { index -> playbackTimes.put(index.toString(), index * 4.0 * secondsPerBeat) }
        }
''','''        fun installLocalTimeline() {
            playbackTimes.keys().asSequence().toList().forEach { playbackTimes.remove(it) }
            val secondsPerBeat = 60.0 / localBpm.coerceIn(60, 180)
            localLineStartBeats.forEachIndexed { index, beat -> playbackTimes.put(index.toString(), beat * secondsPerBeat) }
            playbackTimes.put(lines.size.toString(), totalLocalBeats * secondsPerBeat)
        }
''',"variable timeline")
    rep('''            localPlaying = false
            localSongPlaybackToken++
''','''            localPlaying = false
            localPlaybackActive = false
            localSongPlaybackToken++
''',"pause owner reset")
    rep('''            installLocalTimeline()
            val beat = localBeat
            val lineIndex = (beat / 4).coerceIn(0, (lines.size - 1).coerceAtLeast(0))
            val lineChords = localChordsByLine.getOrNull(lineIndex).orEmpty()
            if (lineChords.isNotEmpty()) {
                val chordIndex = ((beat % 4) * lineChords.size / 4).coerceIn(0, lineChords.lastIndex)
''','''            val beat = localBeat
            val lineIndex = localLineStartBeats.indexOfLast { it <= beat }.coerceIn(0, (lines.size - 1).coerceAtLeast(0))
            val beatInLine = beat - localLineStartBeats[lineIndex]
            val beatsInLine = SongbookMelodyGenerator.beatsForLine(lines[lineIndex])
            val lineChords = localChordsByLine.getOrNull(lineIndex).orEmpty()
            if (lineChords.isNotEmpty()) {
                val chordIndex = (beatInLine * lineChords.size / beatsInLine.coerceAtLeast(1)).coerceIn(0, lineChords.lastIndex)
''',"beat-to-line map")
    rep('''                    requireContext(), shape, downstroke = (beat % 2 == 0), volume = 0.40f
''','''                    requireContext(), shape, downstroke = (beatInLine % 2 == 0), volume = 0.40f
''',"line-local strumming")
    rep('''            applyVideoTime(positionSeconds)
''','''            applyVideoTime(positionSeconds, localSource = true)
''',"local playback time source")
    rep('''            if (autoScroll && lineIndex in rows.indices && beat % 4 == 0) {
''','''            if (autoScroll && lineIndex in rows.indices && beatInLine == 0) {
''',"scroll at lyric start")
    rep('''            localBeat++
            val next = Runnable { scheduleLocalBeat(token) }
            localSongPlaybackTask = next
            localSongPlaybackHandler.postDelayed(next, (60000L / localBpm.coerceIn(60, 180)).coerceAtLeast(250L))
''','''            localBeat++
            val next = Runnable { scheduleLocalBeat(token) }
            localSongPlaybackTask = next
            val targetElapsed = localStartElapsedRealtime + (localBeat * 60000.0 / localBpm.coerceIn(60, 180)).toLong()
            val delay = (targetElapsed - android.os.SystemClock.elapsedRealtime()).coerceAtLeast(0L)
            localSongPlaybackHandler.postDelayed(next, delay)
''',"absolute beat clock")
    rep('''                localPlaying = true
                localSongPlaybackToken++
                val token = localSongPlaybackToken
''','''                installLocalTimeline()
                localPlaybackActive = true
                localPlaying = true
                web?.evaluateJavascript("if(window.pauseVideo){window.pauseVideo();} else if(window.player && player.pauseVideo){player.pauseVideo();}", null)
                localStartElapsedRealtime = android.os.SystemClock.elapsedRealtime() -
                    (localBeat * 60000.0 / localBpm.coerceIn(60, 180)).toLong()
                localSongPlaybackToken++
                val token = localSongPlaybackToken
''',"local start ownership")
    rep('''                tempoLabel.text = "$localBpm BPM"
''','''                tempoLabel.text = "$localBpm BPM"
                if (localPlaying) localStartElapsedRealtime = android.os.SystemClock.elapsedRealtime() -
                    (localBeat * 60000.0 / localBpm).toLong()
''',"tempo resync")
    rep('''                playerView.evaluateJavascript("(window.currentTime ? String(window.currentTime()) : '-1')") { raw ->
''','''                if (!localPlaybackActive) playerView.evaluateJavascript("(window.currentTime ? String(window.currentTime()) : '-1')") { raw ->
''',"poll owner guard")
    # applyVideoTime needs the final line end marker for the final line's karaoke fraction.
    rep('''                    .firstNotNullOfOrNull { idx -> if(playbackTimes.has(idx.toString())) playbackTimes.optDouble(idx.toString()) else null }
''','''                    .firstNotNullOfOrNull { idx -> if(playbackTimes.has(idx.toString())) playbackTimes.optDouble(idx.toString()) else null }
''',"next line lookup remains valid")
    s=s.replace("val nextStart = (activeLine + 1 until lines.size)","val nextStart = (activeLine + 1..lines.size)")
    s += "\n// SAITENWERK_SONGBOOK_LOCAL_SYNC_OWNER_V3\n"

# Bulk melody generation was repeated for every song at the end of import and could leave 214/214 looking frozen.
if "SAITENWERK_PDF_IMPORT_LAZY_MELODIES_V3" not in s:
    start=s.find("                // SAITENWERK_PERSIST_ALL_IMPORTED_MELODIES_V1")
    end=s.find("                db.registerPdf(uri.toString(),displayName,savedCount)",start)
    if start < 0 or end < 0:
        raise SystemExit("bulk melody generation block missing")
    s=s[:start]+'''                // SAITENWERK_PDF_IMPORT_LAZY_MELODIES_V3
                // Melodies are generated and cached when a song is opened, not for all imported songs in the import transaction.
'''+s[end:]
    rep(''' + "\\n\\n" + generatedMelodyCount + " Gitarrenmelodien wurden offline neu komponiert und gespeichert. Fehlende Texte oder Akkorde sind im Diagnosebericht einzeln aufgeführt."''',
        ''' + "\\n\\nGitarrenmelodien werden beim Öffnen des jeweiligen Songs offline erzeugt und zwischengespeichert. Fehlende Texte oder Akkorde sind im Diagnosebericht einzeln aufgeführt."''',
        "lazy melody completion message")

# Bound the last TOC entry and show real progress while its pages are merged.
if "SAITENWERK_PDF_FINAL_SONG_BOUND_V3" not in s:
    rep('''            val nextPage = nextPair?.second ?: (lastPdfPage + 1)
            if (nextPage > startPage + 1) {
                for (page in (startPage + 1) until nextPage) {
                    pages[page]?.lines()?.let { bodyLines += it }
                }
            }
''','''            val nextPage = nextPair?.second ?: minOf(lastPdfPage + 1, startPage + 13)
            if (nextPage > startPage + 1) {
                for (page in (startPage + 1) until nextPage) {
                    if (index == usable.lastIndex) progress(
                        "Letzter Song: PDF-Seite " + page + " von " + (nextPage - 1) + " wird ergänzt…",
                        page - startPage, (nextPage - startPage - 1).coerceAtLeast(1)
                    )
                    pages[page]?.lines()?.let { bodyLines += it }
                }
            }
''',"final song bound")
    rep('''            if (body.isNotBlank()) {
                result += SongbookSong(
                    title = title.take(120), artist = artist.take(100), lyrics = body,
                    chords = extractChords(body), source = source
                )
            }
        }
        return result.takeIf { it.size >= 3 } ?: emptyList()
''','''            if (body.isNotBlank()) {
                progress("Song " + (index + 1) + " von " + usable.size + ": Text und Akkorde fertiggestellt…",
                    index + 1, usable.size.coerceAtLeast(1))
                result += SongbookSong(
                    title = title.take(120), artist = artist.take(100), lyrics = body,
                    chords = extractChords(body), source = source
                )
            }
        }
        progress("PDF-Aufteilung abgeschlossen: " + result.size + " Songs", usable.size, usable.size.coerceAtLeast(1))
        // SAITENWERK_PDF_FINAL_SONG_BOUND_V3
        return result.takeIf { it.size >= 3 } ?: emptyList()
''',"merge completion progress")
    s += "\n// SAITENWERK_PDF_FINAL_SONG_BOUND_V3\n"

# Report database write/readback phases and preserve the public-domain catalog during PDF replacement.
if "SAITENWERK_PDF_IMPORT_PHASES_V3" not in s:
    rep('''    fun replacePdfSongs(uri: String, songs: List<SongbookSong>): Int {
''','''    fun replacePdfSongs(uri: String, songs: List<SongbookSong>, progress: (String, Int, Int) -> Unit = { _, _, _ -> }): Int {
''',"database API")
    rep('''            val newIds = linkedSetOf<Long>()
            songs.forEach { newIds += upsert(it) }
''','''            val newIds = linkedSetOf<Long>()
            songs.forEachIndexed { index, song ->
                progress("Datenbank: Song " + (index + 1) + " von " + songs.size + " wird gespeichert…", index + 1, songs.size.coerceAtLeast(1))
                newIds += upsert(song)
            }
''',"database write progress")
    rep('''if (referenceCount == 0) db.delete("songs", "id=?", arrayOf(id.toString()))''',
        '''if (referenceCount == 0) db.delete("songs", "id=? AND source <> 'builtin:public-domain'", arrayOf(id.toString()))''',
        "public domain delete protection")
    rep('''                val savedCount=db.replacePdfSongs(uri.toString(),songs)
''','''                activity.runOnUiThread { if(statusDialog.isShowing) statusText.text="PDF erkannt · " + songs.size + " Songs werden gespeichert…" }
                val savedCount=db.replacePdfSongs(uri.toString(),songs) { message,current,total ->
                    activity.runOnUiThread {
                        if(!activity.isFinishing && statusDialog.isShowing) {
                            statusText.text=message
                            statusProgress.max=total.coerceAtLeast(1)
                            statusProgress.progress=current.coerceIn(0,statusProgress.max)
                        }
                    }
                }
''',"database callback")
    rep('''                val persisted=db.all().filter { it.source==uri.toString() }
''','''                activity.runOnUiThread { if(statusDialog.isShowing) statusText.text="Datenbankeinträge werden zurückgelesen und geprüft…" }
                val persisted=db.all().filter { it.source==uri.toString() }
''',"readback progress")
    rep('''                db.registerPdf(uri.toString(),displayName,savedCount)
''','''                activity.runOnUiThread { if(statusDialog.isShowing) statusText.text="Import erfolgreich · Songbook wird aktualisiert…" }
                db.registerPdf(uri.toString(),displayName,savedCount)
''',"register progress")
    s += "\n// SAITENWERK_PDF_IMPORT_PHASES_V3\n"

# Melody note positions and lyric line timing use the same duration map.
if "SAITENWERK_MELODY_LYRIC_BEAT_MAP_V3" not in m:
    anchor='''    fun generate(chords:List<String>,lyrics:String,seed:Long):List<SongbookMelodyNote> {
'''
    if m.count(anchor) != 1:
        raise SystemExit("melody generator anchor missing")
    helpers='''    fun beatsForLine(line:String):Int {
        val clean=line.replaceFirst(Regex("""^\\[\\[CHORDS:[^]]+]]"""), "").trim()
        val words=Regex("\\\\S+").findAll(clean).count()
        val letters=clean.count { it.isLetter() }
        return if(words >= 10 || letters >= 65) 8 else if(words >= 6 || letters >= 38) 6 else 4
    }
    fun lineStartBeats(lines:List<String>):List<Int> {
        var cursor=0
        return lines.map { line -> cursor.also { cursor += beatsForLine(line) } }
    }
    fun totalBeats(lines:List<String>):Int = lines.sumOf(::beatsForLine)
    // SAITENWERK_MELODY_LYRIC_BEAT_MAP_V3

'''
    m=m.replace(anchor,helpers+anchor,1)
    old='''        val lines=lyrics.lines().map { it.replaceFirst(Regex("""^\\[\\[CHORDS:[^]]+]]"""), "").trim() }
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
    new='''        val lyricLines=lyrics.lines().map { it.replaceFirst(Regex("""^\\[\\[CHORDS:[^]]+]]"""), "").trim() }
            .filter { it.isNotBlank() }.take(256)
        // SAITENWERK_MELODY_FULL_SONG_V3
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
        // SAITENWERK_MELODY_LYRIC_BEAT_MAP_V3
'''
    if m.count(old) != 1:
        raise SystemExit("melody generator timeline source mismatch")
    m=m.replace(old,new,1)

p.write_text(s,encoding="utf-8")
g.write_text(m,encoding="utf-8")

checks={
 "lyrics above footer": "SAITENWERK_SONGBOOK_LYRICS_VIEWPORT_V3" in s and s.index("SAITENWERK_SONGBOOK_LYRICS_VIEWPORT_V3") < s.index("val footer ="),
 "footer contains controls": "footer.addView(localPlayerCard)" in s and "root.addView(footer," in s,
 "YouTube cannot override local time": "if (localPlaybackActive && !localSource) return" in s and "if (!localPlaybackActive) applyVideoTime(seconds)" in s,
 "shared variable lyric timeline": "lineStartBeats(lines)" in s and "beatsForLine(lines[lineIndex])" in s and "SAITENWERK_MELODY_LYRIC_BEAT_MAP_V3" in m,
 "absolute beat scheduler": "targetElapsed - android.os.SystemClock.elapsedRealtime()" in s,
 "last PDF song bounded": "minOf(lastPdfPage + 1, startPage + 13)" in s,
 "database phases": "Datenbank: Song" in s and "Datenbankeinträge werden zurückgelesen" in s,
 "no bulk melody generation": "SAITENWERK_PERSIST_ALL_IMPORTED_MELODIES_V1" not in s,
 "built-in catalog protected": "id=? AND source <> 'builtin:public-domain'" in s,
}
failed=[name for name,ok in checks.items() if not ok]
if failed:
    raise SystemExit("Songbook 1156 checks failed: "+", ".join(failed))
print("SONGBOOK REPAIR 1156: PASS")
