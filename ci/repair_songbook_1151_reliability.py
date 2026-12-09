from pathlib import Path
import os

root = Path(os.environ["PROJECT_DIR"])
ui_path = root / "app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
imp_path = root / "app/src/main/java/de/saitenwerk/app/SongbookLayoutImporter.kt"
ui = ui_path.read_text(encoding="utf-8")
imp = imp_path.read_text(encoding="utf-8")

# 1) Self-heal the built-in catalog and protect it from PDF overwrites/deletion.
old_seed = '''    private fun seedPublicDomainSongsIfEmpty() {
        PublicDomainSongCatalog.songs.forEach { song ->
            val exists = db.rawQuery(
                "SELECT 1 FROM songs WHERE lower(title)=lower(?) AND lower(artist)=lower(?) LIMIT 1",
                arrayOf(song.title, song.artist)
            ).use { it.moveToFirst() }
            if (!exists) upsert(SongbookSong(title=song.title, artist=song.artist,
                lyrics=song.lyrics, chords=song.chords, source="builtin:public-domain",
                youtubeId=song.youtubeId, youtubeConfidence=song.confidence))
        }
    }
'''
new_seed = '''    // SAITENWERK_PUBLIC_DOMAIN_SELF_HEAL_V1
    private fun seedPublicDomainSongsIfEmpty() {
        // Reconcile on every database open: older builds could overwrite a built-in
        // record with an imported PDF row, leaving the public-domain tab empty.
        db.beginTransaction()
        try {
            PublicDomainSongCatalog.songs.forEach { song ->
                val existing = db.rawQuery(
                    "SELECT id,youtube_id,youtube_confidence FROM songs WHERE lower(title)=lower(?) AND lower(artist)=lower(?) LIMIT 1",
                    arrayOf(song.title, song.artist)
                ).use { cursor ->
                    if (cursor.moveToFirst()) Triple(cursor.getLong(0), if (cursor.isNull(1)) null else cursor.getString(1), cursor.getInt(2)) else null
                }
                val values = android.content.ContentValues().apply {
                    put("title", song.title); put("artist", song.artist); put("lyrics", song.lyrics)
                    put("chords", JSONArray(song.chords).toString()); put("source", "builtin:public-domain")
                    put("youtube_id", existing?.second ?: song.youtubeId)
                    put("youtube_confidence", if (existing != null && existing.third > 0) existing.third else song.confidence)
                }
                if (existing == null) db.insertOrThrow("songs", null, values)
                else db.update("songs", values, "id=?", arrayOf(existing.first.toString()))
            }
            db.setTransactionSuccessful()
        } finally { db.endTransaction() }
    }
'''
if "SAITENWERK_PUBLIC_DOMAIN_SELF_HEAL_V1" not in ui:
    if old_seed not in ui: raise SystemExit("public-domain seed anchor missing")
    ui = ui.replace(old_seed, new_seed, 1)

old_delete = '''                    "id=? AND NOT EXISTS (SELECT 1 FROM song_pdf_sources WHERE song_id=?)",
'''
new_delete = '''                    "id=? AND source <> 'builtin:public-domain' AND NOT EXISTS (SELECT 1 FROM song_pdf_sources WHERE song_id=?)",
'''
if "source <> 'builtin:public-domain'" not in ui:
    if old_delete not in ui: raise SystemExit("PDF remove protection anchor missing")
    ui = ui.replace(old_delete, new_delete, 1)

old_upsert = '''        val existing = db.rawQuery("SELECT id FROM songs WHERE lower(title)=lower(?) AND lower(artist)=lower(?)",
            arrayOf(song.title, song.artist))
        val id = if (existing.moveToFirst()) {
            val value = existing.getLong(0); existing.close()
            db.update("songs", cv, "id=?", arrayOf(value.toString())); value
        } else {
            existing.close(); db.insertOrThrow("songs", null, cv)
        }
        db.execSQL("INSERT OR IGNORE INTO song_pdf_sources(song_id,pdf_uri) VALUES(?,?)", arrayOf(id, song.source))
        return id
'''
new_upsert = '''        val existing = db.rawQuery("SELECT id,source FROM songs WHERE lower(title)=lower(?) AND lower(artist)=lower(?) LIMIT 1",
            arrayOf(song.title, song.artist))
        val found = existing.use { cursor -> if (cursor.moveToFirst()) cursor.getLong(0) to cursor.getString(1) else null }
        val id = if (found != null) {
            // A PDF with a matching title must never replace canonical public-domain text/chords.
            if (found.second != "builtin:public-domain" || song.source == "builtin:public-domain") {
                db.update("songs", cv, "id=?", arrayOf(found.first.toString()))
            }
            found.first
        } else db.insertOrThrow("songs", null, cv)
        if (song.source != "builtin:public-domain") {
            db.execSQL("INSERT OR IGNORE INTO song_pdf_sources(song_id,pdf_uri) VALUES(?,?)", arrayOf(id, song.source))
        }
        return id
'''
if "A PDF with a matching title must never replace canonical public-domain" not in ui:
    if old_upsert not in ui: raise SystemExit("upsert anchor missing")
    ui = ui.replace(old_upsert, new_upsert, 1)

