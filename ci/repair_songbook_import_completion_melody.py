from pathlib import Path
import os
root=Path(os.environ['PROJECT_DIR'])
imp=root/'app/src/main/java/de/saitenwerk/app/SongbookLayoutImporter.kt'
ui=root/'app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt'
s=imp.read_text(encoding='utf-8')
if 'SAITENWERK_SINGLE_PASS_PDF_TEXT_V1' not in s:
    a=s.index('            val rawPageTexts=linkedMapOf<Int,String>()')
    b=s.index('            // SAITENWERK_RAW_TEXT_RESCUE_V1',a)
    new=r'''            // SAITENWERK_SINGLE_PASS_PDF_TEXT_V1: read the PDF text layer once.
            // Re-running PDFTextStripper.getText(document) for every page rescans a
            // large document hundreds of times and can appear frozen at its last page.
            val rawPageTexts=linkedMapOf<Int,String>()
            val timedOutOcrPages=mutableListOf<Int>()
            val pages=resolver.openInputStream(uri).use { input ->
                if(input==null) error("PDF-Datei konnte nicht gelesen werden.")
                PDDocument.load(input).use { document ->
                    val result=mutableListOf<LayoutPage>()
                    val totalPages=document.numberOfPages
                    progress("PDF-Textschicht wird vorbereitet…",0,totalPages)
                    val positionsByPage=linkedMapOf<Int,MutableList<TextPosition>>()
                    val rawByPage=linkedMapOf<Int,StringBuilder>()
                    var activePage=0
                    val stripper=object:PDFTextStripper() {
                        override fun startPage(page:com.tom_roush.pdfbox.pdmodel.PDPage) {
                            activePage++
                            super.startPage(page)
                        }
                        override fun writeString(text:String,textPositions:MutableList<TextPosition>) {
                            positionsByPage.getOrPut(activePage){mutableListOf()}.addAll(textPositions)
                            rawByPage.getOrPut(activePage){StringBuilder()}.append(text).append('\\n')
                            super.writeString(text,textPositions)
                        }
                    }
                    stripper.sortByPosition=true
                    stripper.startPage=1
                    stripper.endPage=totalPages
                    stripper.getText(document)
                    rawByPage.forEach { (page,text) -> rawPageTexts[page]=text.toString().trim() }
                    for(index in 0 until totalPages) {
                        val pageNumber=index+1
                        progress("Seite $pageNumber von $totalPages wird aufbereitet…",pageNumber-1,totalPages)
                        val page=document.getPage(index)
                        val pageWidth=page.mediaBox.width.coerceAtLeast(1f)
                        val pageHeight=page.mediaBox.height.coerceAtLeast(1f)
                        var tokens=(positionsByPage[pageNumber]?: emptyList()).mapNotNull { p ->
                            val value=p.unicode?.replace(Regex("\\s+"),"") ?: ""
                            if(value.isBlank()) null else LayoutToken(value,p.xDirAdj.coerceAtLeast(0f),p.yDirAdj.coerceAtLeast(0f),p.widthDirAdj.coerceAtLeast(0.1f),p.heightDirAdj.coerceAtLeast(1f),p.fontSizeInPt.coerceAtLeast(1f),p.font?.name.orEmpty())
                        }
                        val extractedChars=tokens.sumOf{it.text.length}
                        val extractedMeaningfulChars=tokens.sumOf { token -> token.text.count { it.isLetterOrDigit() } }
                        val badGlyphChars=tokens.sumOf { token -> token.text.count { ch -> ch=='\\uFFFD' || (ch.isISOControl() && !ch.isWhitespace()) || Character.getType(ch)==Character.PRIVATE_USE.toInt() || Character.getType(ch)==Character.UNASSIGNED.toInt() || Character.getType(ch)==Character.SURROGATE.toInt() } }
                        val meaningfulRatio=extractedMeaningfulChars.toFloat()/extractedChars.coerceAtLeast(1)
                        val needsOcr=extractedChars<80 || badGlyphChars>=max(20,(extractedChars*0.04f).toInt()) || (extractedChars>120 && meaningfulRatio<0.42f)
                        if(needsOcr) {
                            val ocrTokens=mutableListOf<LayoutToken>()
                            val bitmapPage=renderer.openPage(index)
                            try {
                                val bitmap=Bitmap.createBitmap(max(1,bitmapPage.width*2),max(1,bitmapPage.height*2),Bitmap.Config.ARGB_8888)
                                try {
                                    bitmapPage.render(bitmap,null,null,PdfRenderer.Page.RENDER_MODE_FOR_DISPLAY)
                                    val recognized=runCatching { Tasks.await(recognizer.process(InputImage.fromBitmap(bitmap,0)),15,java.util.concurrent.TimeUnit.SECONDS) }.getOrNull()
                                    if(recognized==null) timedOutOcrPages += pageNumber
                                    recognized?.textBlocks?.forEach { block -> block.lines.forEach { line -> line.elements.forEach elementLoop@{ element ->
                                        val bounds=element.boundingBox ?: return@elementLoop
                                        val scaleX=pageWidth/bitmap.width; val scaleY=pageHeight/bitmap.height
                                        ocrTokens += LayoutToken(element.text,bounds.left*scaleX,bounds.top*scaleY,bounds.width()*scaleX,bounds.height()*scaleY,(bounds.height()*scaleY).coerceAtLeast(1f),"OCR")
                                    } } }
                                } finally { bitmap.recycle() }
                            } finally { bitmapPage.close() }
                            val ocrMeaningfulChars=ocrTokens.sumOf { token -> token.text.count { it.isLetterOrDigit() } }
                            val ocrBadGlyphChars=ocrTokens.sumOf { token -> token.text.count { ch -> ch=='\\uFFFD' || (ch.isISOControl() && !ch.isWhitespace()) || Character.getType(ch)==Character.PRIVATE_USE.toInt() || Character.getType(ch)==Character.UNASSIGNED.toInt() || Character.getType(ch)==Character.SURROGATE.toInt() } }
                            val ocrRescuesShortText=extractedMeaningfulChars<20 && ocrMeaningfulChars>=20
                            if((ocrMeaningfulChars>max(20,extractedMeaningfulChars) || ocrRescuesShortText) && ocrBadGlyphChars<max(3,ocrMeaningfulChars/10)) tokens=ocrTokens
                        }
                        result += LayoutPage(pageNumber,pageWidth,pageHeight,groupLines(tokens))
                        progress("Seite $pageNumber von $totalPages abgeschlossen…",pageNumber,totalPages)
                    }
                    result
                }
            }
'''
    s=s[:a]+new+s[b:]
    imp.write_text(s,encoding='utf-8')
