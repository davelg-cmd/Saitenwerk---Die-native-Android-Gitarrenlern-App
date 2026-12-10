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


# ---------------------------------------------------------------------------
# Songbook 1157: whole-page scrolling, import phase repair and song rhythms.
# This block is intentionally idempotent because CI runs this repair twice.
# ---------------------------------------------------------------------------
ui_path = root / "app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
main_path = root / "app/src/main/java/de/saitenwerk/app/MainActivity.kt"
importer_path = root / "app/src/main/java/de/saitenwerk/app/SongbookLayoutImporter.kt"
rhythm_path = root / "app/src/main/java/de/saitenwerk/app/SongbookRhythmAnalyzer.kt"
ui = ui_path.read_text(encoding="utf-8")
main = main_path.read_text(encoding="utf-8")
imp = importer_path.read_text(encoding="utf-8")

def rpl(text, old, new, label):
    n = text.count(old)
    if n != 1:
        raise SystemExit(label + ": expected one anchor, found " + str(n))
    return text.replace(old, new, 1)

if "SAITENWERK_SONGBOOK_WHOLE_PAGE_SCROLL_V1" not in ui:
    ui = rpl(ui,
'''            layoutParams = ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT)
            // SAITENWERK_SONGBOOK_FULL_HEIGHT_V1
        }
        buildHome()
        return root
''',
'''            layoutParams = ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT)
            // SAITENWERK_SONGBOOK_FULL_HEIGHT_V1
        }
        val wholePageScroll = ScrollView(requireContext()).apply {
            isFillViewport = true
            clipToPadding = false
            addView(root, ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT))
        }
        buildHome()
        return wholePageScroll
        // SAITENWERK_SONGBOOK_WHOLE_PAGE_SCROLL_V1
''', "whole Songbook scroll")
    ui = rpl(ui, "        root.addView(scroll, LinearLayout.LayoutParams(-1, 0, 1f))\n",
              "        root.addView(scroll, LinearLayout.LayoutParams(-1, dp(420).toInt()))\n",
              "lyrics panel height")

# PDF-linked readback must include canonical public-domain rows linked to the PDF.
if "fun songsLinkedToPdf(uri: String)" not in ui:
    marker = "    fun importedPdfs(): List<ImportedSongbookPdf> {\n"
    method = '''    fun songsLinkedToPdf(uri: String): List<SongbookSong> {
        val out = mutableListOf<SongbookSong>()
        db.rawQuery(
            "SELECT s.id,s.title,s.artist,s.lyrics,s.chords,s.source,s.youtube_id,s.youtube_confidence " +
                "FROM songs s INNER JOIN song_pdf_sources p ON p.song_id=s.id WHERE p.pdf_uri=? ORDER BY s.title COLLATE NOCASE",
            arrayOf(uri)
        ).use { c ->
            while (c.moveToNext()) {
                val chords = mutableListOf<String>()
                runCatching { val a=JSONArray(c.getString(4)); for(i in 0 until a.length()) chords += a.getString(i) }
                out += SongbookSong(c.getLong(0),c.getString(1),c.getString(2),c.getString(3),chords,c.getString(5),
                    if(c.isNull(6)) null else c.getString(6),c.getInt(7))
            }
        }
        return out
    }

'''
    ui = rpl(ui, marker, method + marker, "PDF-linked database query")
ui = ui.replace('val persisted=db.all().filter { it.source==uri.toString() }',
                'val persisted=db.songsLinkedToPdf(uri.toString())')
if 'actual.source != "builtin:public-domain"' not in ui:
    ui = rpl(ui,
'''                    actual==null ||
                    actual.lyrics.trim()!=expected.lyrics.trim() ||
                    (expected.chords.isNotEmpty() && !actual.chords.containsAll(expected.chords))
''',
'''                    actual==null || (actual.source != "builtin:public-domain" && (
                        actual.lyrics.trim()!=expected.lyrics.trim() ||
                        (expected.chords.isNotEmpty() && !actual.chords.containsAll(expected.chords))
                    ))
''', "canonical song readback validation")

if "SAITENWERK_PDF_IMPORT_POST_PARSE_PHASES_V1" not in ui:
    ui = rpl(ui,
'''                if(songs.isEmpty()) error("Es konnten keine eindeutig abgrenzbaren Liedseiten erkannt werden. Es wurde nichts gespeichert, damit keine falschen Lieder entstehen.")
''',
'''                activity.runOnUiThread { if(statusDialog.isShowing) { statusText.text="PDF-Aufteilung beendet · " + songs.size + " Songs zurückgegeben · Qualitätsprüfung startet…"; statusProgress.max=100; statusProgress.progress=0 } }
                if(songs.isEmpty()) error("Es konnten keine eindeutig abgrenzbaren Liedseiten erkannt werden. Es wurde nichts gespeichert, damit keine falschen Lieder entstehen.")
''', "post-parse import stage")
    ui = rpl(ui,
'''                val invalidSongs=songs.filter { song ->
''',
'''                activity.runOnUiThread { if(statusDialog.isShowing) statusText.text="Qualitätsprüfung: " + songs.size + " Songs werden einzeln kontrolliert…" }
                val invalidSongs=songs.filter { song ->
''', "song validation stage")
    ui = rpl(ui,
'''                val savedCount=db.replacePdfSongs(uri.toString(),songs) { message,current,total ->
''',
'''                activity.runOnUiThread { if(statusDialog.isShowing) { statusText.text="Datenbank: Importtransaktion wird vorbereitet…"; statusProgress.max=songs.size.coerceAtLeast(1); statusProgress.progress=0 } }
                val savedCount=db.replacePdfSongs(uri.toString(),songs) { message,current,total ->
''', "database transaction stage")
    ui += "\n// SAITENWERK_PDF_IMPORT_POST_PARSE_PHASES_V1\n"