old_delete_song = '''            val removed=db.delete("songs","id=?",arrayOf(id.toString()))
'''
new_delete_song = '''            val removed=db.delete("songs","id=? AND source <> 'builtin:public-domain'",arrayOf(id.toString()))
'''
if new_delete_song not in ui:
    if old_delete_song not in ui: raise SystemExit("deleteSong anchor missing")
    ui = ui.replace(old_delete_song, new_delete_song, 1)

# 2) The lyric view explicitly owns vertical drags and refuses parent interception.
old_scroll = '''        val scroll = ScrollView(requireContext()).apply {
            isFillViewport = true
            isNestedScrollingEnabled = true
            isVerticalScrollBarEnabled = true
            overScrollMode = View.OVER_SCROLL_IF_CONTENT_SCROLLS
            descendantFocusability = ViewGroup.FOCUS_AFTER_DESCENDANTS
            setOnTouchListener { view, event ->
                when (event.actionMasked) {
                    android.view.MotionEvent.ACTION_DOWN,
                    android.view.MotionEvent.ACTION_MOVE ->
                        view.parent?.requestDisallowInterceptTouchEvent(true)
                    android.view.MotionEvent.ACTION_UP,
                    android.view.MotionEvent.ACTION_CANCEL ->
                        view.parent?.requestDisallowInterceptTouchEvent(false)
                }
                false
            }
        }
        // SAITENWERK_SONGBOOK_SCROLL_GESTURE_V1
'''
new_scroll = '''        val scroll = object : ScrollView(requireContext()) {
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
if "SAITENWERK_SONGBOOK_SCROLL_GESTURE_V2" not in ui:
    if old_scroll not in ui: raise SystemExit("scroll view anchor missing")
    ui = ui.replace(old_scroll, new_scroll, 1)

# 3) Report progress during the expensive TOC/title split stage.
old_import_call = '''            val layoutSongs=SongbookLayoutParser.parse(pages,source)
'''
new_import_call = '''            val layoutSongs=SongbookLayoutParser.parse(pages,source) { message,current,total ->
                progress(message,current,total)
            }
