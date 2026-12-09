from pathlib import Path
import os
root=Path(os.environ["PROJECT_DIR"])
imp=root/"app/src/main/java/de/saitenwerk/app/SongbookLayoutImporter.kt"
ui=root/"app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
main=root/"app/src/main/java/de/saitenwerk/app/MainActivity.kt"
s=imp.read_text(encoding="utf-8")
if "SAITENWERK_LYRICS_TAB_FILTER_V1" not in s:
    s=s.replace("                val normalizedLyrics=song.lyrics","                val normalizedBeforeTabFilter=song.lyrics",1)
    anchor='''                    .trim()
                val meaningfulLines=normalizedLyrics.lines().count { line -> line.count { it.isLetterOrDigit() } >= 2 }
'''
    insert='''                    .trim()
                fun isGeneratedOrPdfTabLine(line:String):Boolean {
                    val value=line.trim()
                    return Regex("(?i)^[eEBGDA]\\\\s*\\\\|.*$").matches(value) ||
                        (value.count { it=='|' } >= 2 && value.count { it.isDigit() } >= 1)
                }
                val tabLinesRemoved=normalizedBeforeTabFilter.lines().count(::isGeneratedOrPdfTabLine)
                // SAITENWERK_LYRICS_TAB_FILTER_V1
                val normalizedLyrics=normalizedBeforeTabFilter.lines().filterNot(::isGeneratedOrPdfTabLine).joinToString("\\n").trim()
                val lyricBody=normalizedLyrics.lines().filterNot { it.trim().equals(song.title.trim(),true) }.joinToString(" ")
                val lyricLetterCount=lyricBody.count { it.isLetter() }
                val meaningfulLines=normalizedLyrics.lines().count { line -> line.count { it.isLetterOrDigit() } >= 2 }
'''
    if anchor not in s: raise SystemExit("Importer lyrics normalization anchor missing")
    s=s.replace(anchor,insert,1)
    old='''                songCheckDiagnostics += "SONG-CHECK ${songIndex+1}/${parsedSongs.size}: ${song.title} | Zeilen=$meaningfulLines | Wörter=$wordCount | Akkordanker=$chordAnchors | Layout=individuell"
'''
    new='''                val textStatus=if(lyricLetterCount>=20) "TEXT=OK" else "TEXT=FEHLT/PRÜFEN"
                val chordStatus=if(song.chords.isNotEmpty()) "AKKORDE=OK(" + song.chords.size + ")" else "AKKORDE=FEHLEN"
                songCheckDiagnostics += "SONG-CHECK " + (songIndex+1) + "/" + parsedSongs.size + ": " + song.title + " | " + textStatus + " | " + chordStatus + " | Zeilen=" + meaningfulLines + " | Wörter=" + wordCount + " | Akkordanker=" + chordAnchors + " | Tab-Zeilen-entfernt=" + tabLinesRemoved + " | Layout=individuell"
'''
    if old not in s: raise SystemExit("Importer song-check anchor missing")
    s=s.replace(old,new,1)
    old='''                appendLine("Erkannte Songs: " + songs.size)
                appendLine("Text-Fallback aus PDF-Textschicht: " + rescuedTextCount + " Songs gerettet")
'''
    new='''                appendLine("Erkannte Songs: " + songs.size)
                appendLine("Songs mit lesbarem Liedtext: " + songs.count { song -> song.lyrics.lines().filterNot { it.trim().equals(song.title.trim(),true) }.joinToString(" ").count { it.isLetter() } >= 20 })
                appendLine("Songs ohne/mit zu wenig Liedtext: " + songs.count { song -> song.lyrics.lines().filterNot { it.trim().equals(song.title.trim(),true) }.joinToString(" ").count { it.isLetter() } < 20 })
                appendLine("Songs mit erkannten Akkorden: " + songs.count { it.chords.isNotEmpty() })
                appendLine("Songs ohne erkannte Akkorde: " + songs.count { it.chords.isEmpty() })
                appendLine("Text-Fallback aus PDF-Textschicht: " + rescuedTextCount + " Songs gerettet")
'''
    if old not in s: raise SystemExit("Importer diagnostic anchor missing")
    s=s.replace(old,new,1)
    imp.write_text(s,encoding="utf-8")