# The old import parsed the complete PDF a second time even when the layout parser
# already returned readable songs. Use the text-layer fallback only when needed.
if "SAITENWERK_IMPORT_SKIP_REDUNDANT_FALLBACK_V1" not in imp:
    imp = rpl(imp,
'''            val layoutSongs=SongbookLayoutParser.parse(pages,source) { message,current,total ->
                progress(message,current,total)
            }
            progress("Liedtexte und Akkorde werden abgeglichen…",0,pages.size.coerceAtLeast(1))
            val fallbackSongs=runCatching {
                SongbookParser.parse(rawTextWithPageMarkers,source) { message,current,total ->
                    progress(message,current,total)
                }
            }.getOrDefault(emptyList())
''',
'''            val layoutSongs=SongbookLayoutParser.parse(pages,source) { message,current,total ->
                progress(message,current,total)
            }
            progress("Layoutanalyse abgeschlossen: " + layoutSongs.size + " Songs · Textqualität wird bewertet…",0,1)
            val layoutTextQuality = if(layoutSongs.isEmpty()) 0.0 else
                layoutSongs.count { it.lyrics.count { ch -> ch.isLetter() } >= 20 }.toDouble() / layoutSongs.size
            val useLayoutAsPrimary = layoutSongs.size >= 20 && layoutTextQuality >= 0.82
            progress(
                if(useLayoutAsPrimary) "Layoutanalyse ausreichend · redundanter Zweitdurchlauf entfällt…"
                else "Zusätzlicher PDF-Textabgleich wird gestartet…",
                0,1
            )
            val fallbackSongs=if(useLayoutAsPrimary) emptyList() else runCatching {
                SongbookParser.parse(rawTextWithPageMarkers,source) { message,current,total ->
                    progress(message,current,total)
                }
            }.onFailure { error ->
                lastDiagnostic += "\\nTEXTLAYER-FALLBACK-FEHLER: " + error.javaClass.simpleName + ": " + (error.message ?: "ohne Meldung")
            }.getOrDefault(emptyList())
            progress("PDF-Textabgleich abgeschlossen · Layout=" + layoutSongs.size + " · Textlayer=" + fallbackSongs.size + " · Zusammenführung startet…",0,1)
''', "skip redundant PDF parser")
    imp = rpl(imp,
'''            val rescuedSongs=layoutSongs.map { song ->
''',
'''            val rescuedSongs=layoutSongs.mapIndexed { songIndex, song ->
                if(songIndex % 10 == 0 || songIndex == layoutSongs.lastIndex) progress(
                    "Zusammenführung: Layout-Song " + (songIndex+1) + " von " + layoutSongs.size,
                    songIndex+1, layoutSongs.size.coerceAtLeast(1)
                )
''', "merge progress")
    imp = rpl(imp,
'''            val parsedSongs=if(rescuedSongs.isNotEmpty()) rescuedSongs else fallbackSongs
''',
'''            val layoutKeys = layoutSongs.map { songKey(it.title) }.toSet()
            val fallbackOnly = fallbackSongs.filterNot { songKey(it.title) in layoutKeys }
            val parsedSongs=if(useLayoutAsPrimary) layoutSongs else (rescuedSongs + fallbackOnly).distinctBy { songKey(it.title) }
            progress("Zusammenführung abgeschlossen · " + parsedSongs.size + " Songs · Einzelprüfung startet…",0,parsedSongs.size.coerceAtLeast(1))
''', "preserve fallback-only songs")
    imp = rpl(imp,
'''            lastDiagnostic=buildString {
''',
'''            progress("Einzelprüfung abgeschlossen · " + songs.size + " Songs · Diagnosebericht wird erstellt…",songs.size,songs.size.coerceAtLeast(1))
            lastDiagnostic=buildString {
''', "diagnostic progress")
    imp = rpl(imp,
'''            return songs
        } finally {
            recognizer.close()
            renderer.close()
            descriptor.close()
''',
'''            progress("PDF-Analyse vollständig abgeschlossen · " + songs.size + " geprüfte Songs",songs.size,songs.size.coerceAtLeast(1))
            return songs
        } finally {
            runCatching { recognizer.close() }
            runCatching { renderer.close() }
            runCatching { descriptor.close() }
''', "PDF importer cleanup")
    imp += "\n// SAITENWERK_IMPORT_SKIP_REDUNDANT_FALLBACK_V1\n"

# Preload the six guitar samples before the first offline playback request.
if "fun prepare(context: android.content.Context, onReady: () -> Unit = {})" not in main:
    main = rpl(main,
'''    private fun whenReady(context: android.content.Context, action: () -> Unit) {
        initialize(context)
        if (loadedIds.size == 6) action() else pendingActions.add(action)
    }
''',
'''    private fun whenReady(context: android.content.Context, action: () -> Unit) {
        initialize(context)
        if (loadedIds.size == 6) action() else pendingActions.add(action)
    }

    /** Preloads all six guitar samples without starting a note. */
    fun prepare(context: android.content.Context, onReady: () -> Unit = {}) {
        whenReady(context.applicationContext, onReady)
    }
''', "guitar sample preload")