s=imp.read_text(encoding='utf-8')
if 'SAITENWERK_IMPORT_PHASE_DIAGNOSTICS_V1' not in s:
    s=s.replace('''            val layoutSongs=SongbookLayoutParser.parse(pages,source)
            val fallbackSongs=runCatching { SongbookParser.parse(rawTextWithPageMarkers,source) }.getOrDefault(emptyList())
''','''            progress("Liedanfänge werden ausgewertet und Songs getrennt…",pages.size,pages.size)
            val layoutSongs=SongbookLayoutParser.parse(pages,source)
            progress("Liedtexte und Akkorde werden abgeglichen…",0,1)
            val fallbackSongs=runCatching { SongbookParser.parse(rawTextWithPageMarkers,source) }.getOrDefault(emptyList())
            // SAITENWERK_IMPORT_PHASE_DIAGNOSTICS_V1
''',1)
if 'SAITENWERK_OCR_TIMEOUT_DIAGNOSTICS_V1' not in s:
    s=s.replace('''                appendLine("Fallback-Songs insgesamt: " + fallbackSongs.size)
''','''                appendLine("Fallback-Songs insgesamt: " + fallbackSongs.size)
                appendLine("OCR-Zeitüberschreitungen (15 s, Textschicht bleibt erhalten): " + timedOutOcrPages.size)
                if(timedOutOcrPages.isNotEmpty()) appendLine("OCR-Seiten ohne Ergebnis: " + timedOutOcrPages.joinToString(", "))
                // SAITENWERK_OCR_TIMEOUT_DIAGNOSTICS_V1
''',1)
imp.write_text(s,encoding='utf-8')
s=ui.read_text(encoding='utf-8')
if 'SAITENWERK_PERSIST_ALL_IMPORTED_MELODIES_V1' not in s:
    anchor='                db.registerPdf(uri.toString(),displayName,savedCount)\n'
    if anchor not in s: raise SystemExit('Patchanker fehlt: db.registerPdf')
    insert='''                // SAITENWERK_PERSIST_ALL_IMPORTED_MELODIES_V1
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
'''
    s=s.replace(anchor,insert+anchor,1)
    old='.setMessage("$savedCount Songs erkannt und gespeichert. $songsNeedingTextReview Songs benötigen noch eine Textprüfung. Für die Details kannst du den Diagnosebericht kopieren.")'
    new='.setMessage("$savedCount Songs erkannt und gespeichert. $generatedMelodyCount Gitarrenmelodien wurden offline neu komponiert und gespeichert. $songsNeedingTextReview Songs benötigen noch eine Textprüfung. Für Details kannst du den Diagnosebericht kopieren.")'
    if old not in s: raise SystemExit('Patchanker fehlt: Import-Ergebnisdialog')
    s=s.replace(old,new,1)
    ui.write_text(s,encoding='utf-8')
print('PDF SINGLE-PASS IMPORT + BOUNDED OCR + IMPORT-TIME MELODIES: PASS')