s=ui.read_text(encoding="utf-8")
if "SAITENWERK_MELODY_AFTER_LYRICS_V1" not in s:
    old='''        addText(song.artist, 14f, Color.LTGRAY, 8)
        showGeneratedMelody(song)

        if (!song.youtubeId.isNullOrBlank()) {
'''
    new='''        addText(song.artist, 14f, Color.LTGRAY, 8)

        if (!song.youtubeId.isNullOrBlank()) {
'''
    if old not in s: raise SystemExit("Song detail melody position anchor missing")
    s=s.replace(old,new,1)
    anchor='''        val hasPositionedChords = lines.any { it.startsWith("[[CHORDS:") }
'''
    s=s.replace(anchor,'''        // SAITENWERK_MELODY_AFTER_LYRICS_V1
        showGeneratedMelody(song)
        val hasPositionedChords = lines.any { it.startsWith("[[CHORDS:") }
''',1)
if "SAITENWERK_IMPORT_TEXT_CHORD_COUNTS_V1" not in s:
    old='''                val songsNeedingTextReview=songs.count { song ->
                    song.lyrics.count { it.isLetter() } < 20 ||
                    song.lyrics.lines().none { line -> line.count { it.isLetterOrDigit() } >= 2 }
                }
'''
    new='''                fun hasReadableSongLyrics(song:SongbookSong):Boolean = song.lyrics.lines()
                    .filterNot { it.trim().equals(song.title.trim(),true) }
                    .joinToString(" ").count { it.isLetter() } >= 20
                val songsNeedingTextReview=songs.count { !hasReadableSongLyrics(it) }
                // SAITENWERK_IMPORT_TEXT_CHORD_COUNTS_V1
                val songsMissingChords=songs.count { it.chords.isEmpty() }
                val songsWithText=songs.count(::hasReadableSongLyrics)
'''
    if old not in s: raise SystemExit("Import text review count anchor missing")
    s=s.replace(old,new,1)
    old='''.setMessage("$savedCount Songs erkannt und gespeichert. $generatedMelodyCount Gitarrenmelodien wurden offline neu komponiert und gespeichert. $songsNeedingTextReview Songs benötigen noch eine Textprüfung. Für Details kannst du den Diagnosebericht kopieren.")'''
    new='''.setMessage("$savedCount Songs erkannt und gespeichert.\\n\\nLiedtext lesbar: " + songsWithText + "\\nLiedtext fehlt/prüfen: " + songsNeedingTextReview + "\\nAkkorde erkannt: " + (songs.size-songsMissingChords) + "\\nAkkorde fehlen: " + songsMissingChords + "\\n\\n" + generatedMelodyCount + " Gitarrenmelodien wurden offline neu komponiert und gespeichert. Fehlende Texte oder Akkorde sind im Diagnosebericht einzeln aufgeführt.")'''
    if old not in s: raise SystemExit("Import summary dialog anchor missing")
    s=s.replace(old,new,1)
    ui.write_text(s,encoding="utf-8")
else:
    ui.write_text(s,encoding="utf-8")
s=main.read_text(encoding="utf-8")
if "SAITENWERK_AUDIO_STOP_ALL_STREAMS_V1" not in s:
    engine=s.index("object GuitarAudioEngine")
    method=s.index("fun stopAll()",engine)
    opening=s.index("{",method)
    depth=0
    closing=-1
    for i in range(opening,len(s)):
        if s[i]=="{": depth+=1
        elif s[i]=="}":
            depth-=1
            if depth==0:
                closing=i
                break
    if closing<0: raise SystemExit("GuitarAudioEngine.stopAll() konnte nicht abgegrenzt werden.")
    audio_cleanup="""
        // SAITENWERK_AUDIO_STOP_ALL_STREAMS_V1
        scheduled.toList().forEach { handler.removeCallbacks(it) }
        scheduled.clear()
        val saitenwerkStopPool=pool
        if(saitenwerkStopPool!=null) activeStreams.toList().forEach { saitenwerkActiveStreamId ->
            runCatching { saitenwerkStopPool.stop(saitenwerkActiveStreamId) }
        }
        activeStreams.clear()
        pendingActions.clear()
    """
    s=s[:closing]+audio_cleanup+s[closing:]
    main.write_text(s,encoding="utf-8")

s=ui.read_text(encoding="utf-8")
if "SAITENWERK_MELODY_STOP_SHARED_ENGINE_V1" not in s:
    old="        fun stopPlayback(){melodyToken++;melodyHandler.removeCallbacksAndMessages(null)}"
    new="        fun stopPlayback(){melodyToken++;melodyHandler.removeCallbacksAndMessages(null);GuitarAudioEngine.stopAll()}" + chr(10) + "        // SAITENWERK_MELODY_STOP_SHARED_ENGINE_V1"
    if old not in s: raise SystemExit("Melody stop anchor missing")
    s=s.replace(old,new,1)
    ui.write_text(s,encoding="utf-8")
print("SONGBOOK RENDERER / SHARED GUITAR ENGINE / PDF VALIDATION PATCH: PASS")