rhythm_code = r'''package de.saitenwerk.app

data class SongbookStrumHit(val step: Int, val downstroke: Boolean, val accent: Boolean = false)
data class SongbookRhythmPlan(
    val name: String, val meterLabel: String, val bpm: Int, val stepsPerBar: Int,
    val hits: List<SongbookStrumHit>, val confidence: String
)
object SongbookRhythmAnalyzer {
    private fun h(step:Int, down:Boolean, accent:Boolean=false)=SongbookStrumHit(step,down,accent)
    fun analyze(song:SongbookSong):SongbookRhythmPlan {
        val text=(song.title+"\n"+song.artist+"\n"+song.lyrics).lowercase(java.util.Locale.ROOT)
        val meterHit=Regex("(?<!\\d)(2/4|3/4|4/4|6/8)(?!\\d)").find(text)?.groupValues?.get(1)
        val meter=meterHit ?: if(Regex("\\b(walzer|waltz|dreiviertel)\\b").containsMatchIn(text)) "3/4" else "4/4"
        val steps=when(meter){"3/4","6/8"->6;"2/4"->4;else->8}
        val style=when {
            Regex("\\b(reggae|ska)\\b").containsMatchIn(text)->"reggae"
            Regex("\\b(shuffle|shuffel|boogie)\\b").containsMatchIn(text)->"shuffle"
            Regex("\\b(rock|punk|hardrock)\\b").containsMatchIn(text)->"rock"
            Regex("\\b(ballade|ballad|ruhig|slow)\\b").containsMatchIn(text)->"ballad"
            else->"pop"
        }
        val bpmHit=Regex("(?i)(?:tempo|bpm)\\s*[:=]?\\s*(\\d{2,3})|\\b(\\d{2,3})\\s*bpm\\b").find(text)
        val bpm=(bpmHit?.groupValues?.get(1)?.toIntOrNull() ?: bpmHit?.groupValues?.get(2)?.toIntOrNull()
            ?: when(style){"rock"->112;"ballad"->76;"reggae"->82;"shuffle"->96;else->92}).coerceIn(50,180)
        val explicit=Regex("(?i)(?:schlagmuster|strumming|strum pattern|rhythmus)\\s*[:=–-]\\s*([dduxX\\- /|]{4,32})").find(text)
        if(explicit!=null) {
            val chars=explicit.groupValues[1].filter { it.uppercaseChar() in setOf('D','U','X') || it=='-' }.take(steps)
            val hits=chars.mapIndexedNotNull { i,c -> when(c.uppercaseChar()) {'D'->h(i,true,i==0);'U'->h(i,false);else->null} }
            if(hits.isNotEmpty()) return SongbookRhythmPlan("PDF-Schlagmuster",meter,bpm,steps,hits,"Hoch")
        }
        val hits=when(meter) {
            "3/4"->listOf(h(0,true,true),h(2,false),h(4,false))
            "6/8"->listOf(h(0,true,true),h(2,false),h(3,true),h(5,false))
            "2/4"->listOf(h(0,true,true),h(2,false))
            else->when(style) {
                "reggae"->listOf(h(1,false),h(3,false,true),h(5,false),h(7,false,true))
                "rock"->listOf(h(0,true,true),h(2,true),h(4,true),h(6,true))
                "ballad"->listOf(h(0,true,true),h(3,false),h(4,true),h(6,false))
                "shuffle"->listOf(h(0,true,true),h(2,false),h(4,true),h(6,false))
                else->listOf(h(0,true,true),h(2,true),h(3,false),h(5,false),h(6,true),h(7,false))
            }
        }
        val name=when {meter=="3/4"->"Walzer 3/4";meter=="6/8"->"Sechsachtel";meter=="2/4"->"Gerader 2/4";style=="reggae"->"Reggae-Offbeat";style=="rock"->"Rock-Achtel";style=="ballad"->"Balladen-Strum";style=="shuffle"->"Shuffle";else->"Pop-Achtel"}
        return SongbookRhythmPlan(name,meter,bpm,steps,hits,if(meterHit!=null || style!="pop") "Mittel" else "Geschätzt")
    }
}
'''
if not rhythm_path.exists() or "object SongbookRhythmAnalyzer" not in rhythm_path.read_text(encoding="utf-8"):
    rhythm_path.write_text(rhythm_code,encoding="utf-8")