'''
if "SongbookLayoutParser.parse(pages,source) { message,current,total ->" not in imp:
    if old_import_call not in imp: raise SystemExit("layout parse call anchor missing")
    imp = imp.replace(old_import_call, new_import_call, 1)

old_sig = '''    private fun parseFromContents(pages:List<LayoutPage>,source:String):List<SongbookSong>? {
'''
new_sig = '''    private fun parseFromContents(pages:List<LayoutPage>,source:String,progress:(String,Int,Int)->Unit):List<SongbookSong>? {
'''
if new_sig not in imp:
    if old_sig not in imp: raise SystemExit("parseFromContents signature anchor missing")
    imp = imp.replace(old_sig, new_sig, 1)

old_offset = '''        // The printed page numbers in a songbook are not necessarily PDF page indices.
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
'''
new_offset = '''        // Pre-index title words once. The previous nested scan tokenized every heading
        // line again for every TOC entry (hundreds of songs x hundreds of pages), which
        // blocked the import UI for minutes on large songbooks.
        val headingWordsByPage = HashMap<Int,List<Set<String>>>()
        val pagesByTitleWord = HashMap<String,MutableSet<Int>>()
        val searchablePages = pages.filter { it.number > lastContentsPhysical }
        searchablePages.forEach { page ->
            val headings = page.lines.take(22).map { titleWords(cleanTitle(it.text)) }
            headingWordsByPage[page.number] = headings
            headings.flatten().distinct().forEach { word -> pagesByTitleWord.getOrPut(word) { linkedSetOf() }.add(page.number) }
        }
        val offsetVotes=mutableListOf<Int>()
        ordered.forEachIndexed { entryIndex, entry ->
            if (entryIndex % 5 == 0 || entryIndex == ordered.lastIndex) {
                progress("Liedanfänge werden ausgewertet: Titel " + (entryIndex+1) + " von " + ordered.size,
                    entryIndex+1, ordered.size.coerceAtLeast(1))
            }
            val wanted=titleWords(entry.label)
            if(wanted.isEmpty()) return@forEachIndexed
            val candidatePages = linkedSetOf<Int>()
            wanted.forEach { word -> pagesByTitleWord[word]?.let { candidatePages.addAll(it) } }
            var bestPage=0
            var bestScore=0.0
            candidatePages.forEach { physicalPage ->
                val score=headingWordsByPage[physicalPage].orEmpty().maxOfOrNull { lineWords ->
                    wanted.count { it in lineWords }.toDouble()/wanted.size
                } ?: 0.0
                if(score>bestScore) { bestScore=score; bestPage=physicalPage }
            }
            if(bestPage>0 && bestScore>=0.34) offsetVotes += bestPage-entry.page
        }
'''
if "Pre-index title words once" not in imp:
    if old_offset not in imp: raise SystemExit("offset scan anchor missing")
    imp = imp.replace(old_offset, new_offset, 1)

old_startlines = '''        val startLines=HashMap<Int,Int>()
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
'''
new_startlines = '''        val startLines=HashMap<Int,Int>()
        val usableIndexByNumber = usable.mapIndexed { index, pair -> pair.first.number to index }.toMap()
        usable.groupBy{it.second}.forEach { (pageNumber,pageEntries) ->
            val page=byNumber[pageNumber] ?: return null
            val found=mutableListOf<Pair<Int,Int>>()
            pageEntries.forEach entryLoop@{ pair ->
                val entryIndex=usableIndexByNumber[pair.first.number] ?: return@entryLoop
                val entry=pair.first
                val wanted=titleWords(entry.label)
                if(wanted.isEmpty()) return@entryLoop
                var bestLine=-1
                var bestScore=0.0
                val indexedLines = headingWordsByPage[pageNumber].orEmpty()
                page.lines.forEachIndexed { lineIndex,line ->
                    val text=cleanTitle(line.text)
                    if(text.length !in 2..160 || letters(text)<2) return@forEachIndexed
                    val lineWords = if (lineIndex < indexedLines.size) indexedLines[lineIndex] else titleWords(text)
                    val score=wanted.count{it in lineWords}.toDouble()/wanted.size
                    if(score>bestScore) { bestScore=score;bestLine=lineIndex }
                }
                if(bestLine>=0 && bestScore>=0.34) found += entryIndex to bestLine
            }
'''
if "usableIndexByNumber" not in imp:
    if old_startlines not in imp: raise SystemExit("start line anchor missing")
    imp = imp.replace(old_startlines, new_startlines, 1)

old_body = '''        usable.forEachIndexed { index,pair ->
            val entry=pair.first
'''
new_body = '''        usable.forEachIndexed { index,pair ->
            if (index % 5 == 0 || index == usable.lastIndex) {
                progress("Songtexte und Akkorde werden extrahiert: Song " + (index+1) + " von " + usable.size,
                    index+1, usable.size.coerceAtLeast(1))
            }
            val entry=pair.first
'''
if "Songtexte und Akkorde werden extrahiert: Song" not in imp:
    if old_body not in imp: raise SystemExit("body progress anchor missing")
    imp = imp.replace(old_body, new_body, 1)

old_parse_sig = '''    fun parse(pages:List<LayoutPage>,source:String):List<SongbookSong> {
        if(pages.isEmpty()) return emptyList()
        parseFromContents(pages,source)?.let { return it }
'''
new_parse_sig = '''    fun parse(pages:List<LayoutPage>,source:String,progress:(String,Int,Int)->Unit = {_,_,_->}):List<SongbookSong> {
        if(pages.isEmpty()) return emptyList()
        progress("Inhaltsverzeichnis und Liedanfänge werden vorbereitet…",0,pages.size.coerceAtLeast(1))
        parseFromContents(pages,source,progress)?.let { return it }
'''
if "parseFromContents(pages,source,progress)" not in imp:
    if old_parse_sig not in imp: raise SystemExit("layout parse signature anchor missing")
    imp = imp.replace(old_parse_sig, new_parse_sig, 1)

old_fallback_loop = '''        pages.forEachIndexed { pi,page ->
            val median=(page.lines.map{it.height}.sorted().let{it.getOrNull(it.size/2)} ?: 8f).coerceAtLeast(1f)
'''
new_fallback_loop = '''        pages.forEachIndexed { pi,page ->
            if (pi % 10 == 0 || pi == pages.lastIndex) progress("Alternative Liedanfänge: PDF-Seite " + (pi+1) + " von " + pages.size,pi+1,pages.size.coerceAtLeast(1))
            val median=(page.lines.map{it.height}.sorted().let{it.getOrNull(it.size/2)} ?: 8f).coerceAtLeast(1f)
'''
if "Alternative Liedanfänge: PDF-Seite" not in imp:
    if old_fallback_loop not in imp: raise SystemExit("fallback progress anchor missing")
    imp = imp.replace(old_fallback_loop, new_fallback_loop, 1)

ui_path.write_text(ui, encoding="utf-8")
imp_path.write_text(imp, encoding="utf-8")
print("Songbook 1151 repair applied: indexed TOC matching, live phase progress, scroll gesture ownership, self-healing protected public-domain catalog.")
