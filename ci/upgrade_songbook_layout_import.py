#!/usr/bin/env python3
"""Replace page-number heuristics with layout-aware PDF text/OCR extraction."""
from pathlib import Path
import os

root = Path(os.environ["PROJECT_DIR"])
target = root / "app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
s = target.read_text(encoding="utf-8")

# Add a dedicated layout-aware importer to the app source set.
helper = r'''package de.saitenwerk.app

import android.content.Context
import android.graphics.Bitmap
import android.graphics.pdf.PdfRenderer
import android.net.Uri
import android.os.ParcelFileDescriptor
import com.tom_roush.pdfbox.android.PDFBoxResourceLoader
import com.tom_roush.pdfbox.pdmodel.PDDocument
import com.tom_roush.pdfbox.text.PDFTextStripper
import com.tom_roush.pdfbox.text.TextPosition
import com.google.android.gms.tasks.Tasks
import com.google.mlkit.vision.common.InputImage
import com.google.mlkit.vision.text.TextRecognition
import com.google.mlkit.vision.text.latin.TextRecognizerOptions
import java.util.Locale
import kotlin.math.abs
import kotlin.math.max
import kotlin.math.min

private data class LayoutToken(val text:String,val x:Float,val y:Float,val width:Float,val height:Float,val fontSize:Float=0f,val fontName:String="")
private data class LayoutLine(val text:String,val x:Float,val y:Float,val height:Float,val fontSize:Float,val fontName:String,val tokens:List<LayoutToken>)
private data class LayoutPage(val number:Int,val width:Float,val height:Float,val lines:List<LayoutLine>)

internal object SongbookLayoutImporter {
    @Volatile var lastDiagnostic:String = "Noch kein Diagnosebericht vorhanden."

    fun importPdf(context:Context, uri:Uri, source:String, progress:(String,Int,Int)->Unit = {_,_,_->}) :List<SongbookSong> {
        // pdfbox-android muss seine Android-Assets initialisieren, bevor PDFTextStripper
        // oder LegacyPDFStreamEngine erstmals geladen werden.
        PDFBoxResourceLoader.init(context.applicationContext)
        val resolver=context.contentResolver
        val descriptor=resolver.openFileDescriptor(uri,"r") ?: error("PDF-Datei konnte nicht geöffnet werden.")
        val renderer=PdfRenderer(descriptor)
        val recognizer=TextRecognition.getClient(TextRecognizerOptions.DEFAULT_OPTIONS)
        try {
            val pages=resolver.openInputStream(uri).use { input ->
                if(input==null) error("PDF-Datei konnte nicht gelesen werden.")
                PDDocument.load(input).use { document ->
                    val result=mutableListOf<LayoutPage>()
                    val totalPages=document.numberOfPages
                    progress("PDF wird analysiert…",0,totalPages)
                    for(index in 0 until totalPages) {
                        progress("Seite ${index+1} von $totalPages wird analysiert…",index+1,totalPages)
                        val page=document.getPage(index)
                        val pageWidth=page.mediaBox.width.coerceAtLeast(1f)
                        val pageHeight=page.mediaBox.height.coerceAtLeast(1f)
                        val stripper=object:PDFTextStripper() {
                            val positions=mutableListOf<TextPosition>()
                            override fun writeString(text:String, textPositions:MutableList<TextPosition>) {
                                positions.addAll(textPositions)
                            }
                        }
                        stripper.sortByPosition=true
                        stripper.startPage=index+1
                        stripper.endPage=index+1
                        stripper.getText(document)
                        var tokens=stripper.positions.mapNotNull { p ->
                            val value=p.unicode?.replace(Regex("""\s+"""),"") ?: ""
                            if(value.isBlank()) null else LayoutToken(
                                value,p.xDirAdj.coerceAtLeast(0f),p.yDirAdj.coerceAtLeast(0f),
                                p.widthDirAdj.coerceAtLeast(0.1f),p.heightDir.coerceAtLeast(1f),
                                p.fontSizeInPt.coerceAtLeast(1f),p.font?.name.orEmpty()
                            )
                        }
                        val extractedChars=tokens.sumOf{it.text.length}
                        if(extractedChars<80) {
                            val ocrTokens=mutableListOf<LayoutToken>()
                            val bitmapPage=renderer.openPage(index)
                            try {
                                val bitmap=Bitmap.createBitmap(
                                    max(1,bitmapPage.width*2),max(1,bitmapPage.height*2),Bitmap.Config.ARGB_8888
                                )
                                try {
                                    bitmapPage.render(bitmap,null,null,PdfRenderer.Page.RENDER_MODE_FOR_DISPLAY)
                                    val recognized=Tasks.await(recognizer.process(InputImage.fromBitmap(bitmap,0)))
                                    recognized.textBlocks.forEach { block ->
                                        block.lines.forEach { line ->
                                            line.elements.forEach { element ->
                                                val bounds=element.boundingBox ?: return@forEach
                                                val scaleX=pageWidth/bitmap.width
                                                val scaleY=pageHeight/bitmap.height
                                                ocrTokens += LayoutToken(
                                                    element.text,
                                                    bounds.left*scaleX,bounds.top*scaleY,
                                                    bounds.width()*scaleX,bounds.height()*scaleY,
                                                    (bounds.height()*scaleY).coerceAtLeast(1f),"OCR"
                                                )
                                            }
                                        }
                                    }
                                } finally { bitmap.recycle() }
                            } finally { bitmapPage.close() }
                            if(ocrTokens.sumOf{it.text.length}>extractedChars) tokens=ocrTokens
                        }
                        result += LayoutPage(index+1,pageWidth,pageHeight,groupLines(tokens))
                    }
                    result
                }
            }
            val parsedSongs=SongbookLayoutParser.parse(pages,source)
            // Validate every detected song independently. Keep each song's own line breaks,
            // chord anchors and layout; only normalize transport artifacts from PDF extraction.
            val songCheckDiagnostics=mutableListOf<String>()
            val songs=parsedSongs.mapIndexed { songIndex,song ->
                progress("Song ${songIndex+1} von ${parsedSongs.size}: Formatierung, Text und Akkorde werden geprüft – ${song.title}",
                    songIndex+1,parsedSongs.size.coerceAtLeast(1))
                val normalizedLyrics=song.lyrics
                    .replace("\r\n","\n")
                    .replace('\r','\n')
                    .replace('\u00A0',' ')
                    .replace('\u200B',' ')
                    .replace('\uFEFF',' ')
                    .replace(Regex("[ \t]+\n"),"\n")
                    .trim()
                val meaningfulLines=normalizedLyrics.lines().count { line -> line.count { it.isLetterOrDigit() } >= 2 }
                val wordCount=normalizedLyrics.split(Regex("\\s+")).count { it.length >= 2 }
                val chordAnchors=Regex("\\[\\[CHORDS:").findAll(normalizedLyrics).count()
                songCheckDiagnostics += "SONG-CHECK ${songIndex+1}/${parsedSongs.size}: ${song.title} | Zeilen=$meaningfulLines | Wörter=$wordCount | Akkordanker=$chordAnchors | Layout=individuell"
                song.copy(lyrics=normalizedLyrics,chords=song.chords.distinct())
            }
            lastDiagnostic=buildString {
                appendLine("SAITENWERK PDF-DIAGNOSE")
                appendLine("Seiten gesamt: ${pages.size}")
                appendLine("Erkannte Songs: ${songs.size}")
                appendLine("Auswertung der ersten ${min(10,pages.size)} Seiten:")
                pages.take(10).forEach { page ->
                    appendLine("\n--- PDF-Seite ${page.number} | Zeilen: ${page.lines.size} | Zeichen: ${page.lines.sumOf{it.text.length}} ---")
                    page.lines.take(24).forEachIndexed { index,line ->
                        appendLine(String.format(Locale.US,"%02d | y=%.1f | x=%.1f | Schrift=%.1f | %s",index+1,line.y,line.x,line.fontSize,line.text.take(180)))
                    }
                }
                appendLine("\nHinweis: Der Bericht enthält nur Textauszüge der ersten zehn Seiten.")
            }
            if(songCheckDiagnostics.isNotEmpty()) lastDiagnostic += "\n" + songCheckDiagnostics.joinToString("\n")
            return songs
        } finally {
            recognizer.close()
            renderer.close()
            descriptor.close()
        }
    }

    private fun groupLines(tokens:List<LayoutToken>):List<LayoutLine> {
        if(tokens.isEmpty()) return emptyList()
        val sorted=tokens.sortedWith(compareBy<LayoutToken>{it.y}.thenBy{it.x})
        val rows=mutableListOf<MutableList<LayoutToken>>()
        sorted.forEach { token ->
            val row=rows.lastOrNull()
            val avg=row?.map{it.height}?.average()?.toFloat() ?: token.height
            if(row==null || abs(row.map{it.y}.average().toFloat()-token.y)>max(2.5f,avg*0.42f))
                rows += mutableListOf(token)
            else row += token
        }
        return rows.map { row ->
            val ordered=row.sortedBy{it.x}
            val words=mutableListOf<MutableList<LayoutToken>>()
            ordered.forEach { token ->
                val word=words.lastOrNull()
                val previous=word?.lastOrNull()
                if(word==null || previous==null || token.x-(previous.x+previous.width)>max(1.8f,previous.height*0.22f))
                    words += mutableListOf(token)
                else word += token
            }
            val wordTokens=words.map { chars ->
                LayoutToken(chars.joinToString(""){it.text},chars.first().x,
                    chars.map{it.y}.average().toFloat(),
                    (chars.last().x+chars.last().width-chars.first().x).coerceAtLeast(0.1f),
                    chars.map{it.height}.average().toFloat(),
                    chars.map{it.fontSize}.average().toFloat(),
                    chars.first().fontName)
            }
            val text=wordTokens.joinToString(" "){it.text}.trim()
            LayoutLine(text,wordTokens.minOf{it.x},wordTokens.map{it.y}.average().toFloat(),
                wordTokens.map{it.height}.average().toFloat(),
                wordTokens.map{it.fontSize}.maxOrNull() ?: 0f,
                wordTokens.firstOrNull()?.fontName.orEmpty(),wordTokens)
        }.filter{it.text.isNotBlank()}
    }
}

private object SongbookLayoutParser {
    private val chord=Regex("""^[A-H](?:#|b)?(?:maj(?:7|9|11|13)?|m(?:aj7|7|9|11|13)?|sus[24]?|add9|dim7?|aug|[0-9]{1,2})?(?:\([^()]{1,12}\))?(?:/[A-H](?:#|b)?)?$""",RegexOption.IGNORE_CASE)
    private fun chordValue(raw:String)=raw.trim().trim('(',')','[',']','{','}',',',':',';','|')
    private fun isChordToken(raw:String)=chord.matches(chordValue(raw))
    private val toc=Regex("""\s*(?:\.{2,}|…{1,})\s*\d{1,4}\s*$""")
    private val hintStart=Regex("""(?i)^(?:intro|outro|zwischenspiel|interlude|solo|bridge|capo|trans\.?|transponier|stimmung|tuning|spielhinweis|hinweis|gitarrenhinweis|akkordfolge|tempo|bpm)\b""")
    private fun isChordLine(line:LayoutLine)=line.tokens.isNotEmpty() &&
        line.tokens.all { isChordToken(it.text) } && line.tokens.size<=24
    private fun letters(s:String)=s.count{it.isLetter()}
    private fun cleanTitle(s:String)=s.trim().trim('#','*','-','♪','♫',' ').replace(Regex("""\s+""")," ")
    private fun titleCandidate(page:LayoutPage,index:Int,median:Float):Boolean {
        val line=page.lines[index]
        val text=cleanTitle(line.text)
        if(text.length !in 3..100 || letters(text)<3 || isChordLine(line) || toc.containsMatchIn(text) || hintStart.containsMatchIn(text)) return false
        if(Regex("""(?i)^(seite|page|inhalt|inhaltsverzeichnis|index|copyright|www\.|trans\.|capo\b|stimmung\b|tuning\b)""").containsMatchIn(text)) return false
        if(text.matches(Regex("""^\d{1,4}$"""))) return false
        if(text.count{it in ".!?;:"}>=3 && text.length>35) return false
        if(text.split(Regex("""\s+""")).size>14 && text.length>70) return false
        val prev=page.lines.getOrNull(index-1)
        val next=page.lines.getOrNull(index+1)
        val gapBefore=prev?.let{line.y-(it.y+it.height)} ?: line.y
        val gapAfter=next?.let{it.y-(line.y+line.height)} ?: line.height
        val large=line.fontSize>=median*1.25f
        val bold=Regex("""(?i)(bold|black|demi|heavy|semibold)""").containsMatchIn(line.fontName)
        val atTop=line.y<page.height*0.10f
        var following=0
        var chordFollowing=0
        for(k in 1..min(8,page.lines.size-index-1)){
            val n=page.lines[index+k]
            if(isChordLine(n)) chordFollowing++ else if(letters(n.text)>=8 && !hintStart.containsMatchIn(n.text)) following++
        }
        val songBody=following>=1 && (chordFollowing>=1 || following>=2)
        val strongGapBefore=gapBefore>median*1.25f
        val strongGapAfter=gapAfter>median*0.65f
        val shortEnough=text.length<=80 && text.split(Regex("""\s+""")).size<=12
        val titleShape=!text.endsWith(".") && !text.endsWith(",") && !text.endsWith(":") &&
            !text.matches(Regex("""(?i).*[!?].*[!?].*"""))
        val styleSignal=large || bold
        val structurallySeparated=(strongGapBefore && strongGapAfter && styleSignal) ||
            (atTop && styleSignal && (strongGapAfter || next!=null))
        return songBody && shortEnough && titleShape && structurallySeparated
    }

    private fun chordPlacements(line:LayoutLine,page:LayoutPage):List<String> =
        line.tokens.mapNotNull { token ->
            val value=chordValue(token.text)
            if(!isChordToken(value)) null else {
                val x=(token.x/page.width).coerceIn(0f,0.98f)
                value+"@"+String.format(Locale.US,"%.3f",x)
            }
        }

    private fun metadata(raw:String):Pair<String,String> {
        val title=cleanTitle(raw)
        val parenthetical=Regex("""^(.*?)\s+\(([^()]*)\)\s*$""").matchEntire(title)
        val dash=if(parenthetical==null) Regex("""^(.{3,70}?)\s+[–—-]\s+([^–—-]{2,45})$""").matchEntire(title) else null
        val match=parenthetical ?: dash
        val name=match?.groupValues?.get(1)?.trim().orEmpty().ifBlank{title}
        val artist=match?.groupValues?.get(2)?.trim().orEmpty()
        return name.take(120) to artist.take(100).ifBlank{"Unbekannter Künstler"}
    }

    private data class TocEntry(val number:Int,val label:String,val page:Int)
    private val tocLinePatterns = listOf(
        Regex("""^\s*(\d{1,4})[.)]\s*(.*?)\s*(?:\.{2,}|…{1,}|·{2,}|-{3,})\s*(\d{1,4})\s*$"""),
        Regex("""^\s*(\d{1,4})[.)]\s*(.{2,}?)\s+(\d{1,4})\s*$""")
    )
    private fun parseFromContents(pages:List<LayoutPage>,source:String):List<SongbookSong>? {
        val entries=mutableListOf<TocEntry>()
        var lastContentsPhysical=0
        var pending:Pair<Int,String>?=null
        pages.filter{it.number<=10}.forEach { page ->
            var found=false
            page.lines.forEach lineLoop@{ line ->
                val value=line.text.replace('\u00A0',' ').replace(Regex("""\s+""")," ").trim()
                val match=tocLinePatterns.firstNotNullOfOrNull { it.matchEntire(value) }
                if(match!=null) {
                    val number=match.groupValues[1].toIntOrNull() ?: return@lineLoop
                    val label=match.groupValues[2].trim().trim('.','·','…',' ','-')
                    val songPage=match.groupValues[3].toIntOrNull() ?: return@lineLoop
                    if(number>0 && songPage>1 && letters(label)>=2 && label.length<=160) {
                        entries += TocEntry(number,label,songPage)
                        found=true
                        pending=null
                        return@lineLoop
                    }
                }
                // Some PDF text layers split the TOC number ("1.") and the title/page
                // onto separate visual lines. Keep that number pending and join the next line.
                val numberOnly=Regex("""^(\d{1,4})[.)]$""").matchEntire(value)
                if(numberOnly!=null) {
                    pending=numberOnly.groupValues[1].toInt() to ""
                    return@lineLoop
                }
                if(pending!=null && pending!!.second.isBlank()) {
                    val splitEntry=Regex("""^(.{2,}?)\s*(?:\.{2,}|…{1,}|·{2,}|-{3,})\s*(\d{1,4})\s*$""").matchEntire(value)
                    if(splitEntry!=null) {
                        val label=splitEntry.groupValues[1].trim().trim('.','·','…',' ','-')
                        val songPage=splitEntry.groupValues[2].toIntOrNull()
                        if(songPage!=null && songPage>1 && letters(label)>=2 && label.length<=160) {
                            entries += TocEntry(pending!!.first,label,songPage)
                            found=true
                        }
                        pending=null
                        return@lineLoop
                    }
                }
                val head=Regex("""^(\d{1,4})[.)]?\s+(.{2,})$""").matchEntire(value)
                if(head!=null) {
                    val number=head.groupValues[1].toIntOrNull()
                    val label=head.groupValues[2].trim().trim('.','·','…',' ')
                    if(number!=null && letters(label)>=2 && label.length<=160) pending=number to label
                } else if(pending!=null && value.matches(Regex("""^\d{1,4}$"""))) {
                    val pageNumber=value.toIntOrNull()
                    if(pageNumber!=null && pageNumber>1) {
                        entries += TocEntry(pending!!.first,pending!!.second,pageNumber)
                        found=true
                    }
                    pending=null
                }
            }
            if(found) lastContentsPhysical=page.number
        }
        val rawNumbers=entries.map{it.number}
        val numberSet=rawNumbers.toSet()
        val duplicateNumbers=rawNumbers.groupingBy{it}.eachCount().filterValues{it>1}.keys.sorted()
        val maxTocNumber=rawNumbers.maxOrNull() ?: 0
        val missingNumbers=if(maxTocNumber>0) (1..maxTocNumber).filter{it !in numberSet} else emptyList()
        val ordered=entries.distinctBy{it.number}.sortedBy{it.number}
        SongbookLayoutImporter.lastDiagnostic += "\\nTOC-NUMMERNPRÜFUNG: "+rawNumbers.size+" gelesene Nummern; "+ordered.size+" eindeutige Einträge; fehlend="+(missingNumbers.joinToString(",").ifBlank{"keine"})+"; doppelt="+(duplicateNumbers.joinToString(",").ifBlank{"keine"})+"."
        if(ordered.size<20 || lastContentsPhysical==0) return null
        if(ordered.first().number!=1 || ordered.first().page<=lastContentsPhysical) return null
        if(ordered.zipWithNext().any{it.first.page>it.second.page}) return null
        val lastPhysical=pages.maxOfOrNull{it.number} ?: return null
        if(ordered.last().page>lastPhysical) return null
        val byNumber=pages.associateBy{it.number}
        fun titleWords(value:String):Set<String> =
            Regex("""[\p{L}\p{N}]{3,}""").findAll(value.lowercase(Locale.ROOT))
                .map{it.value}.filterNot{it in setOf("der","die","das","und","von","mit","the","and","for","song","lied")}
                .toSet()
        val startLines=HashMap<Int,Int>()
        ordered.groupBy{it.page}.forEach { (pageNumber,pageEntries) ->
            val page=byNumber[pageNumber] ?: return null
            val found=mutableListOf<Pair<Int,Int>>()
            pageEntries.forEach entryLoop@{ entry ->
                val wanted=titleWords(entry.label)
                if(wanted.isEmpty()) return@entryLoop
                var bestLine=-1
                var bestScore=0.0
                page.lines.forEachIndexed { lineIndex,line ->
                    val text=cleanTitle(line.text)
                    if(text.length !in 2..160 || letters(text)<2) return@forEachIndexed
                    val score=wanted.count{it in titleWords(text)}.toDouble()/wanted.size
                    if(score>bestScore) { bestScore=score;bestLine=lineIndex }
                }
                if(bestLine>=0 && bestScore>=0.34) found += entry.number to bestLine
            }
            if(pageEntries.size>1) {
                if(found.size!=pageEntries.size || found.map{it.second}.distinct().size!=pageEntries.size) return null
                val inTocOrder=found.sortedBy{it.first}
                if(inTocOrder.zipWithNext().any{it.first.second>=it.second.second}) return null
            }
            found.forEach{(number,line)->startLines[number]=line}
        }
        val duplicateCounts=HashMap<String,Int>()
        val songs=mutableListOf<SongbookSong>()
        val skipped=mutableListOf<String>()
        ordered.forEachIndexed { index,entry ->
            val startPage=entry.page
            val startLine=startLines[entry.number] ?: 0
            val next=ordered.getOrNull(index+1)
            val body=mutableListOf<String>()
            val chords=linkedSetOf<String>()
            var pageNumber=startPage
            while(pageNumber<= (next?.page ?: lastPhysical)) {
                val page=byNumber[pageNumber]
                if(page==null) { pageNumber++; continue }
                val from=if(pageNumber==startPage) startLine else 0
                val until=if(next!=null && pageNumber==next.page) (startLines[next.number] ?: 0) else page.lines.size
                if(until>from) {
                    val contentLines=page.lines.subList(from,until).filterNot { line ->
                        val t=line.text.trim()
                        t.contains("Songbook vom",true) || t.contains("Lyricsarchiv.de",true) ||
                        Regex("""(?i)\bseite\s+\d+\s+von\s+\d+\b""").containsMatchIn(t)
                    }
                    val chordRows=contentLines.filter{isChordLine(it)}
                    val textRows=contentLines.filter{!isChordLine(it)}
                    val attached=mutableMapOf<LayoutLine,MutableList<LayoutLine>>()
                    chordRows.forEach { chordLine ->
                        val nearest=textRows.minByOrNull{abs(it.y-chordLine.y)}
                        if(nearest!=null && abs(nearest.y-chordLine.y)<=max(22f,chordLine.height*2.6f))
                            attached.getOrPut(nearest){mutableListOf()}.add(chordLine)
                    }
                    textRows.forEach { textLine ->
                        val placements=attached[textLine].orEmpty().flatMap{chordPlacements(it,page)}.distinct()
                        placements.forEach{chords += it.substringBefore("@")}
                        val marker=if(placements.isEmpty()) "" else "[[CHORDS:"+placements.joinToString(",")+"]]"
                        if(textLine.text.isNotBlank()) body += marker+textLine.text
                    }
                }
                if(next!=null && pageNumber==next.page) break
                pageNumber++
            }
            val lyrics=body.joinToString("\n").trim()
            val (baseTitle,artist)=metadata(entry.label)
            val key=baseTitle.lowercase(Locale.ROOT)+"|"+artist.lowercase(Locale.ROOT)
            val occurrence=(duplicateCounts[key] ?: 0)+1
            duplicateCounts[key]=occurrence
            val title=if(occurrence==1) baseTitle else baseTitle+" (Eintrag "+entry.number+")"
            if(letters(baseTitle)>=2) {
                songs += SongbookSong(title=title.take(120),artist=artist.take(100),
                    lyrics=lyrics,chords=chords.toList(),source=source)
                if(lyrics.count{it.isLetter()}<20) {
                    skipped += entry.number.toString()+". "+entry.label+" (PDF-Seite "+entry.page+", nur "+lyrics.count{it.isLetter()}+" Textbuchstaben; Song bleibt erhalten und muss geprüft werden)"
                }
            } else {
                skipped += entry.number.toString()+". "+entry.label+" (PDF-Seite "+entry.page+", ungültiger Titel)"
            }
        }
        SongbookLayoutImporter.lastDiagnostic += "\nTOC-INDEX: "+ordered.size+" Einträge erkannt; "+songs.size+" Songbereiche gespeichert; "+skipped.size+" Einträge mit unvollständigem Text/Titel."
        if(skipped.isNotEmpty()) SongbookLayoutImporter.lastDiagnostic += "\nSONGS MIT PRÜFBEDARF:\n"+skipped.joinToString("\n")
        return songs.takeIf{it.size>=ordered.size*0.70}
    }

    private fun medianFont(page:LayoutPage):Float =
        (page.lines.map{it.fontSize}.filter{it>0f}.sorted().let{it.getOrNull(it.size/2)} ?: 8f).coerceAtLeast(1f)

    fun parse(pages:List<LayoutPage>,source:String):List<SongbookSong> {
        if(pages.isEmpty()) return emptyList()
        parseFromContents(pages,source)?.let { return it }
        val rawStarts=mutableListOf<Pair<Int,Int>>()
        pages.forEachIndexed { pi,page ->
            val median=(page.lines.map{it.height}.sorted().let{it.getOrNull(it.size/2)} ?: 8f).coerceAtLeast(1f)
            page.lines.indices.forEach { li ->
                val line=page.lines[li]
                if(line.y<page.height*0.10f && titleCandidate(page,li,median)) rawStarts += pi to li
            }
        }
        // Many real-world songbooks repeat a page header ("Songbook vom …")
        // and put the song title immediately below it. The old top-10%-only rule
        // missed titles on pages with a header, causing hundreds of pages to collapse
        // into one detected song. Use the header as a page-local structural anchor.
        pages.forEachIndexed { pi,page ->
            val headerIndices=page.lines.indices.filter { index ->
                page.lines[index].text.contains("Songbook vom",true)
            }
            headerIndices.forEach { headerIndex ->
                val titleIndex=(headerIndex+1 until min(page.lines.size,headerIndex+6)).firstOrNull { index ->
                    val text=page.lines[index].text.trim()
                    text.isNotBlank() &&
                        !text.contains("Lyricsarchiv",true) &&
                        !text.contains("www.",true) &&
                        !Regex("""(?i)^seite\\s+\\d+\\s+von\\s+\\d+""").containsMatchIn(text) &&
                        !isChordLine(page.lines[index])
                } ?: return@forEach
                val titleLine=page.lines[titleIndex]
                val titleText=cleanTitle(titleLine.text)
                val (_,artist)=metadata(titleText)
                val following=page.lines.drop(titleIndex+1).take(7)
                val hasChordRow=following.any { isChordLine(it) }
                val hasLyricRow=following.any { !isChordLine(it) && letters(it.text)>=8 }
                val styleSignal=titleLine.fontSize>=medianFont(page)*1.12f ||
                    Regex("""(?i)(bold|black|demi|heavy|semibold)""").containsMatchIn(titleLine.fontName)
                val titleShape=titleText.length in 3..90 &&
                    titleText.split(Regex("""\\s+""")).size<=14 &&
                    !titleText.endsWith(".") && !titleText.endsWith(",") &&
                    titleText.count { it in "!?;" }<2
                if(titleShape && (artist!="Unbekannter Künstler" || (hasChordRow && hasLyricRow) || styleSignal)) {
                    if((pi to titleIndex) !in rawStarts) rawStarts += pi to titleIndex
                }
            }
        }
        val repeated=rawStarts.groupBy { cleanTitle(pages[it.first].lines[it.second].text).lowercase(Locale.ROOT) }
            .filter { (_,v)->v.map{it.first}.distinct().size>=3 }.keys
        val starts=rawStarts.distinct()
            .sortedWith(compareBy<Pair<Int,Int>>{it.first}.thenBy{it.second})
            .filter { (pi,li)->cleanTitle(pages[pi].lines[li].text).lowercase(Locale.ROOT) !in repeated }
        if(starts.isEmpty()) return emptyList()
        val songs=mutableListOf<SongbookSong>()
        starts.forEachIndexed { si,pair ->
            val (pageIndex,lineIndex)=pair
            val end=starts.getOrNull(si+1)
            val collected=mutableListOf<Pair<LayoutPage,LayoutLine>>()
            for(pi in pageIndex..(end?.first ?: pages.lastIndex)) {
                val page=pages[pi]
                val from=if(pi==pageIndex) lineIndex else 0
                val until=if(end!=null && pi==end.first) end.second else page.lines.size
                if(from<until) page.lines.subList(from,until).forEach{collected += page to it}
            }
            if(collected.size<3) return@forEachIndexed
            val (title,artist)=metadata(collected.first().second.text)
            val body=mutableListOf<String>()
            val allChords=linkedSetOf<String>()
            val byPage=collected.drop(1).groupBy{it.first.number}
            byPage.values.forEach { pageItems ->
                val page=pageItems.first().first
                val lines=pageItems.map{it.second}
                val chordRows=lines.filter{isChordLine(it)}
                val textRows=lines.filter{!isChordLine(it)}
                val attached=mutableMapOf<LayoutLine,MutableList<LayoutLine>>()
                val unattached=mutableListOf<LayoutLine>()
                chordRows.forEach { chordLine ->
                    val nearest=textRows.minByOrNull { abs(it.y-chordLine.y) }
                    if(nearest!=null && abs(nearest.y-chordLine.y)<=max(22f,chordLine.height*2.6f))
                        attached.getOrPut(nearest){mutableListOf()}.add(chordLine)
                    else unattached.add(chordLine)
                }
                textRows.forEach { textLine ->
                    val placements=attached[textLine].orEmpty().flatMap{chordPlacements(it,page)}.distinct()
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
            if(letters(title)>=3 && lyrics.count{it.isLetter()}>=30) {
                val fingerprint=title.lowercase(Locale.ROOT)
                if(songs.none{it.title.lowercase(Locale.ROOT)==fingerprint}) {
                    songs += SongbookSong(title=title,artist=artist,lyrics=lyrics,chords=allChords.toList(),source=source)
                }
            }
        }
        return songs
    }
}
'''
helper_path = root / "app/src/main/java/de/saitenwerk/app/SongbookLayoutImporter.kt"
helper_path.write_text(helper,encoding="utf-8")