if "SAITENWERK_SONGBOOK_RHYTHM_AWARE_PLAYER_V1" not in ui:
    ui = rpl(ui,
'''        var localBpm = 92
        var localBeat = 0
        var localPlaying = false
        val localLineStartBeats = SongbookMelodyGenerator.lineStartBeats(lines)
        val totalLocalBeats = SongbookMelodyGenerator.totalBeats(lines)
        var localStartElapsedRealtime = 0L
''',
'''        val rhythmPlan = SongbookRhythmAnalyzer.analyze(song)
        var localBpm = rhythmPlan.bpm
        var localStep = 0
        var localPlaying = false
        val localLineStartBeats = SongbookMelodyGenerator.lineStartBeats(lines)
        val totalLocalBeats = SongbookMelodyGenerator.totalBeats(lines)
        val totalLocalSteps = totalLocalBeats * 2
        var localStartElapsedRealtime = 0L
        // SAITENWERK_SONGBOOK_RHYTHM_AWARE_PLAYER_V1
''', "rhythm plan")
    ui = rpl(ui,
'''        localPlayerCard.addView(label(
            if (visibleSongChords.isEmpty()) "Melodie + Vorschlagsbegleitung C–Am–F–G · neu komponiert."
            else "Melodie + erkannte Song-Akkorde · neu komponiert.",
            10f, Color.LTGRAY
        ))
''',
'''        localPlayerCard.addView(label(
            if (visibleSongChords.isEmpty()) "Melodie + Vorschlagsbegleitung C–Am–F–G · neu komponiert."
            else "Melodie + erkannte Song-Akkorde · neu komponiert.",
            10f, Color.LTGRAY
        ))
        localPlayerCard.addView(label("Schlagmuster: " + rhythmPlan.name + " · " + rhythmPlan.meterLabel + " · " + rhythmPlan.confidence, 11f, Color.rgb(255,205,135)))
''', "rhythm label")
    ui = rpl(ui,
'''        val tempoLabel = label("92 BPM", 11f, Color.rgb(255,205,135)).apply { minWidth = dp(54) }
        val tempo = android.widget.SeekBar(requireContext()).apply {
            max = 120
            progress = 32
''',
'''        val tempoLabel = label(localBpm.toString() + " BPM", 11f, Color.rgb(255,205,135)).apply { minWidth = dp(54) }
        val tempo = android.widget.SeekBar(requireContext()).apply {
            max = 130
            progress = (localBpm - 50).coerceIn(0,130)
''', "song tempo")
    start=ui.find("        fun scheduleLocalBeat(token: Int) {")
    end=ui.find("        localPlayButton.setOnClickListener {",start)
    if start<0 or end<0: raise SystemExit("Songbook scheduler boundaries missing")
    scheduler='''        fun scheduleLocalBeat(token: Int) {
            if (!localPlaying || token != localSongPlaybackToken) return
            if (localStep >= totalLocalSteps) {
                pauseLocalPlayback(reset = true)
                status?.text = "Gitarren-Playback abgeschlossen."
                localPlayButton.text = "↻  Erneut abspielen"
                return
            }
            val beatPosition = localStep / 2.0
            val wholeBeat = beatPosition.toInt()
            val lineIndex = localLineStartBeats.indexOfLast { it <= beatPosition }.coerceIn(0, (lines.size - 1).coerceAtLeast(0))
            val beatInLine = beatPosition - localLineStartBeats[lineIndex]
            val beatsInLine = SongbookMelodyGenerator.beatsForLine(lines[lineIndex])
            val lineChords = localChordsByLine.getOrNull(lineIndex).orEmpty()
            val strum = rhythmPlan.hits.firstOrNull { it.step == localStep % rhythmPlan.stepsPerBar }
            if (strum != null && lineChords.isNotEmpty()) {
                val chordIndex = (beatInLine * lineChords.size / beatsInLine.coerceAtLeast(1)).toInt().coerceIn(0, lineChords.lastIndex)
                val shape = ChordLibrary.all.firstOrNull { it.name.equals(lineChords[chordIndex], ignoreCase = true) }
                if (shape != null) GuitarAudioEngine.playChord(requireContext(), shape, downstroke = strum.downstroke, volume = if(strum.accent) 0.48f else 0.34f)
            }
            if (localStep % 2 == 0) notesByBeat[wholeBeat]?.forEach { note ->
                GuitarAudioEngine.playString(requireContext(), note.stringIndex, note.fret, 0.42f, 130L)
            }
            applyVideoTime(beatPosition * 60.0 / localBpm.coerceIn(50,180), localSource = true)
            status?.text = "Gitarren-Playback · Zeile " + (lineIndex+1) + "/" + lines.size + " · " + localBpm + " BPM · " + rhythmPlan.name
            if (autoScroll && lineIndex in rows.indices && beatInLine == 0.0)
                scroll.post { if(localPlaying) scroll.smoothScrollTo(0,(rows[lineIndex].top-scroll.height/3).coerceAtLeast(0)) }
            localStep++
            val next=Runnable { scheduleLocalBeat(token) }
            localSongPlaybackTask=next
            val targetElapsed = localStartElapsedRealtime + (localStep * 30000.0 / localBpm.coerceIn(50,180)).toLong()
            localSongPlaybackHandler.postDelayed(next,(targetElapsed - android.os.SystemClock.elapsedRealtime()).coerceAtLeast(0L))
        }
'''
    ui=ui[:start]+scheduler+ui[end:]
    ui = rpl(ui,
'''            if (localPlaying) {
                pauseLocalPlayback(reset = false)
            } else {
                if (localBeat >= totalLocalBeats) localBeat = 0
                installLocalTimeline()
                localPlaybackActive = true
                localPlaying = true
                web?.evaluateJavascript("if(window.pauseVideo){window.pauseVideo();} else if(window.player && player.pauseVideo){player.pauseVideo();}", null)
                localStartElapsedRealtime = android.os.SystemClock.elapsedRealtime() -
                    (localBeat * 60000.0 / localBpm.coerceIn(60, 180)).toLong()
                localSongPlaybackToken++
                val token = localSongPlaybackToken
                localPlayButton.text = "Ⅱ  Pause"
                scheduleLocalBeat(token)
            }
''',
'''            if (localPlaying) {
                pauseLocalPlayback(reset = false)
            } else {
                if (localStep >= totalLocalSteps) localStep = 0
                installLocalTimeline()
                localPlaybackActive = true
                localPlaying = true
                localPlayButton.isEnabled = false
                status?.text = "Gitarrensamples werden vorbereitet…"
                web?.evaluateJavascript("if(window.pauseVideo){window.pauseVideo();} else if(window.player && player.pauseVideo){player.pauseVideo();}", null)
                localStartElapsedRealtime = android.os.SystemClock.elapsedRealtime() - (localStep * 30000.0 / localBpm.coerceIn(50,180)).toLong()
                localSongPlaybackToken++
                val token = localSongPlaybackToken
                localPlayButton.text = "…  Bereite vor"
                GuitarAudioEngine.prepare(requireContext()) {
                    if(isAdded && localPlaying && token==localSongPlaybackToken) {
                        localStartElapsedRealtime = android.os.SystemClock.elapsedRealtime() - (localStep * 30000.0 / localBpm.coerceIn(50,180)).toLong()
                        localPlayButton.isEnabled = true
                        localPlayButton.text = "Ⅱ  Pause"
                        status?.text = "Gitarren-Playback · " + rhythmPlan.name + " · " + localBpm + " BPM"
                        scheduleLocalBeat(token)
                    }
                }
            }
''', "preloaded rhythm playback")
    ui = rpl(ui, "            if (reset) localBeat = 0\n", "            if (reset) localStep = 0\n", "reset rhythm step")
    ui = ui.replace('localPlayButton.text = if (reset) "▶  Start" else "▶  Fortsetzen"',
                    'localPlayButton.isEnabled = true\n            localPlayButton.text = if (reset) "▶  Start" else "▶  Fortsetzen"')
    ui = rpl(ui,
'''                localBpm = (progress + 60).coerceIn(60, 180)
                tempoLabel.text = "$localBpm BPM"
                if (localPlaying) localStartElapsedRealtime = android.os.SystemClock.elapsedRealtime() -
                    (localBeat * 60000.0 / localBpm).toLong()
''',
'''                localBpm = (progress + 50).coerceIn(50, 180)
                tempoLabel.text = "$localBpm BPM"
                if (localPlaying) localStartElapsedRealtime = android.os.SystemClock.elapsedRealtime() -
                    (localStep * 30000.0 / localBpm).toLong()
''', "rhythm tempo resync")
    ui = ui.replace("localBpm.coerceIn(60, 180)", "localBpm.coerceIn(50, 180)")
    ui = ui.replace("        // SAITENWERK_SONGBOOK_OFFLINE_PLAYER_V1\n",
                    "        // SAITENWERK_SONGBOOK_OFFLINE_PLAYER_V1\n        GuitarAudioEngine.prepare(requireContext()) { }\n",1)
    ui += "\n// SAITENWERK_SONGBOOK_RHYTHM_AWARE_PLAYER_V1\n"


# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------
# Songbook 1159: preserve valid songs when individual lyric extraction fails.
# ---------------------------------------------------------------------------
if "SAITENWERK_PDF_PARTIAL_IMPORT_VALIDATION_V1" not in ui:
    ui = ui.replace(
        "(song.lyrics.count { it.isLetter() } < 20 && song.chords.isEmpty())",
        "false",
        1
    )
    if "(song.lyrics.count { it.isLetter() } < 20 && song.chords.isEmpty())" in ui:
        raise SystemExit("partial import: old all-or-nothing lyric validation still present")
    ui = rpl(ui,
'''                val songsWithText=songs.count(::hasReadableSongLyrics)
''',
'''                val songsWithText=songs.count(::hasReadableSongLyrics)
                val songsToSave=songs.map { song ->
                    // Keep the title and chords, but never save unreadable lyric fragments.
                    if(hasReadableSongLyrics(song)) song else song.copy(lyrics="")
                }
''', "prepare partial PDF import without unreadable lyric fragments")
    ui = rpl(ui,
'''                val savedCount=db.replacePdfSongs(uri.toString(),songs) { message,current,total ->
''',
'''                val savedCount=db.replacePdfSongs(uri.toString(),songsToSave) { message,current,total ->
''', "save all title-valid songs with cleaned lyrics")
    ui = rpl(ui,
'''                val missingAfterSave=songs.filter { expected ->
''',
'''                val missingAfterSave=songsToSave.filter { expected ->
''', "validate exact saved song set")
    ui += "\n// SAITENWERK_PDF_PARTIAL_IMPORT_VALIDATION_V1\n"


