from pathlib import Path
import os

root = Path(os.environ["PROJECT_DIR"])
ui = root / "app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
imp = root / "app/src/main/java/de/saitenwerk/app/SongbookLayoutImporter.kt"
main = ui.read_text(encoding="utf-8")
importer = imp.read_text(encoding="utf-8")

old_root = '''            setPadding(dp(18),dp(12),dp(18),dp(24))
            setBackgroundColor(Color.rgb(7,19,30))
'''
new_root = '''            setPadding(dp(18),dp(12),dp(18),dp(24))
            setBackgroundColor(Color.rgb(7,19,30))
            layoutParams = ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT)
'''
if "SAITENWERK_SONGBOOK_FULL_HEIGHT_V1" not in main:
    if old_root not in main:
        raise SystemExit("Songbook root layout anchor missing")
    main = main.replace(old_root, new_root + "            // SAITENWERK_SONGBOOK_FULL_HEIGHT_V1\n", 1)

old_scroll = '        val scroll = ScrollView(requireContext())\n'
new_scroll = '''        val scroll = ScrollView(requireContext()).apply {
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
'''
if "SAITENWERK_SONGBOOK_SCROLL_GESTURE_V1" not in main:
    if old_scroll not in main:
        raise SystemExit("Songbook lyric ScrollView anchor missing")
    main = main.replace(old_scroll, new_scroll + "        // SAITENWERK_SONGBOOK_SCROLL_GESTURE_V1\n", 1)

