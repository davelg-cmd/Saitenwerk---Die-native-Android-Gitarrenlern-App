#!/usr/bin/env python3
"""Make the adaptive PDF importer use the real PDF contents index when available."""
from pathlib import Path
import os

root = Path(os.environ["PROJECT_DIR"])
target = root / "app/src/main/java/de/saitenwerk/app/SongbookLayoutImporter.kt"
s = target.read_text(encoding="utf-8")

if "SAITENWERK_TOC_SEGMENTATION_V4" in s:
    print("TOC SEGMENTATION V4: already applied")
    raise SystemExit(0)

anchor = "    fun parse(pages:List<LayoutPage>,source:String):List<SongbookSong> {"
if anchor not in s:
    raise SystemExit("TOC SEGMENTATION V4: parse anchor missing.")

helper = r'''    private data class TocEntry(val number:Int,val label:String,val page:Int)
    private val tocLinePatterns = listOf(
        Regex("""^\s*(\d{1,4})[.)]\s*(.*?)\s*(?:\.{2,}|…{1,}|·{2,}|-{3,})\s*(\d{1,4})\s*$"""),
        Regex("""^\s*(\d{1,4})[.)]\s*(.{2,}?)\s+(\d{1,4})\s*$""")
    )

    private fun parseFromContents(pages:List<LayoutPage>,source:String):List<SongbookSong>? {
        val entries=mutableListOf<TocEntry>()
        var lastContentsPhysical=0
        pages.filter{it.number<=12}.forEach { page ->
            val raw=page.lines.map{it.text.replace('\u00A0',' ').replace(Regex("""\s+""")," ").trim()}.filter{it.isNotBlank()}
            val candidates=mutableListOf<String>()
            var pending=""
            fun flushPending(next:String?=null) {
                if(pending.isBlank()) return
                val combined=if(next.isNullOrBlank()) pending else "$pending $next"
                candidates += combined.replace(Regex("""\s+""")," ").trim()
                pending=""
            }
            raw.forEach { value ->
                val startsEntry=Regex("""^\s*\d{1,4}[.)]\s*""").containsMatchIn(value)
                val hasTrailingPage=Regex("""(?:\.{2,}|…{1,}|·{2,}|-{3,})\s*\d{1,4}\s*$""").containsMatchIn(value) ||
                    Regex("""\s+\d{1,4}\s*$""").containsMatchIn(value)
                if(startsEntry) {
                    if(pending.isNotBlank()) flushPending()
                    if(hasTrailingPage) candidates += value else pending=value
                } else if(pending.isNotBlank()) {
                    if(hasTrailingPage) flushPending(value) else pending += " $value"
                }
            }
            if(pending.isNotBlank()) flushPending()

            var found=false
            candidates.forEach { value ->
                val match=tocLinePatterns.firstNotNullOfOrNull { it.matchEntire(value) } ?: return@forEach
                val number=match.groupValues[1].toIntOrNull() ?: return@forEach
                val label=match.groupValues[2].trim().trim('.','·','…',' ','-')
                val songPage=match.groupValues[3].toIntOrNull() ?: return@forEach
                if(number>0 && songPage>1 && letters(label)>=3 && label.length<=180) {
                    entries += TocEntry(number,label,songPage)
                    found=true
                }
            }
            if(found) lastContentsPhysical=page.number
        }

        val ordered=entries.distinctBy{it.number}.sortedBy{it.number}
        if(ordered.size<20 || lastContentsPhysical==0) return null
        if(ordered.first().number!=1 || ordered.zipWithNext().any{it.first.number+1!=it.second.number}) return null
        if(ordered.first().page<=lastContentsPhysical || ordered.zipWithNext().any{it.first.page>=it.second.page}) return null
        val lastPhysical=pages.maxOfOrNull{it.number} ?: return null
        if(ordered.last().page>lastPhysical) return null

        val byNumber=pages.associateBy{it.number}
        val duplicateCounts=HashMap<String,Int>()
        val songs=mutableListOf<SongbookSong>()

        ordered.forEachIndexed { index,entry ->
            val endPage=ordered.getOrNull(index+1)?.page ?: (lastPhysical+1)
            val (baseTitle,artist)=titleAndArtistFromText(entry.label)
                ?: (cleanTitle(entry.label) to "Unbekannter Künstler")
            val key=baseTitle.lowercase(Locale.ROOT)+"|"+artist.lowercase(Locale.ROOT)
            val occurrence=(duplicateCounts[key] ?: 0)+1
            duplicateCounts[key]=occurrence
            val title=if(occurrence==1) baseTitle else "$baseTitle (Eintrag ${entry.number})"

            val body=mutableListOf<String>()
            val chords=linkedSetOf<String>()

            for(pageNumber in entry.page until endPage) {
                val page=byNumber[pageNumber] ?: continue
                val pageLines=page.lines.filterNot { line ->
                    val t=line.text.trim()
                    t.contains("Songbook vom",true) ||
                    t.contains("Lyricsarchiv.de",true) ||
                    Regex("""(?i)\bseite\s+\d+\s+von\s+\d+\b""").containsMatchIn(t)
                }
                val contentLines=if(pageNumber==entry.page) pageLines.dropWhile {
                    cleanTitle(it.text).equals(cleanTitle(entry.label),true) ||
                    cleanTitle(it.text).equals(cleanTitle(baseTitle),true)
                } else pageLines

                val chordRows=contentLines.filter{isChordLine(it)}
                val textRows=contentLines.filter{!isChordLine(it)}
                val attached=mutableMapOf<LayoutLine,MutableList<LayoutLine>>()
                val unattached=mutableListOf<LayoutLine>()

                chordRows.forEach { chordLine ->
                    val nearest=textRows.minByOrNull{abs(it.y-chordLine.y)}
                    if(nearest!=null && abs(nearest.y-chordLine.y)<=max(22f,chordLine.height*2.8f))
                        attached.getOrPut(nearest){mutableListOf()}.add(chordLine)
                    else unattached.add(chordLine)
                }

                textRows.forEach { textLine ->
                    val placements=attached[textLine].orEmpty().flatMap{chordPlacements(it,page)}.distinct()
                    placements.forEach{chords += it.substringBefore("@")}
                    val marker=if(placements.isEmpty()) "" else "[[CHORDS:"+placements.joinToString(",")+"]]"
                    body += marker+textLine.text
                }

                unattached.forEach { chordLine ->
                    val placements=chordPlacements(chordLine,page)
                    placements.forEach{chords += it.substringBefore("@")}
                    if(placements.isNotEmpty()) body += "[[CHORDS:"+placements.joinToString(",")+"]]"
                }
            }

            val lyrics=body.joinToString("\n").trim()
            if(baseTitle.length>=3 && letters(lyrics)>=30) {
                songs += SongbookSong(
                    title=title.take(120),
                    artist=artist.take(100),
                    lyrics=lyrics,
                    chords=chords.toList(),
                    source=source
                )
            }
        }

        if(songs.size < ordered.size*0.70) return null
        SongbookLayoutImporter.lastDiagnostic = buildString {
            appendLine("SAITENWERK PDF-IMPORT V4")
            appendLine("Seiten: ${pages.size}")
            appendLine("TOC-Einträge: ${ordered.size}")
            appendLine("Songs gespeichert: ${songs.size}")
            appendLine("Segmentierung: PDF-Inhaltsverzeichnis → physische Startseite → nächster TOC-Eintrag")
            appendLine("Metadaten: ausschließlich aus dem jeweiligen TOC-Eintrag; unbekannter Künstler bei Unsicherheit")
        }
        return songs
    }
    '''

s = s.replace(anchor, helper + anchor, 1)
s = s.replace(anchor + "\n        if(pages.isEmpty()) return emptyList()", anchor + "\n        if(pages.isEmpty()) return emptyList()\n        parseFromContents(pages,source)?.let { return it }", 1)
s = s.replace("private object SongbookLayoutParser {", "private object SongbookLayoutParser { // SAITENWERK_TOC_SEGMENTATION_V4", 1)

target.write_text(s, encoding="utf-8")
(root/"SAITENWERK_TOC_SEGMENTATION_V4.txt").write_text(
    "TOC-first PDF segmentation V4: wrapped contents entries are reassembled; each song uses the exact TOC page range; title/artist come only from the same TOC entry; fallback remains available if the TOC fails validation.\n",
    encoding="utf-8"
)
print("TOC SEGMENTATION V4: PASS")