# Songbook 1161: one page scroll for the complete song detail and tolerant chord-row matching.
if "SAITENWERK_SONG_DETAIL_SINGLE_SCROLL_V1" not in ui:
    ui = rpl(ui,
'''    private lateinit var root: LinearLayout
''',
'''    private lateinit var root: LinearLayout
    private var songbookPageScroll: ScrollView? = null
''', "song detail page scroll field")
    ui = rpl(ui,
'''        val wholePageScroll = ScrollView(requireContext()).apply {
            isFillViewport = true
            clipToPadding = false
            addView(root, ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT))
        }
        buildHome()
''',
'''        val wholePageScroll = ScrollView(requireContext()).apply {
            isFillViewport = true
            clipToPadding = false
            isVerticalScrollBarEnabled = true
            overScrollMode = View.OVER_SCROLL_ALWAYS
            addView(root, ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT))
        }
        songbookPageScroll = wholePageScroll
        buildHome()
''', "retain whole-page scroll")
    ui = rpl(ui,
'''        val rows = mutableListOf<View>()

        fun refreshRows() {
''',
'''        val rows = mutableListOf<View>()
        val scroll = songbookPageScroll ?: return
        var lyricsContainer: LinearLayout? = null
        fun scrollToSongLine(index: Int) {
            if (index !in rows.indices) return
            scroll.post {
                val contentTop = (lyricsContainer?.top ?: 0) + rows[index].top
                scroll.smoothScrollTo(0, (contentTop - scroll.height / 3).coerceAtLeast(0))
            }
        }

        fun refreshRows() {
''', "use single outer song scroll")
    oldScroll='''        val scroll = object : ScrollView(requireContext()) {
            private var downY = 0f
            override fun onTouchEvent(event: android.view.MotionEvent): Boolean {
                when (event.actionMasked) {
                    android.view.MotionEvent.ACTION_DOWN -> {
                        downY = event.y
                        parent?.requestDisallowInterceptTouchEvent(true)
                    }
                    android.view.MotionEvent.ACTION_MOVE -> {
                        if (kotlin.math.abs(event.y - downY) > dp(4)) parent?.requestDisallowInterceptTouchEvent(true)
                    }
                    android.view.MotionEvent.ACTION_UP, android.view.MotionEvent.ACTION_CANCEL ->
                        parent?.requestDisallowInterceptTouchEvent(false)
                }
                return super.onTouchEvent(event)
            }
            override fun onInterceptTouchEvent(event: android.view.MotionEvent): Boolean {
                if (event.actionMasked == android.view.MotionEvent.ACTION_DOWN || event.actionMasked == android.view.MotionEvent.ACTION_MOVE) {
                    parent?.requestDisallowInterceptTouchEvent(true)
                }
                return super.onInterceptTouchEvent(event)
            }
        }.apply {
            isFillViewport = true
            isNestedScrollingEnabled = false
            isVerticalScrollBarEnabled = true
            overScrollMode = View.OVER_SCROLL_ALWAYS
            descendantFocusability = ViewGroup.FOCUS_AFTER_DESCENDANTS
            isFocusable = true
            isFocusableInTouchMode = true
            clipToPadding = false
        }
        // SAITENWERK_SONGBOOK_SCROLL_GESTURE_V2
'''
    if ui.count(oldScroll)!=1:
        raise SystemExit("nested lyrics ScrollView anchor mismatch: "+str(ui.count(oldScroll)))
    ui=ui.replace(oldScroll,"        // SAITENWERK_SONGBOOK_SCROLL_GESTURE_V2 removed: the page owns the only scrollbar.\n",1)
    ui = rpl(ui,
'''        scroll.addView(lyrics)
        root.addView(scroll, LinearLayout.LayoutParams(-1, dp(420).toInt()))
''',
'''        lyricsContainer = lyrics
        root.addView(lyrics, LinearLayout.LayoutParams(-1, ViewGroup.LayoutParams.WRAP_CONTENT))
''', "lyrics expand inside whole-page scroll")
    ui = rpl(ui,
'''        renderSongbookLines(lines, chordMap, rows, scroll) { index ->
''',
'''        renderSongbookLines(lines, chordMap, rows, lyrics) { index ->
''', "render rows in lyric container")
    ui = rpl(ui,
'''    private fun renderSongbookLines(lines:List<String>,chords:org.json.JSONObject,views:MutableList<View>,scroll:ScrollView,select:(Int)->Unit){
        val box=scroll.getChildAt(0) as? LinearLayout ?: return
''',
'''    private fun renderSongbookLines(lines:List<String>,chords:org.json.JSONObject,views:MutableList<View>,box:LinearLayout,select:(Int)->Unit){
''', "render directly into lyrics container")
    ui = ui.replace('''                    val target=(rows[targetLine].top-scroll.height/3).coerceAtLeast(0)
                        scroll.smoothScrollTo(0,target)''','''                    scrollToSongLine(targetLine)''')
    ui = ui.replace('''if (autoScroll) scroll.post { scroll.smoothScrollTo(0, 0) }''','''if (autoScroll) scroll.smoothScrollTo(0, 0)''')
    ui = ui.replace('''                    val target = if (activeLine in rows.indices)
                        (rows[activeLine].top - scroll.height / 3).coerceAtLeast(0)
                    else 0
                    scroll.smoothScrollTo(0, target)''','''                    if (activeLine in rows.indices) scrollToSongLine(activeLine) else scroll.smoothScrollTo(0, 0)''')
    ui = ui.replace('''                val target = (rows[activeLine].top - scroll.height / 3).coerceAtLeast(0)
                scroll.smoothScrollTo(0, target)''','''                scrollToSongLine(activeLine)''')
    ui = ui.replace('''                scroll.post { if(localPlaying) scroll.smoothScrollTo(0,(rows[lineIndex].top-scroll.height/3).coerceAtLeast(0)) }''','''                if (localPlaying) scrollToSongLine(lineIndex)''')
    ui = ui.replace('''            if (index in rows.indices) scroll.smoothScrollTo(0, (rows[index].top - scroll.height / 3).coerceAtLeast(0))''','''            if (index in rows.indices) scrollToSongLine(index)''')
    ui += "\n// SAITENWERK_SONG_DETAIL_SINGLE_SCROLL_V1\n"

