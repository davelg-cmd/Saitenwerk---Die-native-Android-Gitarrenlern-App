#!/usr/bin/env python3
"""Harden the PDF song importer with per-song segmentation and confidence scoring."""
from pathlib import Path
import os

root = Path(os.environ["PROJECT_DIR"])
target = root / "app/src/main/java/de/saitenwerk/app/SongbookLayoutImporter.kt"
marker = root / "SAITENWERK_ADAPTIVE_PDF_IMPORT_V3.txt"
s = target.read_text(encoding="utf-8")

parser_start = s.find("private object SongbookLayoutParser {")
if parser_start < 0:
    raise SystemExit("Adaptive PDF Import V3: SongbookLayoutParser anchor missing.")

parser = r'''private object SongbookLayoutParser {
    private val chord=Regex("""^[A-H](?:#|b)?(?:maj(?:7|9|11|13)?|m(?:aj7|7|9|11|13)?|sus[24]?|add9|dim7?|aug|[0-9]{1,2})?(?:\([^()]{1,12}\))?(?:/[A-H](?:#|b)?)?$""",RegexOption.IGNORE_CASE)
    private fun chordValue(raw:String)=raw.trim().trim('(',')','[',']','{','}',',',':',';','|')
    private fun isChordToken(raw:String)=chord.matches(chordValue(raw))
    private val toc=Regex("""\s*(?:\.{2,}|…{1,})\s*\d{1,4}\s*$""")
    private val hintStart=Regex("""(?i)^(?:intro|outro|zwischenspiel|interlude|solo|bridge|capo|trans\.?|transponier|stimmung|tuning|spielhinweis|hinweis|gitarrenhinweis|akkordfolge|tempo|bpm)\b""")
    private val explicitArtist=Regex("""(?i)^(?:von|artist|interpret|künstler|gesungen von|performed by)\s*[:\-–—]\s*.+$""")
    private fun isChordLine(line:LayoutLine)=line.tokens.isNotEmpty() &&
        line.tokens.all { isChordToken(it.text) } && line.tokens.size<=24
    private fun letters(s:String)=s.count{it.isLetter()}
    private fun cleanTitle(s:String)=s.trim().trim('#','*','-','♪','♫',' ').replace(Regex("""\s+""")," ")
    private fun wordCount(s:String)=s.trim().split(Regex("""\s+""")).filter{it.isNotBlank()}.size
    private fun isSentenceLike(s:String)=s.count{it in ".!?;:"}>=2 || s.endsWith(".") || s.endsWith(",") || s.endsWith(":")
    private fun isLikelyArtist(s:String):Boolean {
        val t=cleanTitle(s)
        if(t.length !in 2..60 || wordCount(t) !in 1..8 || letters(t)<2) return false
        if(isSentenceLike(t) || isChordToken(t) || hintStart.containsMatchIn(t)) return false
        val words=t.split(Regex("""\s+""")).filter{it.isNotBlank()}
        val capitalized=words.count { it.firstOrNull()?.isUpperCase()==true }
        return capitalized >= max(1, words.size-1) && !t.matches(Regex("""\d+.*"""))
    }

    private fun titleAndArtistFromText(raw:String):Pair<String,String>? {
        val title=cleanTitle(raw)
        val parenthetical=Regex("""^(.*?)\s+\(([^()]*)\)\s*$""").matchEntire(title)
        if(parenthetical!=null) return cleanTitle(parenthetical.groupValues[1]) to parenthetical.groupValues[2].trim()
        val dash=Regex("""^(.{3,90}?)\s+[–—-]\s+([^–—-]{2,60})$""").matchEntire(title)
        if(dash!=null) return cleanTitle(dash.groupValues[1]) to dash.groupValues[2].trim()
        return null
    }

    private data class Candidate(val page:Int,val line:Int,val score:Int,val title:String)

    private fun candidateScore(page:LayoutPage,index:Int,median:Float):Candidate? {
        val line=page.lines[index]
        val text=cleanTitle(line.text)
        if(text.length !in 3..100 || letters(text)<3 || isChordLine(line) || toc.containsMatchIn(text) ||
            hintStart.containsMatchIn(text) || text.matches(Regex("""^\\d{1,4}$"""))) return null
        if(Regex("""(?i)^(seite|page|inhalt|inhaltsverzeichnis|index|copyright|www\\.|trans\\.?|capo\\b|stimmung\\b|tuning\\b)""").containsMatchIn(text)) return null
        if(wordCount(text)>14 || (wordCount(text)>11 && text.length>65) || isSentenceLike(text)) return null

        val prev=page.lines.getOrNull(index-1)
        val next=page.lines.getOrNull(index+1)
        val gapBefore=prev?.let{line.y-(it.y+it.height)} ?: line.y
        val gapAfter=next?.let{it.y-(line.y+line.height)} ?: line.height
        val large=line.fontSize>=median*1.15f
        val bold=Regex("""(?i)(bold|black|demi|heavy|semibold)""").containsMatchIn(line.fontName)
        val nearTop=line.y<page.height*0.24f
        val strongGapBefore=gapBefore>median*0.80f
        val strongGapAfter=gapAfter>median*0.55f

        var followingText=0
        var followingChords=0
        var explicitMeta=0
        var shortFollowing=0
        for(k in 1..min(8,page.lines.size-index-1)){
            val n=page.lines[index+k]
            if(explicitArtist.matches(n.text.trim())) explicitMeta++
            else if(isChordLine(n)) followingChords++
            else if(letters(n.text)>=8 && !hintStart.containsMatchIn(n.text)) followingText++
            if(k<=3 && isLikelyArtist(n.text)) shortFollowing++
        }

        // A real song heading normally has actual song material immediately
        // below it. Chords are helpful but are not mandatory because many
        // PDF layouts put lyrics first and chords elsewhere.
        val hasBody=followingText>=2 || (followingText>=1 && followingChords>=1) ||
            explicitMeta>0 || shortFollowing>0
        val encodedMeta=titleAndArtistFromText(text)!=null

        var score=0
        if(large) score+=2
        if(bold) score+=2
        if(strongGapBefore) score+=2
        if(strongGapAfter) score+=1
        if(nearTop) score+=1
        if(hasBody) score+=3
        if(encodedMeta) score+=4
        if(explicitMeta>0) score+=3
        if(shortFollowing>0) score+=2
        if(wordCount(text)<=8) score+=1
        if(text.length<=70) score+=1

        val layoutSignals=(if(large) 1 else 0)+(if(bold) 1 else 0)+
            (if(strongGapBefore) 1 else 0)+(if(strongGapAfter) 1 else 0)
        val positionalSignal=nearTop && index<=8
        val structuralSignal=layoutSignals>=1 || positionalSignal
        if(!hasBody || (!structuralSignal && encodedMeta.not() && explicitMeta==0)) return null
        if(score<6) return null
        return Candidate(page.number,index,score,text)
    }

    private fun findCandidates(pages:List<LayoutPage>):List<Candidate> {
        val raw=mutableListOf<Candidate>()
        pages.forEach { page ->
            val median=(page.lines.map{it.height}.sorted().let{it.getOrNull(it.size/2)} ?: 8f).coerceAtLeast(1f)
            page.lines.indices.forEach { index ->
                candidateScore(page,index,median)?.let { raw += it }
            }
        }

        // Two nearby candidates are often the same heading seen once by the
        // PDF text layer and once by OCR. Keep the stronger one.
        val deduped=mutableListOf<Candidate>()
        raw.sortedWith(compareBy<Candidate>{it.page}.thenBy{it.line}).forEach { candidate ->
            val previous=deduped.lastOrNull()
            if(previous!=null && previous.page==candidate.page && abs(previous.line-candidate.line)<=2) {
                if(candidate.score>previous.score) {
                    deduped[deduped.lastIndex]=candidate
                }
            } else {
                deduped += candidate
            }
        }

        // A title that repeats on many pages is usually a running header,
        // table-of-contents entry or footer, not a song boundary.
        val repeated=deduped.groupBy { it.title.lowercase(Locale.ROOT) }
            .filter { (_,v)->v.map{it.page}.distinct().size>=3 }
            .keys
        return deduped.filter { it.title.lowercase(Locale.ROOT) !in repeated }
    }

    private fun metadata(raw:String, nearby:List<LayoutLine>):Pair<String,String> {
        titleAndArtistFromText(raw)?.let { return it.first.take(120) to it.second.take(100) }

        val explicit=nearby.drop(1).take(7).firstOrNull { explicitArtist.matches(it.text.trim()) }
        if(explicit!=null) {
            val artist=explicit.text.replaceFirst(
                Regex("""(?i)^(?:von|artist|interpret|künstler|gesungen von|performed by)\s*[:\-–—]\s*"""),""
            ).trim()
            if(artist.isNotBlank()) return cleanTitle(raw).take(120) to artist.take(100)
        }

        // Only accept an unlabeled artist if the line itself looks like a
        // proper name. Never use an arbitrary lyric sentence as artist.
        val artistIndex=nearby.drop(1).take(3).indexOfFirst { isLikelyArtist(it.text) }
        if(artistIndex>=0) return cleanTitle(raw).take(120) to cleanTitle(nearby[artistIndex+1].text).take(100)

        return cleanTitle(raw).take(120) to "Unbekannter Künstler"
    }

    private fun chordPlacements(line:LayoutLine,page:LayoutPage):List<String> =
        line.tokens.mapNotNull { token ->
            val value=chordValue(token.text)
            if(!isChordToken(value)) null else {
                val x=(token.x/page.width).coerceIn(0f,0.98f)
                value+"@"+String.format(Locale.US,"%.3f",x)
            }
        }

    private fun collectSegment(pages:List<LayoutPage>,start:Candidate,end:Candidate?):List<Pair<LayoutPage,LayoutLine>> {
        val collected=mutableListOf<Pair<LayoutPage,LayoutLine>>()
        val endPage=end?.page?.minus(1) ?: pages.lastIndex+1
        for(pi in (start.page-1)..endPage) {
            if(pi !in pages.indices) continue
            val page=pages[pi]
            val from=if(pi==start.page-1) start.line else 0
            val until=if(end!=null && pi==end.page-1) end.line else page.lines.size
            if(from<until) page.lines.subList(from,until).forEach { collected += page to it }
        }
        return collected
    }

    fun parse(pages:List<LayoutPage>,source:String):List<SongbookSong> {
        if(pages.isEmpty()) return emptyList()
        val candidates=findCandidates(pages)
        if(candidates.isEmpty()) return emptyList()

        val songs=mutableListOf<SongbookSong>()
        candidates.forEachIndexed { index,candidate ->
            val next=candidates.getOrNull(index+1)
            val collected=collectSegment(pages,candidate,next)
            if(collected.size<3) return@forEachIndexed

            val firstLines=collected.take(8).map{it.second}
            val (title,artist)=metadata(candidate.title,firstLines)
            val body=mutableListOf<String>()
            val allChords=linkedSetOf<String>()

            // Parsing is deliberately confined to this segment. A chord or
            // metadata line from the next song can therefore never leak into
            // the current song.
            collected.drop(1).groupBy{it.first.number}.values.forEach { pageItems ->
                val page=pageItems.first().first
                val lines=pageItems.map{it.second}
                val chordRows=lines.filter{isChordLine(it)}
                val textRows=lines.filter{!isChordLine(it)}
                val attached=mutableMapOf<LayoutLine,MutableList<LayoutLine>>()
                val unattached=mutableListOf<LayoutLine>()

                chordRows.forEach { chordLine ->
                    val nearest=textRows.minByOrNull { abs(it.y-chordLine.y) }
                    val maxDistance=max(22f,chordLine.height*2.8f)
                    if(nearest!=null && abs(nearest.y-chordLine.y)<=maxDistance)
                        attached.getOrPut(nearest){mutableListOf()}.add(chordLine)
                    else unattached.add(chordLine)
                }

                textRows.forEach { textLine ->
                    val placements=attached[textLine].orEmpty()
                        .flatMap{chordPlacements(it,page)}
                        .distinct()
                    placements.forEach { allChords += it.substringBefore("@") }
                    val marker=if(placements.isEmpty()) "" else "[[CHORDS:"+placements.joinToString(",")+"]]"
                    body += marker+textLine.text
                }

                unattached.forEach { chordLine ->
                    val placements=chordPlacements(chordLine,page)
                    placements.forEach { allChords += it.substringBefore("@") }
                    if(placements.isNotEmpty()) body += "[[CHORDS:"+placements.joinToString(",")+"]]"
                }
            }

            val lyrics=body.joinToString("\n").trim()
            if(title.length>=3 && letters(lyrics)>=30) {
                val fingerprint=title.lowercase(Locale.ROOT)+"|"+artist.lowercase(Locale.ROOT)
                if(songs.none {
                    (it.title.lowercase(Locale.ROOT)+"|"+it.artist.lowercase(Locale.ROOT))==fingerprint
                }) {
                    songs += SongbookSong(
                        title=title,
                        artist=artist,
                        lyrics=lyrics,
                        chords=allChords.toList(),
                        source=source
                    )
                }
            }
        }

        SongbookLayoutImporter.lastDiagnostic = buildString {
            appendLine("SAITENWERK PDF-IMPORT V3")
            appendLine("Seiten: ${pages.size}")
            appendLine("Titelkandidaten: ${candidates.size}")
            appendLine("Songs gespeichert: ${songs.size}")
            appendLine("Regel: Jeder Song wird zuerst als eigenes Segment isoliert; Metadaten werden erst danach ausgewertet.")
            candidates.take(20).forEach {
                appendLine("Seite ${it.page}, Zeile ${it.line+1}, Score ${it.score}: ${it.title}")
            }
        }
        return songs
    }
}
'''

# Replace everything from the parser declaration to EOF. The generated helper
# ends with this parser, so this is deterministic and does not touch importPdf.
s = s[:parser_start] + parser + "\n"
s = s.replace("if(extractedChars<18) {", "if(extractedChars<80) {", 1)
s = s.replace("if(extractedChars<80) {", "if(extractedChars<80) {", 1)
if "if(extractedChars<80) {" not in s:
    raise SystemExit("Adaptive PDF Import V3: OCR threshold anchor missing.")

marker.write_text(
    "SaitenWerk adaptiver PDF-Import V4 – per-Song-Segmentierung, "
    "mehrsignalisierte Titelgrenzen, Metadaten-Isolation und Confidence-Scoring\n",
    encoding="utf-8",
)
print("ADAPTIVER-PDF-IMPORT V3: PASS – Parser durch segmentbasierte, layoutadaptive Erkennung ersetzt.")