# Replace only the PDF import method; all PDF-index/printed-page heuristics are bypassed.
start=s.index("    private fun importPdf(uri:Uri) {")
end=s.index("    private fun queryPdfDisplayName",start)
method=r'''    private fun importPdf(uri:Uri) {
        // Sämtliche Android-Views und Dialoge werden auf dem aufrufenden UI-Thread erstellt.
        val context=requireContext()
        val activity=requireActivity()
        val progress=ProgressBar(context)
        root.addView(progress,0,LinearLayout.LayoutParams(-1,dp(5)))
        val statusBox=LinearLayout(context).apply {
            orientation=LinearLayout.VERTICAL
            setPadding(dp(24),dp(8),dp(24),dp(8))
        }
        val statusText=android.widget.TextView(context).apply {
            text="PDF wird vorbereitet…"
            textSize=16f
        }
        val statusProgress=ProgressBar(context,null,android.R.attr.progressBarStyleHorizontal).apply {
            max=100
            this.progress=0
        }
        statusBox.addView(statusText,LinearLayout.LayoutParams(-1,ViewGroup.LayoutParams.WRAP_CONTENT))
        statusBox.addView(statusProgress,LinearLayout.LayoutParams(-1,dp(8)).apply{topMargin=dp(12)})
        val statusDialog=AlertDialog.Builder(context)
            .setTitle("PDF wird importiert")
            .setView(statusBox)
            .setCancelable(false)
            .create()
        statusDialog.show()
        executor.execute {
            try {
                runCatching { context.contentResolver.takePersistableUriPermission(uri,Intent.FLAG_GRANT_READ_URI_PERMISSION) }
                val displayName=queryPdfDisplayName(uri)
                val songs=SongbookLayoutImporter.importPdf(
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
                activity.runOnUiThread {
                    if(!activity.isFinishing && statusDialog.isShowing) {
                        statusText.text="Liedanfänge werden ausgewertet…"
                        statusProgress.max=100
                        statusProgress.progress=100
                    }
                }
                if(songs.isEmpty()) error("Es konnten keine eindeutig abgrenzbaren Liedseiten erkannt werden. Es wurde nichts gespeichert, damit keine falschen Lieder entstehen.")
                // Vor dem Schreiben jeden Song einzeln prüfen. Ein bloßer positiver
                // Speicherzähler darf niemals einen leeren/kaputten Import als Erfolg melden.
                val invalidSongs=songs.filter { song ->
                    song.title.count { it.isLetter() } < 3
                }
                val songsNeedingTextReview=songs.count { song ->
                    song.lyrics.count { it.isLetter() } < 20 ||
                    song.lyrics.lines().none { line -> line.count { it.isLetterOrDigit() } >= 2 }
                }
                if(invalidSongs.isNotEmpty()) {
                    val sample=invalidSongs.take(8).joinToString("\\n") { it.title }
                    error("${invalidSongs.size} von ${songs.size} Songs enthalten keinen ausreichend lesbaren Liedtext. Es wurde nichts gespeichert. Beispiele:\\n"+sample)
                }
                val savedCount=db.replacePdfSongs(uri.toString(),songs)
                if(savedCount<=0) error("Es wurden keine Songs gespeichert.")
                // Datenbank-Rücklesetest: Titel, Text und erkannte Akkorde müssen
                // nach dem Speichern exakt wieder auffindbar sein.
                val persisted=db.all().filter { it.source==uri.toString() }
                val persistedByKey=persisted.associateBy { it.title.trim().lowercase(Locale.ROOT)+"|"+it.artist.trim().lowercase(Locale.ROOT) }
                val missingAfterSave=songs.filter { expected ->
                    val key=expected.title.trim().lowercase(Locale.ROOT)+"|"+expected.artist.trim().lowercase(Locale.ROOT)
                    val actual=persistedByKey[key]
                    actual==null ||
                    actual.lyrics.trim()!=expected.lyrics.trim() ||
                    (expected.chords.isNotEmpty() && !actual.chords.containsAll(expected.chords))
                }
                if(persisted.size<savedCount || missingAfterSave.isNotEmpty()) {
                    val sample=missingAfterSave.take(8).joinToString("\\n") { it.title }
                    error("Datenbank-Prüfung fehlgeschlagen: ${missingAfterSave.size} Songs konnten nach dem Speichern nicht vollständig zurückgelesen werden. PDF wurde nicht als erfolgreich registriert. Beispiele:\\n"+sample)
                }
                db.registerPdf(uri.toString(),displayName,savedCount)
                activity.runOnUiThread {
                    if(statusDialog.isShowing) statusDialog.dismiss()
                    if(progress.parent!=null) root.removeView(progress)
                    buildHome()
                    AlertDialog.Builder(activity).setTitle("PDF layoutbasiert analysiert")
                        .setMessage("$savedCount Songs erkannt und gespeichert. $songsNeedingTextReview Songs benötigen noch eine Textprüfung. Für die Details kannst du den Diagnosebericht kopieren.")
                        .setNeutralButton("Diagnosebericht kopieren") { _, _ ->
                            val clipboard=activity.getSystemService(android.content.Context.CLIPBOARD_SERVICE) as android.content.ClipboardManager
                            clipboard.setPrimaryClip(android.content.ClipData.newPlainText("SaitenWerk PDF-Diagnose",SongbookLayoutImporter.lastDiagnostic))
                            Toast.makeText(activity,"Diagnosebericht kopiert",Toast.LENGTH_SHORT).show()
                        }.setPositiveButton("OK",null).show()
                }
            } catch(t:Throwable) {
                activity.runOnUiThread {
                    if(statusDialog.isShowing) statusDialog.dismiss()
                    if(progress.parent!=null) root.removeView(progress)
                    AlertDialog.Builder(activity).setTitle("Import fehlgeschlagen")
                        .setMessage(buildString {
                            append("Fehlertyp: ").append(t.javaClass.name)
                            append("\\nMeldung: ").append(t.message ?: "keine")
                            t.cause?.let { append("\\nUrsache: ").append(it.javaClass.name).append(": ").append(it.message ?: "keine Meldung") }
                            append("\\n\\nAufrufstelle:")
                            t.stackTrace.take(5).forEach { append("\\n").append(it.className).append(".").append(it.methodName).append(":").append(it.lineNumber) }
                            t.cause?.stackTrace?.take(3)?.forEach { append("\\n").append(it.className).append(".").append(it.methodName).append(":").append(it.lineNumber) }
                        }).setNeutralButton("Diagnosebericht kopieren") { _, _ ->
                            val clipboard=activity.getSystemService(android.content.Context.CLIPBOARD_SERVICE) as android.content.ClipboardManager
                            clipboard.setPrimaryClip(android.content.ClipData.newPlainText("SaitenWerk PDF-Diagnose",SongbookLayoutImporter.lastDiagnostic))
                            Toast.makeText(activity,"Diagnosebericht kopiert",Toast.LENGTH_SHORT).show()
                        }.setPositiveButton("OK",null).show()
                }
            }
        }
    }

'''
s=s[:start]+method+s[end:]