if "SAITENWERK_CHORD_ROW_TOLERANCE_V1" not in imp:
    imp = rpl(imp,
'''    private fun chordValue(raw:String)=raw.trim().trim('(',')','[',']','{','}',',',':',';','|')
''',
'''    private fun chordValue(raw:String)=raw.trim().trim('(',')','[',']','{','}',',',':',';','|','.')
''', "trim chord punctuation")
    imp = rpl(imp,
'''    private fun isChordLine(line:LayoutLine)=line.tokens.isNotEmpty() &&
        line.tokens.all { isChordToken(it.text) } && line.tokens.size<=24
''',
'''    private fun isChordLine(line:LayoutLine)=line.tokens.isNotEmpty() && line.tokens.size<=24 &&
        line.tokens.count { isChordToken(it.text) } >= maxOf(1,(line.tokens.size*7+9)/10)
''', "tolerant chord row recognition")
    imp = rpl(imp,
'''            val maxDistance=max(34f,chordLine.height*3.8f)
''',
'''            val maxDistance=max(48f,chordLine.height*5.5f)
''', "wider chord-to-lyric matching distance")
    imp = rpl(imp,
'''                if(overlap<=0f && gap>max(16f,chordLine.height*2.2f)) return@mapNotNull null
''',
'''                if(overlap<=0f && gap>max(26f,chordLine.height*3.0f)) return@mapNotNull null
''', "allow wider chord alignment")
    imp += "\n// SAITENWERK_CHORD_ROW_TOLERANCE_V1\n"

ui_path.write_text(ui,encoding="utf-8")
importer_path.write_text(imp,encoding="utf-8")


# Songbook 1162: keep generated guitar tab and its notice out of the lyrics pane.
if "SAITENWERK_HIDE_GENERATED_MELODY_FROM_LYRICS_V1" not in ui:
    ui = rpl(ui,
'''        showGeneratedMelody(song, lyrics, visibleSongChords)
''',
'''        // Generated guitar melody is intentionally kept out of the lyrics and chord view.
''', "remove generated melody panel from lyrics window")
    ui += "\n// SAITENWERK_HIDE_GENERATED_MELODY_FROM_LYRICS_V1\n"

ui_path.write_text(ui,encoding="utf-8")
main_path.write_text(main,encoding="utf-8")
importer_path.write_text(imp,encoding="utf-8")
print("SONGBOOK 1157: whole-page scroll, staged PDF import, SoundPool preload and per-song strumming pattern integrated.")


# ---------------------------------------------------------------------------
# Songbook 1163: prevent clipped controls and stabilize offline guitar playback.
# ---------------------------------------------------------------------------
ui_path = root / "app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
main_path = root / "app/src/main/java/de/saitenwerk/app/MainActivity.kt"
melody_path = root / "app/src/main/java/de/saitenwerk/app/SongbookMelodyGenerator.kt"
ui = ui_path.read_text(encoding="utf-8")
main = main_path.read_text(encoding="utf-8")
melody = melody_path.read_text(encoding="utf-8")

def rpl1163(source, old, new, label):
    n = source.count(old)
    if n != 1:
        raise SystemExit(label + ": expected one anchor, found " + str(n))
    return source.replace(old, new, 1)

if "SAITENWERK_SONGBOOK_LAYOUT_CONTROLS_1163" not in ui:
    ui = rpl1163(ui,
'''            youtubeActions.addView(searchVideo, LinearLayout.LayoutParams(0, dp(44), 1f).apply { rightMargin = dp(5) })
            youtubeActions.addView(editVideoLink, LinearLayout.LayoutParams(0, dp(44), 1f))
            playerCard.addView(youtubeActions, LinearLayout.LayoutParams(-1, dp(36)))
''',
'''            youtubeActions.addView(searchVideo, LinearLayout.LayoutParams(0, dp(48), 1f).apply { rightMargin = dp(5) })
            youtubeActions.addView(editVideoLink, LinearLayout.LayoutParams(0, dp(48), 1f))
            playerCard.addView(youtubeActions, LinearLayout.LayoutParams(-1, dp(52)))
''', "YouTube action row height")
    ui = rpl1163(ui,
'''            actions.addView(searchVideo, LinearLayout.LayoutParams(0, dp(44), 1f).apply { rightMargin = dp(5) })
            actions.addView(addLink, LinearLayout.LayoutParams(0, dp(44), 1f))
''',
'''            actions.addView(searchVideo, LinearLayout.LayoutParams(0, dp(48), 1f).apply { rightMargin = dp(5) })
            actions.addView(addLink, LinearLayout.LayoutParams(0, dp(48), 1f))
''', "unlinked YouTube action heights")
    ui = rpl1163(ui,
'''        footer.addView(currentChord, LinearLayout.LayoutParams(-1, dp(30).toInt()).apply { topMargin = dp(2); bottomMargin = dp(2) })
''',
'''        footer.addView(currentChord, LinearLayout.LayoutParams(-1, dp(48).toInt()).apply { topMargin = dp(3); bottomMargin = dp(3) })
''', "current chord height")
    ui = rpl1163(ui,
'''        controls.addView(playPauseButton, LinearLayout.LayoutParams(0, dp(36).toInt(), 1f))
        controls.addView(scrollToggle, LinearLayout.LayoutParams(0, dp(36).toInt(), 1f))
''',
'''        controls.addView(playPauseButton, LinearLayout.LayoutParams(0, dp(48).toInt(), 1f))
        controls.addView(scrollToggle, LinearLayout.LayoutParams(0, dp(48).toInt(), 1f))
''', "YouTube control heights")
    ui = rpl1163(ui,
'''        localControls.addView(localPlayButton, LinearLayout.LayoutParams(0, dp(36), 1f).apply { rightMargin = dp(5) })
        localControls.addView(localStopButton, LinearLayout.LayoutParams(0, dp(36), 1f))
''',
'''        localControls.addView(localPlayButton, LinearLayout.LayoutParams(0, dp(48), 1f).apply { rightMargin = dp(5) })
        localControls.addView(localStopButton, LinearLayout.LayoutParams(0, dp(48), 1f))
''', "offline player button heights")
    ui = rpl1163(ui,
'''        tempoRow.addView(tempo, LinearLayout.LayoutParams(0, dp(28), 1f))
''',
'''        tempoRow.addView(tempo, LinearLayout.LayoutParams(0, dp(48), 1f))
''', "tempo slider touch height")
    ui += "\n// SAITENWERK_SONGBOOK_LAYOUT_CONTROLS_1163\n"

