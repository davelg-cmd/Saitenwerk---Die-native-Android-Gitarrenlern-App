from pathlib import Path
import os
root=Path(os.environ["PROJECT_DIR"])
imp=root/"app/src/main/java/de/saitenwerk/app/SongbookLayoutImporter.kt"
mel=root/"app/src/main/java/de/saitenwerk/app/SongbookMelodyGenerator.kt"
ui=root/"app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"

def patch(path, marker, old, new):
    s=path.read_text(encoding="utf-8")
    if marker in s:
        return
    if old not in s:
        raise SystemExit("Patchanker fehlt: " + path.name + ": " + marker)
    path.write_text(s.replace(old,new,1),encoding="utf-8")

patch(imp,"SAITENWERK_RAW_TEXT_RESCUE_V1",
'''                    val result=mutableListOf<LayoutPage>()
                    val totalPages=document.numberOfPages
''',
'''                    val result=mutableListOf<LayoutPage>()
                    val rawPageTexts=linkedMapOf<Int,String>()
                    val totalPages=document.numberOfPages
''')
patch(imp,"SAITENWERK_RAW_TEXT_WRITE_V1",
'''                                positions.addAll(textPositions)
                            }
''',
'''                                positions.addAll(textPositions)
                                // SAITENWERK_RAW_TEXT_WRITE_V1
                                super.writeString(text,textPositions)
                            }
''')
patch(imp,"SAITENWERK_RAW_TEXT_CAPTURE_V1",
'''                        stripper.getText(document)
                        var tokens=stripper.positions.mapNotNull { p ->
''',
'''                        // SAITENWERK_RAW_TEXT_CAPTURE_V1
                        val rawPageText=stripper.getText(document)
                        rawPageTexts[index+1]=rawPageText.trim()
                        var tokens=stripper.positions.mapNotNull { p ->
''')
patch(imp,"SAITENWERK_RAW_TEXT_RESCUE_V1",
'''            val parsedSongs=SongbookLayoutParser.parse(pages,source)
            // Validate every detected song independently. Keep each song's own line breaks,
''',
'''            // SAITENWERK_RAW_TEXT_RESCUE_V1: plain text rescue for damaged glyph coordinates.
            val rawTextWithPageMarkers=rawPageTexts.entries.joinToString("\\n") { entry ->
                "[[SAITENWERK_SEITE_" + entry.key + "]]\\n" + entry.value + "\\n"
            }
            val layoutSongs=SongbookLayoutParser.parse(pages,source)
            val fallbackSongs=runCatching { SongbookParser.parse(rawTextWithPageMarkers,source) }.getOrDefault(emptyList())
            fun songKey(value:String)=value.lowercase(Locale.ROOT).replace(Regex("[^\\\\p{L}\\\\p{N}]"),"")
            val fallbackByTitle=fallbackSongs.groupBy { songKey(it.title) }
            val rescuedSongs=layoutSongs.map { song ->
                val fallback=fallbackByTitle[songKey(song.title)]?.firstOrNull()
                val layoutLetters=song.lyrics.count { it.isLetter() }
                val fallbackLetters=fallback?.lyrics?.count { it.isLetter() } ?: 0
                val lyrics=if(layoutLetters<20 && fallbackLetters>layoutLetters) fallback!!.lyrics else song.lyrics
                song.copy(lyrics=lyrics,chords=(song.chords+fallback?.chords.orEmpty()).distinct())
            }
            val parsedSongs=if(rescuedSongs.isNotEmpty()) rescuedSongs else fallbackSongs
            val rescuedTextCount=rescuedSongs.count { merged ->
                val original=layoutSongs.firstOrNull { songKey(it.title)==songKey(merged.title) }
                original!=null && original.lyrics.count { it.isLetter() }<20 && merged.lyrics.count { it.isLetter() }>=20
            }
            val rescuedChordCount=rescuedSongs.count { merged ->
                val original=layoutSongs.firstOrNull { songKey(it.title)==songKey(merged.title) }
                original!=null && original.chords.isEmpty() && merged.chords.isNotEmpty()
            }
            // Validate every detected song independently. Keep each song's own line breaks,
''')
patch(imp,"SAITENWERK_RAW_TEXT_DIAGNOSTICS_V1",
'''                appendLine("Erkannte Songs: " + songs.size)
                appendLine("Auswertung der ersten " + min(10,pages.size) + " Seiten:")
''',
'''                // SAITENWERK_RAW_TEXT_DIAGNOSTICS_V1
                appendLine("Erkannte Songs: " + songs.size)
                appendLine("Text-Fallback aus PDF-Textschicht: " + rescuedTextCount + " Songs gerettet")
                appendLine("Zusätzliche Akkorde aus PDF-Textschicht: " + rescuedChordCount + " Songs ergänzt")
                appendLine("Fallback-Songs insgesamt: " + fallbackSongs.size)
                appendLine("Auswertung der ersten " + min(10,pages.size) + " Seiten:")
''')
patch(mel,"SAITENWERK_MELODY_FALLBACK_HARMONY_V1",
'''        val progression=chords.mapNotNull { c->root(c)?.let { Triple(c,it,tones(c)) } }
        if(progression.isEmpty()) return emptyList()
''',
'''        val detected=chords.mapNotNull { c->root(c)?.let { Triple(c,it,tones(c)) } }
        // SAITENWERK_MELODY_FALLBACK_HARMONY_V1: keep melody generation available
        // when PDF chord extraction fails; the UI discloses the neutral C-Am-F-G fallback.
        val progression=detected.ifEmpty {
            listOf("C","Am","F","G").mapNotNull { c->root(c)?.let { Triple(c,it,tones(c)) } }
        }
        if(progression.isEmpty()) return emptyList()
''')
patch(ui,"SAITENWERK_MELODY_FALLBACK_NOTICE_V1",
'''        panel.addView(label("Neu komponiert aus den Akkorden – nicht die Originalmelodie.",12f,Color.LTGRAY))
''',
'''        panel.addView(label("Neu komponiert – nicht die Originalmelodie.",12f,Color.LTGRAY))
        // SAITENWERK_MELODY_FALLBACK_NOTICE_V1
        if(song.chords.isEmpty()) panel.addView(label(
            "Im PDF wurden keine Akkorde erkannt. Die Ersatzmelodie nutzt vorläufig C–Am–F–G.",
            11f,Color.rgb(255,190,112)))
''')

s=ui.read_text(encoding="utf-8")
old='''                val invalidSongs=songs.filter { song ->
                    song.title.count { it.isLetter() } < 3
                }
'''
new='''                val invalidSongs=songs.filter { song ->
                    song.title.count { it.isLetter() } < 3 ||
                    (song.lyrics.count { it.isLetter() } < 20 && song.chords.isEmpty())
                }
'''
if old in s:
    ui.write_text(s.replace(old,new,1),encoding="utf-8")
elif "song.lyrics.count { it.isLetter() } < 20 && song.chords.isEmpty()" not in s:
    raise SystemExit("Patchanker fehlt: Importvalidierung")
print("SONGBOOK-TEXT/CHORD/MELODY-FALLBACK: PASS")