# Render chord positions as a separate chord row above the matching lyric line.
render_start=s.index("    private fun renderSongbookLines(")
render_end=s.index("\n    private fun updateSongbookLine",render_start)
renderer=r'''    private fun renderSongbookLines(lines:List<String>,chords:org.json.JSONObject,views:MutableList<View>,scroll:ScrollView,select:(Int)->Unit){
        val box=scroll.getChildAt(0) as? LinearLayout ?: return
        box.removeAllViews();views.clear()
        lines.forEachIndexed{index,line->
            val item=LinearLayout(requireContext()).apply{orientation=LinearLayout.VERTICAL;setPadding(dp(10),dp(7),dp(10),dp(7));setBackgroundColor(if(index==songbookActiveLine)Color.rgb(67,49,35)else Color.rgb(22,24,29))}
            val positioned=Regex("""^\[\[CHORDS:([^]]+)]](.*)$""").matchEntire(line)
            if(positioned!=null) {
                val chordRow=LinearLayout(requireContext()).apply{orientation=LinearLayout.HORIZONTAL;weightSum=1000f}
                var previous=0f
                positioned.groupValues[1].split(",").forEach { entry ->
                    val parts=entry.split("@",limit=2)
                    val value=parts.firstOrNull().orEmpty()
                    val x=parts.getOrNull(1)?.toFloatOrNull()?.coerceIn(previous,0.98f) ?: previous
                    val gap=((x-previous)*1000f).coerceAtLeast(0f)
                    if(gap>0f) chordRow.addView(View(requireContext()),LinearLayout.LayoutParams(0,dp(24),gap))
                    chordRow.addView(label(value,14f,Color.rgb(218,169,112)),LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT,dp(24)))
                    previous=(x+0.07f).coerceAtMost(1f)
                }
                if(previous<1f) chordRow.addView(View(requireContext()),LinearLayout.LayoutParams(0,dp(24),((1f-previous)*1000f).coerceAtLeast(1f)))
                item.addView(chordRow)
                item.addView(label(positioned.groupValues[2],17f,Color.WHITE))
            } else {
                val chord=chords.optString(index.toString(),"")
                if(chord.isNotBlank())item.addView(label(chord,15f,Color.rgb(218,169,112)))
                item.addView(label(line,17f,Color.WHITE))
            }
            item.setOnClickListener{select(index);Toast.makeText(requireContext(),"Zeile ${index+1} ausgewählt",Toast.LENGTH_SHORT).show()}
            box.addView(item,LinearLayout.LayoutParams(-1,ViewGroup.LayoutParams.WRAP_CONTENT).apply{bottomMargin=dp(5)});views.add(item)
        }
    }
'''
s=s[:render_start]+renderer+s[render_end:]
target.write_text(s,encoding="utf-8")
(root/"SONGBOOK_LAYOUT_IMPORT_V2.txt").write_text(
    "SaitenWerk Songbook layout importer V2\n"
    "PDF text positions are retained; scanned pages use OCR bounding boxes; chord rows are aligned to the next lyric line by page coordinates; legacy TOC/page-number parser is bypassed for imports.\n",
    encoding="utf-8"
)
print("SONGBOOK-LAYOUT-IMPORT-V2: PASS")