# Use the chord assigned to each lyric line, rather than rotating through a global chord list.
if "SAITENWERK_MELODY_LINE_CHORDS_1163" not in melody:
    melody = rpl1163(melody,
'''            val chord=progression[lineIndex%progression.size]
''',
'''            val chord = chords.getOrNull(lineIndex)?.let { name ->
                root(name)?.let { Triple(name, it, tones(name)) }
            } ?: progression[lineIndex % progression.size]
''', "line-specific melody harmony")
    melody = rpl1163(melody,
'''            if(fret in 0..15) {
''',
'''            if(fret in 0..12) {
''', "guitar sample pitch range")
    melody = rpl1163(melody,
'''                val midi=(60+chord.second+interval+(if(beat==lineBeats-1 && lineIndex%2==1) 12 else 0)).coerceIn(55,79)
''',
'''                // SoundPool sample playback is reliable up to one octave above the open string.
                val midi=(60+chord.second+interval+(if(beat==lineBeats-1 && lineIndex%2==1) 12 else 0)).coerceIn(55,76)
''', "avoid out-of-range melody pitches")
    melody += "\n// SAITENWERK_MELODY_LINE_CHORDS_1163\n"

# Fade songbook notes and strummed chord samples naturally instead of abruptly cutting long samples.
if "SAITENWERK_AUDIO_SONGBOOK_FADE_1163" not in main:
    main = rpl1163(main,
'''        volume: Float = 0.72f,
        replace: Boolean = false
    ) {
''',
'''        volume: Float = 0.72f,
        replace: Boolean = false,
        fadeMs: Long = 0L
    ) {
''', "chord fade parameter")
    main = rpl1163(main,
'''                        playStringNow(stringIndex, fret, volume * if (stringIndex == 0 || stringIndex == 5) 0.88f else 1f)
''',
'''                        playStringNow(stringIndex, fret, volume * if (stringIndex == 0 || stringIndex == 5) 0.88f else 1f, fadeMs)
''', "apply chord fade")
    main += "\n// SAITENWERK_AUDIO_SONGBOOK_FADE_1163\n"

