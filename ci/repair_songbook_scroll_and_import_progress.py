from pathlib import Path
import os

root = Path(os.environ["PROJECT_DIR"])
ui = root / "app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
imp = root / "app/src/main/java/de/saitenwerk/app/SongbookLayoutImporter.kt"
main = ui.read_text(encoding="utf-8")
parser = imp.read_text(encoding="utf-8")

# Give the fragment and its lyric viewport an explicit, full-height layout.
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

# Make the slow title-to-page reconciliation report real progress instead of
# remaining indefinitely at the misleading 0/1 status.
old_parse = '''    fun parse(text: String, source: String): List<SongbookSong> {
        val normalized = text.replace("\\r\\n", "\\n").replace('\\r', '\\n').filter { it.code != 0 }.trim()
        if (normalized.isBlank()) return emptyList()
        val pages = splitPages(normalized)
        val indexed = parseFromContents(pages, source)
        if (indexed.isNotEmpty()) return indexed
        return parseHeuristically(normalized, source)
    }
'''
new_parse = '''    fun parse(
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
if "SAITENWERK_PARSER_PROGRESS_V1" not in parser:
    if old_parse not in parser:
        raise SystemExit("SongbookParser.parse anchor missing")
    parser = parser.replace(old_parse, new_parse, 1)
    parser = parser.replace(
        "    private fun parseFromContents(pages: Map<Int, String>, source: String): List<SongbookSong> {",
        "    private fun parseFromContents(pages: Map<Int, String>, source: String, progress: (String, Int, Int) -> Unit): List<SongbookSong> {",
        1
    )
    parser = parser.replace(
        "    private fun parseHeuristically(text: String, source: String): List<SongbookSong> {",
        "    private fun parseHeuristically(text: String, source: String, progress: (String, Int, Int) -> Unit): List<SongbookSong> {",
        1
    )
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
        // Cache page tokens once. Re-tokenizing every page for every TOC entry
        // made large songbooks look frozen during the reconciliation phase.
        val pageWordsCache = pages.mapValues { (_, pageText) -> words(pageText.take(1800)) }

        // Printed page numbers frequently differ from physical PDF page indices.
'''
    if old_words not in parser:
        raise SystemExit("Songbook parser words/cache insertion anchor missing")
    parser = parser.replace(old_words, new_words, 1)
    parser = parser.replace(
        '''        for (entry in ordered) {
            val titleWords = words(entry.label)
''',
        '''        for ((entryIndex, entry) in ordered.withIndex()) {
            if (entryIndex % 5 == 0 || entryIndex == ordered.lastIndex) {
                progress("Liedtexte und Akkorde werden abgeglichen: Titel " + (entryIndex + 1) + " von " + ordered.size,
                    entryIndex + 1, ordered.size.coerceAtLeast(1))
            }
            val titleWords = words(entry.label)
''',
        1
    )
    parser = parser.replace(
        "                val pageWords = words(pageText.take(1800))",
        "                val pageWords = pageWordsCache[physicalPage].orEmpty()",
        1
    )
    parser = parser.replace(
        '''        usable.forEachIndexed { index, pair ->
            val entry = pair.first
''',
        '''        usable.forEachIndexed { index, pair ->
            if (index % 5 == 0 || index == usable.lastIndex) {
                progress("Songtexte und Akkorde werden zusammengeführt: Song " + (index + 1) + " von " + usable.size,
                    index + 1, usable.size.coerceAtLeast(1))
            }
            val entry = pair.first
''',
        1
    )
    parser = parser.replace(
        '''        pages.toSortedMap().values.forEach { page ->
            val lines = page.lines()
''',
        '''        pages.toSortedMap().values.forEachIndexed { pageIndex, page ->
            if (pageIndex % 5 == 0 || pageIndex == pages.size - 1) {
                progress("Alternative Songtrennung: PDF-Seite " + (pageIndex + 1) + " von " + pages.size,
                    pageIndex + 1, pages.size.coerceAtLeast(1))
            }
            val lines = page.lines()
''',
        1
    )
    parser = parser.replace("    // SAITENWERK_PARSER_PROGRESS_V1", "    // SAITENWERK_PARSER_PROGRESS_V1", 1) if "    // SAITENWERK_PARSER_PROGRESS_V1" in parser else parser
    parser = parser.replace(
        "    fun parse(\n        text: String,",
        "    // SAITENWERK_PARSER_PROGRESS_V1\n    fun parse(\n        text: String,",
        1
    )

# Wire the importer progress callback into the reconciliation parser.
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
if "SAITENWERK_IMPORT_RECONCILIATION_PROGRESS_V1" not in parser:
    if old_call not in parser:
        raise SystemExit("PDF importer reconciliation call anchor missing")
    parser = parser.replace(old_call, new_call + "            // SAITENWERK_IMPORT_RECONCILIATION_PROGRESS_V1\n", 1)

ui.write_text(main, encoding="utf-8")
imp.write_text(parser, encoding="utf-8")
print("SONGBOOK SCROLL + PDF RECONCILIATION REPAIR: PASS")
print("Full-height lyric viewport, nested scroll gesture handoff, cached TOC page words and per-title/song progress integrated.")