# SongbookParser is in IntelligentSongbook.kt, not the PDF importer.
old_parse = '''    fun parse(text: String, source: String): List<SongbookSong> {
        val normalized = text.replace("\\r\\n", "\\n").replace('\\r', '\\n').filter { it.code != 0 }.trim()
        if (normalized.isBlank()) return emptyList()
        val pages = splitPages(normalized)
        val indexed = parseFromContents(pages, source)
        if (indexed.isNotEmpty()) return indexed
        return parseHeuristically(normalized, source)
    }
'''
new_parse = '''    // SAITENWERK_PARSER_PROGRESS_V1
    fun parse(
        text: String,
        source: String,
        progress: (String, Int, Int) -> Unit = { _, _, _ -> }
    ): List<SongbookSong> {
        val normalized = text.replace("\\r\\n", "\\n").replace('\\r', '\\n').filter { it.code != 0 }.trim()
        if (normalized.isBlank()) return emptyList()
        val pages = splitPages(normalized)
        val indexed = parseFromContents(pages, source, progress)
        if (indexed.isNotEmpty()) return indexed
        progress("Alternative Songtrennung wird vorbereitet…", 0, pages.size.coerceAtLeast(1))
        return parseHeuristically(normalized, source, progress)
    }
'''
if "SAITENWERK_PARSER_PROGRESS_V1" not in main:
    if old_parse not in main:
        raise SystemExit("SongbookParser.parse anchor missing")
    main = main.replace(old_parse, new_parse, 1)
    old_from = "    private fun parseFromContents(pages: Map<Int, String>, source: String): List<SongbookSong> {"
    new_from = "    private fun parseFromContents(pages: Map<Int, String>, source: String, progress: (String, Int, Int) -> Unit): List<SongbookSong> {"
    old_heur = "    private fun parseHeuristically(text: String, source: String): List<SongbookSong> {"
    new_heur = "    private fun parseHeuristically(text: String, source: String, progress: (String, Int, Int) -> Unit): List<SongbookSong> {"
    if old_from not in main or old_heur not in main:
        raise SystemExit("Songbook parser helper signature anchor missing")
    main = main.replace(old_from, new_from, 1).replace(old_heur, new_heur, 1)
    old_words = '''        fun words(value: String): Set<String> =
            Regex("""[\\p{L}\\p{N}]{3,}""").findAll(value.lowercase(Locale.ROOT))
                .map { it.value }.filterNot { it in setOf("der","die","das","und","von","mit","the","and","for","song","lied") }
                .toSet()

        // Printed page numbers frequently differ from physical PDF page indices.
'''
    new_words = '''        fun words(value: String): Set<String> =
            Regex("""[\\p{L}\\p{N}]{3,}""").findAll(value.lowercase(Locale.ROOT))
                .map { it.value }.filterNot { it in setOf("der","die","das","und","von","mit","the","and","for","song","lied") }
                .toSet()
        // Cache page tokens once instead of re-tokenizing every page for every TOC entry.
        val pageWordsCache = pages.mapValues { (_, pageText) -> words(pageText.take(1800)) }

        // Printed page numbers frequently differ from physical PDF page indices.
'''
    if old_words not in main:
        raise SystemExit("Songbook parser words/cache insertion anchor missing")
    main = main.replace(old_words, new_words, 1)
    old_loop = '''        for (entry in ordered) {
            val titleWords = words(entry.label)
'''
    new_loop = '''        for ((entryIndex, entry) in ordered.withIndex()) {
            if (entryIndex % 5 == 0 || entryIndex == ordered.lastIndex) {
                progress("Liedtexte und Akkorde werden abgeglichen: Titel " + (entryIndex + 1) + " von " + ordered.size,
                    entryIndex + 1, ordered.size.coerceAtLeast(1))
            }
            val titleWords = words(entry.label)
'''
    if old_loop not in main:
        raise SystemExit("Songbook TOC progress loop anchor missing")
    main = main.replace(old_loop, new_loop, 1)
    main = main.replace("                val pageWords = words(pageText.take(1800))",
                        "                val pageWords = pageWordsCache[physicalPage].orEmpty()", 1)
    old_merge = '''        usable.forEachIndexed { index, pair ->
            val entry = pair.first
'''
    new_merge = '''        usable.forEachIndexed { index, pair ->
            if (index % 5 == 0 || index == usable.lastIndex) {
                progress("Songtexte und Akkorde werden zusammengeführt: Song " + (index + 1) + " von " + usable.size,
                    index + 1, usable.size.coerceAtLeast(1))
            }
            val entry = pair.first
'''
    if old_merge not in main:
        raise SystemExit("Songbook merge progress anchor missing")
    main = main.replace(old_merge, new_merge, 1)
    old_heur_loop = '''        pages.toSortedMap().values.forEach { page ->
            val lines = page.lines()
'''
    new_heur_loop = '''        pages.toSortedMap().values.forEachIndexed { pageIndex, page ->
            if (pageIndex % 5 == 0 || pageIndex == pages.size - 1) {
                progress("Alternative Songtrennung: PDF-Seite " + (pageIndex + 1) + " von " + pages.size,
                    pageIndex + 1, pages.size.coerceAtLeast(1))
            }
            val lines = page.lines()
'''
    if old_heur_loop not in main:
        raise SystemExit("Songbook heuristic progress anchor missing")
    main = main.replace(old_heur_loop, new_heur_loop, 1)

old_call = '''            progress("Liedtexte und Akkorde werden abgeglichen…",0,1)
            val fallbackSongs=runCatching { SongbookParser.parse(rawTextWithPageMarkers,source) }.getOrDefault(emptyList())
'''
new_call = '''            progress("Liedtexte und Akkorde werden abgeglichen…",0,pages.size.coerceAtLeast(1))
            val fallbackSongs=runCatching {
                SongbookParser.parse(rawTextWithPageMarkers,source) { message,current,total ->
                    progress(message,current,total)
                }
            }.getOrDefault(emptyList())
'''
if "SAITENWERK_IMPORT_RECONCILIATION_PROGRESS_V1" not in importer:
    if old_call not in importer:
        raise SystemExit("PDF importer reconciliation call anchor missing")
    importer = importer.replace(old_call, new_call + "            // SAITENWERK_IMPORT_RECONCILIATION_PROGRESS_V1\n", 1)

ui.write_text(main, encoding="utf-8")
imp.write_text(importer, encoding="utf-8")
print("SONGBOOK SCROLL + PDF RECONCILIATION REPAIR: PASS")
print("Full-height lyric viewport, nested scroll gesture handoff, cached TOC page words and per-title/song progress integrated.")