# Build a per-line timeline from saved YouTube/manual marks when available.
# Without marks, use a clearly estimated beat timeline from the song tempo.
if "SAITENWERK_SONGBOOK_AUDIO_SYNC_1163" not in ui:
    old_block = r'''        val rhythmPlan = SongbookRhythmAnalyzer.analyze(song)
        var localBpm = rhythmPlan.bpm
        var localStep = 0
        var localPlaying = false
        val localLineStartBeats = SongbookMelodyGenerator.lineStartBeats(lines)
        val totalLocalBeats = SongbookMelodyGenerator.totalBeats(lines)
        val totalLocalSteps = totalLocalBeats * 2
        var localStartElapsedRealtime = 0L
        // SAITENWERK_SONGBOOK_RHYTHM_AWARE_PLAYER_V1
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
'''
    new_block = '''        val rhythmPlan = SongbookRhythmAnalyzer.analyze(song)
        var localStep = 0
        var localPlaying = false
        val localLineStartBeats = SongbookMelodyGenerator.lineStartBeats(lines)
        val totalLocalBeats = SongbookMelodyGenerator.totalBeats(lines)
        val totalLocalSteps = totalLocalBeats * 2
        val savedLineTimes = lines.indices.map { index ->
            times.optDouble(index.toString(), Double.NaN).takeIf { it.isFinite() && it >= 0.0 }
        }
        val knownTimeIndices = savedLineTimes.indices.filter { savedLineTimes[it] != null }
            .filter { index -> index == 0 || savedLineTimes[index]!! > (savedLineTimes.take(index).filterNotNull().lastOrNull() ?: -1.0) }
        val fallbackLineSeconds = localLineStartBeats.map { it * 60.0 / rhythmPlan.bpm }
        val localLineStartSeconds = fallbackLineSeconds.toMutableList()
        if (knownTimeIndices.isNotEmpty()) {
            knownTimeIndices.forEach { localLineStartSeconds[it] = savedLineTimes[it]!! }
            val firstKnown = knownTimeIndices.first()
            for (i in firstKnown - 1 downTo 0) {
                val beats = localLineStartBeats[i + 1] - localLineStartBeats[i]
                localLineStartSeconds[i] = localLineStartSeconds[i + 1] - beats * 60.0 / rhythmPlan.bpm
            }
            knownTimeIndices.zipWithNext().forEach { (left, right) ->
                val beatSpan = (localLineStartBeats[right] - localLineStartBeats[left]).coerceAtLeast(1)
                for (i in left + 1 until right) {
                    val fraction = (localLineStartBeats[i] - localLineStartBeats[left]).toDouble() / beatSpan
                    localLineStartSeconds[i] = localLineStartSeconds[left] +
                        (localLineStartSeconds[right] - localLineStartSeconds[left]) * fraction
                }
            }
            val lastKnown = knownTimeIndices.last()
            for (i in lastKnown + 1 until lines.size) {
                val beats = localLineStartBeats[i] - localLineStartBeats[i - 1]
                localLineStartSeconds[i] = localLineStartSeconds[i - 1] + beats * 60.0 / rhythmPlan.bpm
            }
            val zero = localLineStartSeconds.firstOrNull() ?: 0.0
            for (i in localLineStartSeconds.indices) localLineStartSeconds[i] -= zero
        }
        val measuredBpm = if (knownTimeIndices.size >= 2) {
            val first = knownTimeIndices.first()
            val last = knownTimeIndices.last()
            val seconds = localLineStartSeconds[last] - localLineStartSeconds[first]
            val beats = localLineStartBeats[last] - localLineStartBeats[first]
            if (seconds > 0.5 && beats > 0) (beats * 60.0 / seconds).toInt().coerceIn(50, 180) else null
        } else null
        val referenceBpm = measuredBpm ?: rhythmPlan.bpm
        var localBpm = referenceBpm
        var localStartElapsedRealtime = 0L
        // SAITENWERK_SONGBOOK_RHYTHM_AWARE_PLAYER_V1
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
        val generatedNotes = SongbookMelodyGenerator.generate(
            localChordsByLine.map { it.firstOrNull().orEmpty() }, lines.joinToString("\\n"), song.id
        )
        val notesByBeat = generatedNotes.groupBy { it.startBeat.toInt() }
        fun localSongSecondsAtBeat(beatPosition: Double): Double {
            val lineIndex = localLineStartBeats.indexOfLast { it <= beatPosition }
                .coerceIn(0, (lines.size - 1).coerceAtLeast(0))
            val beatInLine = (beatPosition - localLineStartBeats[lineIndex]).coerceAtLeast(0.0)
            val beatsInLine = SongbookMelodyGenerator.beatsForLine(lines[lineIndex]).coerceAtLeast(1)
            val lineStart = localLineStartSeconds[lineIndex]
            val lineEnd = if (lineIndex + 1 < lines.size) localLineStartSeconds[lineIndex + 1]
                else lineStart + beatsInLine * 60.0 / referenceBpm
            val fraction = (beatInLine / beatsInLine).coerceIn(0.0, 1.0)
            return (lineStart + (lineEnd - lineStart) * fraction) * referenceBpm / localBpm.coerceIn(50, 180)
        }
        fun localSongSecondsAtStep(step: Int): Double =
            localSongSecondsAtBeat((step / 2.0).coerceAtMost(totalLocalBeats.toDouble()))
'''
    block_start = ui.find("        val rhythmPlan = SongbookRhythmAnalyzer.analyze(song)")
    block_end = ui.find("        val localPlayerCard = card()", block_start)
    if block_start < 0 or block_end < 0:
        raise SystemExit("Songbook 1163 player block boundaries missing")
    ui = ui[:block_start] + new_block + ui[block_end:]
    ui = rpl1163(ui,
'''            localLineStartBeats.forEachIndexed { index, beat -> playbackTimes.put(index.toString(), beat * secondsPerBeat) }
            playbackTimes.put(lines.size.toString(), totalLocalBeats * secondsPerBeat)
''',
'''            localLineStartBeats.forEachIndexed { index, beat ->
                playbackTimes.put(index.toString(), localSongSecondsAtBeat(beat.toDouble()))
            }
            playbackTimes.put(lines.size.toString(), localSongSecondsAtBeat(totalLocalBeats.toDouble()))
''', "install timestamp-aware line timeline")
    ui = rpl1163(ui,
'''            val beatPosition = localStep / 2.0
            val wholeBeat = beatPosition.toInt()
''',
'''            val beatPosition = localStep / 2.0
            val wholeBeat = beatPosition.toInt()
            val songPositionSeconds = localSongSecondsAtBeat(beatPosition)
''', "timestamp-aware beat position")
    ui = rpl1163(ui,
'''                if (shape != null) GuitarAudioEngine.playChord(requireContext(), shape, downstroke = strum.downstroke, volume = if(strum.accent) 0.48f else 0.34f)
''',
'''                if (shape != null) GuitarAudioEngine.playChord(
                    requireContext(), shape, downstroke = strum.downstroke,
                    volume = if (strum.accent) 0.42f else 0.30f, fadeMs = 650L
                )
''', "fade strummed guitar chord samples")
    ui = rpl1163(ui,
'''                GuitarAudioEngine.playString(requireContext(), note.stringIndex, note.fret, 0.42f, 130L)
''',
'''                GuitarAudioEngine.playString(requireContext(), note.stringIndex, note.fret, 0.32f, 650L)
''', "remove abrupt melody note cutoff")
    ui = rpl1163(ui,
'''            applyVideoTime(beatPosition * 60.0 / localBpm.coerceIn(50,180), localSource = true)
''',
'''            applyVideoTime(songPositionSeconds, localSource = true)
''', "sync lyric scroll to saved line timing")
    ui = rpl1163(ui,
'''            val targetElapsed = localStartElapsedRealtime + (localStep * 30000.0 / localBpm.coerceIn(50,180)).toLong()
            localSongPlaybackHandler.postDelayed(next,(targetElapsed - android.os.SystemClock.elapsedRealtime()).coerceAtLeast(0L))
''',
'''            val targetElapsed = localStartElapsedRealtime + (localSongSecondsAtStep(localStep) * 1000.0).toLong()
            localSongPlaybackHandler.postDelayed(next, (targetElapsed - android.os.SystemClock.elapsedRealtime()).coerceAtLeast(0L))
''', "schedule using line timestamp clock")
    ui = rpl1163(ui,
'''                localStartElapsedRealtime = android.os.SystemClock.elapsedRealtime() - (localStep * 30000.0 / localBpm.coerceIn(50,180)).toLong()
''',
'''                localStartElapsedRealtime = android.os.SystemClock.elapsedRealtime() -
                    (localSongSecondsAtStep(localStep) * 1000.0).toLong()
''', "start playback at saved timeline position")
    ui = rpl1163(ui,
'''                        localStartElapsedRealtime = android.os.SystemClock.elapsedRealtime() - (localStep * 30000.0 / localBpm.coerceIn(50,180)).toLong()
''',
'''                        localStartElapsedRealtime = android.os.SystemClock.elapsedRealtime() -
                            (localSongSecondsAtStep(localStep) * 1000.0).toLong()
''', "resume playback at saved timeline position")
    ui = rpl1163(ui,
'''                if (localPlaying) localStartElapsedRealtime = android.os.SystemClock.elapsedRealtime() -
                    (localStep * 30000.0 / localBpm).toLong()
''',
'''                if (localPlaying) localStartElapsedRealtime = android.os.SystemClock.elapsedRealtime() -
                    (localSongSecondsAtStep(localStep) * 1000.0).toLong()
''', "tempo change keeps timeline aligned")
    ui = rpl1163(ui,
'''            status?.text = "Gitarren-Playback · Zeile " + (lineIndex+1) + "/" + lines.size + " · " + localBpm + " BPM · " + rhythmPlan.name
''',
'''            status?.text = "Gitarren-Playback · Zeile " + (lineIndex+1) + "/" + lines.size + " · " +
                localBpm + " BPM · " + rhythmPlan.name +
                if (knownTimeIndices.size >= 2) " · PDF/YouTube-Zeitmarken" else " · geschätzter Zeilenlauf"
''', "show actual or estimated sync status")
    ui += "\n// SAITENWERK_SONGBOOK_AUDIO_SYNC_1163\n"

ui_path.write_text(ui, encoding="utf-8")
main_path.write_text(main, encoding="utf-8")
melody_path.write_text(melody, encoding="utf-8")
print("SONGBOOK 1163: unclipped controls, line-specific harmony, gentle guitar envelopes and timestamp-aware playback applied.")
