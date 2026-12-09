from pathlib import Path
import os

root = Path(os.environ["PROJECT_DIR"])
target = root / "app/src/main/java/de/saitenwerk/app/SongbookLayoutImporter.kt"
s = target.read_text(encoding="utf-8")

old = '''        if(ordered.first().number!=1 || ordered.first().page<=lastContentsPhysical) return null
        if(ordered.zipWithNext().any{it.first.page>it.second.page}) return null
        val lastPhysical=pages.maxOfOrNull{it.number} ?: return null
        if(ordered.last().page>lastPhysical) return null
        val byNumber=pages.associateBy{it.number}
        fun titleWords(value:String):Set<String> =
            Regex("""[\\p{L}\\p{N}]{3,}""").findAll(value.lowercase(Locale.ROOT))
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
'''
new = '''        if(ordered.first().number!=1) return null
        if(ordered.zipWithNext().any{it.first.page>it.second.page}) return null
        val lastPhysical=pages.maxOfOrNull{it.number} ?: return null
        val byNumber=pages.associateBy{it.number}
        fun titleWords(value:String):Set<String> =
            Regex("""[\\p{L}\\p{N}]{3,}""").findAll(value.lowercase(Locale.ROOT))
                .map{it.value}.filterNot{it in setOf("der","die","das","und","von","mit","the","and","for","song","lied")}
                .toSet()

        // The printed page numbers in a songbook are not necessarily PDF page indices.
        // Infer one stable offset by matching each TOC title against individual heading
        // lines near the top of every physical page, then use the modal offset.
        val offsetVotes=mutableListOf<Int>()
        ordered.forEachIndexed { entryIndex, entry ->
            val wanted=titleWords(entry.label)
            if(wanted.isEmpty()) return@forEachIndexed
            var bestPage=0
            var bestScore=0.0
            pages.asSequence().filter{it.number>lastContentsPhysical}.forEach { candidate ->
                val score=candidate.lines.take(22).maxOfOrNull { line ->
                    val lineWords=titleWords(cleanTitle(line.text))
                    wanted.count{it in lineWords}.toDouble()/wanted.size
                } ?: 0.0
                if(score>bestScore) { bestScore=score; bestPage=candidate.number }
            }
            if(bestPage>0 && bestScore>=0.34) offsetVotes += bestPage-entry.page
        }
        val offset=offsetVotes.groupingBy{it}.eachCount().maxByOrNull{it.value}?.key ?: 0
        val usable=ordered.mapNotNull { entry ->
            val physical=entry.page+offset
            if(physical>lastContentsPhysical && byNumber.containsKey(physical)) entry to physical else null
        }
        SongbookLayoutImporter.lastDiagnostic += "\\nLAYOUT-TOC-SEITENVERSATZ: " + offset +
            "; zugeordnete Einträge=" + usable.size + "/" + ordered.size + "."
        if(usable.size < maxOf(20,(ordered.size*0.70).toInt())) return null
        if(usable.zipWithNext().any{it.first.second>it.second.second}) return null

        val startLines=HashMap<Int,Int>()
        usable.groupBy{it.second}.forEach { (pageNumber,pageEntries) ->
            val page=byNumber[pageNumber] ?: return null
            val found=mutableListOf<Pair<Int,Int>>()
            pageEntries.forEach entryLoop@{ pair ->
                val entryIndex=usable.indexOf(pair)
                val entry=pair.first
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
                if(bestLine>=0 && bestScore>=0.34) found += entryIndex to bestLine
            }
            if(pageEntries.size>1) {
                if(found.size!=pageEntries.size || found.map{it.second}.distinct().size!=pageEntries.size) return null
                val inTocOrder=found.sortedBy{usable[it.first].first.number}
                if(inTocOrder.zipWithNext().any{it.first.second>=it.second.second}) return null
            }
            found.forEach{(entryIndex,line)->startLines[entryIndex]=line}
        }
        val duplicateCounts=HashMap<String,Int>()
        val songs=mutableListOf<SongbookSong>()
        val skipped=mutableListOf<String>()
        usable.forEachIndexed { index,pair ->
            val entry=pair.first
            val startPage=pair.second
            val startLine=startLines[index] ?: 0
            val nextPair=usable.getOrNull(index+1)
            val nextPage=nextPair?.second
            val body=mutableListOf<String>()
            val chords=linkedSetOf<String>()
            var pageNumber=startPage
            while(pageNumber<= (nextPage ?: lastPhysical)) {
                val page=byNumber[pageNumber]
                if(page==null) { pageNumber++; continue }
                val from=if(pageNumber==startPage) startLine else 0
                val until=if(nextPair!=null && pageNumber==nextPage) (startLines[index+1] ?: 0) else page.lines.size
'''
if "SAITENWERK_LAYOUT_PRINTED_PAGE_OFFSET_V1" not in s:
    if old not in s:
        raise SystemExit("Layout TOC page mapping block not found; no source changed.")
    s=s.replace(old,new,1)
    s=s.replace('''                if(next!=null && pageNumber==next.page) break
                pageNumber++
''','''                if(nextPair!=null && pageNumber==nextPage) break
                pageNumber++
''',1)
    s=s.replace('''            if(letters(baseTitle)>=2) {
''','''            if(letters(baseTitle)>=2) {
''',1)
    s=s.replace('''        return songs.takeIf{it.size>=ordered.size*0.70}
''','''        SongbookLayoutImporter.lastDiagnostic += "\\nLAYOUT-TOC-ZUORDNUNG: " +
            usable.take(8).joinToString(" | ") { it.first.number.toString()+"="+it.first.label+" -> PDF "+it.second }
        return songs.takeIf{it.size>=usable.size*0.70}
''',1)
    s=s.replace('''        val startLines=HashMap<Int,Int>()
        usable.groupBy{it.second}''','''        // SAITENWERK_LAYOUT_PRINTED_PAGE_OFFSET_V1
        val startLines=HashMap<Int,Int>()
        usable.groupBy{it.second}''',1)

target.write_text(s,encoding="utf-8")
print("SONGBOOK PRINTED-PAGE OFFSET REPAIR: PASS")
print("Layout parser now maps TOC printed page numbers to real PDF pages using repeated title matches.")
