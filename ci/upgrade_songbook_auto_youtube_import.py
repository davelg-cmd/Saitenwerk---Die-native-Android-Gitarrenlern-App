#!/usr/bin/env python3
"""Automatically link imported Songbook songs to the best matching YouTube video."""
from pathlib import Path
import os

root = Path(os.environ["PROJECT_DIR"])
path = root / "app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
s = path.read_text(encoding="utf-8")

# Earlier CI steps may already have refined the importer. Locate the complete
# function by Kotlin method boundaries instead of relying on one exact template.
old_start = s.find("    private fun importPdf(uri:Uri)")
if old_start < 0:
    raise SystemExit("FEHLER: importPdf(uri:Uri) nicht gefunden.")
old_end = s.find("\n    private fun ", old_start + len("    private fun importPdf(uri:Uri)"))
if old_end < 0:
    raise SystemExit("FEHLER: Ende des PDF-Importblocks nicht gefunden.")

new_import = '''    private fun importPdf(uri:Uri) {
        val progressCard=card()
        val progressStatus=label("PDF wird vorbereitet …",14f,Color.WHITE)
        val progress=ProgressBar(requireContext(),null,android.R.attr.progressBarStyleHorizontal).apply {
            max=100
            progress=0
        }
        progressCard.addView(progressStatus)
        progressCard.addView(progress,LinearLayout.LayoutParams(-1,dp(8)).apply {
            topMargin=dp(8)
        })
        root.addView(progressCard,0)
        executor.execute {
            try {
                requireContext().contentResolver.openInputStream(uri).use { input ->
                    if(input==null) error("PDF konnte nicht geöffnet werden.")
                    PDFBoxResourceLoader.init(requireContext().applicationContext)
                    PDDocument.load(input).use { doc ->
                        val totalPages=doc.numberOfPages.coerceAtLeast(1)
                        val pages=mutableListOf<String>()
                        for(pageIndex in 0 until totalPages) {
                            val pageNumber=pageIndex+1
                            activity?.runOnUiThread {
                                if(isAdded) {
                                    progress.progress=((pageNumber*70)/totalPages).coerceIn(1,70)
                                    progressStatus.text="PDF wird analysiert … Seite $pageNumber von $totalPages"
                                }
                            }
                            val stripper=PDFTextStripper().apply {
                                sortByPosition=true
                                lineSeparator="\\n"
                                startPage=pageNumber
                                endPage=pageNumber
                            }
                            val pageText=stripper.getText(doc).trim()
                            if(pageText.isNotBlank()) {
                                pages += "[[SAITENWERK_SEITE_$pageNumber]]\\n$pageText"
                            }
                        }
                        activity?.runOnUiThread {
                            if(isAdded) {
                                progress.progress=78
                                progressStatus.text="PDF-Texte erkannt – Songindex wird aufgebaut …"
                            }
                        }
                        val text=pages.joinToString("\\n\\n")
                        val songs=SongbookParser.parse(text,uri.toString())
                        activity?.runOnUiThread {
                            if(isAdded) {
                                progress.progress=92
                                progressStatus.text=songs.size.toString()+" Songs erkannt – Datenbank wird aktualisiert …"
                            }
                        }
                        val savedCount = db.replacePdfSongs(uri.toString(), songs)
                        requireActivity().runOnUiThread {
                            if(progressCard.parent!=null) root.removeView(progressCard)
                            if (songs.isEmpty()) {
                                AlertDialog.Builder(requireContext()).setTitle("PDF analysiert")
                                    .setMessage("Es wurden keine Songs erkannt.")
                                    .setPositiveButton("OK",null).show()
                                return@runOnUiThread
                            }
                            if (youtubeAccessToken.isNullOrBlank()) {
                                youtubePrefs.edit().putString("pending_pdf_uri", uri.toString()).apply()
                                AlertDialog.Builder(requireContext()).setTitle("PDF analysiert")
                                    .setMessage(savedCount.toString() + " Songs erkannt und gespeichert.\\n\\nSoll SaitenWerk jetzt für jeden importierten Song automatisch das passende YouTube-Video suchen und verknüpfen?")
                                    .setNegativeButton("Später", null)
                                    .setPositiveButton("YouTube verbinden & verknüpfen") { _, _ ->
                                        authorizeYoutube()
                                    }.show()
                            } else {
                                AlertDialog.Builder(requireContext()).setTitle("PDF analysiert")
                                    .setMessage(savedCount.toString() + " Songs erkannt.\\n\\nDie automatische YouTube-Verknüpfung wurde gestartet.")
                                    .setPositiveButton("Songbook öffnen") { _, _ ->
                                        buildHome()
                                        startYoutubeAutoLinking(uri.toString())
                                    }.show()
                                startYoutubeAutoLinking(uri.toString())
                            }
                        }
                    }
                }
            } catch(t:Throwable) {
                requireActivity().runOnUiThread {
                    if(progress.parent!=null) root.removeView(progress)
                    AlertDialog.Builder(requireContext()).setTitle("Import fehlgeschlagen")
                        .setMessage(t.message ?: "Unbekannter PDF-Fehler").setPositiveButton("OK",null).show()
                }
            }
        }
    }

'''
s = s[:old_start] + new_import + s[old_end + 1:]

# DB helper: keep linking scoped to the imported PDF and only return unresolved songs.
db_anchor="    fun all(): List<SongbookSong> {"
db_method='''    fun unlinkedForSource(source: String): List<SongbookSong> =
        all().filter { it.source == source && it.youtubeId.isNullOrBlank() }

'''
if "fun unlinkedForSource(source: String)" not in s:
    if db_anchor not in s:
        raise SystemExit("FEHLER: SongbookDb.all()-Einfügepunkt nicht gefunden.")
    s=s.replace(db_anchor,db_method+db_anchor,1)

# State + batch matcher. One search.list request is used per unresolved song.
state_anchor="    private val executor = Executors.newSingleThreadExecutor()"
state='''    private var youtubeAutoLinkRunning = false

'''
if "private var youtubeAutoLinkRunning" not in s:
    if state_anchor not in s:
        raise SystemExit("FEHLER: Executor-Einfügepunkt nicht gefunden.")
    s=s.replace(state_anchor,state_anchor+"\n"+state,1)

methods_anchor="    private fun openYoutube(song: SongbookSong) {"
methods=r'''    private fun startYoutubeAutoLinking(source: String) {
        val token = youtubeAccessToken ?: return
        if (youtubeAutoLinkRunning) return
        val pending = db.unlinkedForSource(source)
        if (pending.isEmpty()) {
            youtubePrefs.edit().remove("pending_pdf_uri").apply()
            return
        }

        // YouTube's current default search quota is 100 search.list calls/day.
        // Process a bounded batch and keep the remaining songs pending for a later continuation.
        val batch = pending.take(100)
        youtubeAutoLinkRunning = true
        youtubePrefs.edit().putString("pending_pdf_uri", source).apply()

        executor.execute {
            var linked = 0
            var quotaStopped = false
            var authStopped = false
            for (song in batch) {
                val match = findBestYoutubeMatch(token, song)
                when (match.status) {
                    "ok" -> {
                        if (!match.videoId.isNullOrBlank()) {
                            db.updateYoutube(song.id, match.videoId)
                            linked++
                        }
                    }
                    "quota" -> {
                        quotaStopped = true
                        break
                    }
                    "auth" -> {
                        authStopped = true
                        break
                    }
                }
            }

            val remaining = db.unlinkedForSource(source).size
            youtubeAutoLinkRunning = false
            if (remaining == 0) {
                youtubePrefs.edit().remove("pending_pdf_uri").apply()
            }

            activity?.runOnUiThread {
                if (!isAdded) return@runOnUiThread
                when {
                    authStopped -> {
                        youtubeAccessToken = null
                        youtubeConnected = false
                        Toast.makeText(requireContext(), "YouTube-Berechtigung ist abgelaufen. Bitte YouTube erneut verbinden.", Toast.LENGTH_LONG).show()
                    }
                    quotaStopped -> {
                        Toast.makeText(requireContext(), "$linked Songs verknüpft. Weitere $remaining Songs werden nach dem nächsten YouTube-Suchkontingent weitergeführt.", Toast.LENGTH_LONG).show()
                    }
                    remaining > 0 -> {
                        Toast.makeText(requireContext(), "$linked Songs verknüpft. $remaining Songs sind noch offen und werden später weitergeführt.", Toast.LENGTH_LONG).show()
                    }
                    else -> {
                        Toast.makeText(requireContext(), "Alle importierten Songs wurden mit passenden YouTube-Videos verknüpft.", Toast.LENGTH_LONG).show()
                    }
                }
                buildHome()
            }
        }
    }

    private data class YoutubeMatch(val status: String, val videoId: String? = null, val confidence: Int = 0)

    private fun findBestYoutubeMatch(token: String, song: SongbookSong): YoutubeMatch {
        var connection: java.net.HttpURLConnection? = null
        return try {
            val query = java.net.URLEncoder.encode(song.artist + " " + song.title, "UTF-8")
            val url = java.net.URL(
                "https://www.googleapis.com/youtube/v3/search?part=snippet&type=video&maxResults=8&order=relevance&relevanceLanguage=de&q=$query"
            )
            connection = (url.openConnection() as java.net.HttpURLConnection).apply {
                requestMethod = "GET"
                connectTimeout = 12000
                readTimeout = 15000
                setRequestProperty("Authorization", "Bearer $token")
                setRequestProperty("Accept", "application/json")
            }
            val code = connection.responseCode
            if (code == 401) return YoutubeMatch("auth")
            if (code == 403) return YoutubeMatch("quota")
            val stream = if (code in 200..299) connection.inputStream else connection.errorStream
            val body = stream?.bufferedReader()?.use { it.readText() }.orEmpty()
            if (code !in 200..299) return YoutubeMatch("quota")

            val items = org.json.JSONObject(body).optJSONArray("items") ?: return YoutubeMatch("ok")
            val targetTitle = normalizeYoutubeText(song.title)
            val targetArtist = normalizeYoutubeText(song.artist)
            var bestId: String? = null
            var bestScore = -1

            for (i in 0 until items.length()) {
                val item = items.optJSONObject(i) ?: continue
                val id = item.optJSONObject("id")?.optString("videoId").orEmpty()
                if (!id.matches(Regex("""[A-Za-z0-9_-]{11}"""))) continue
                val snippet = item.optJSONObject("snippet") ?: continue
                val resultTitle = normalizeYoutubeText(snippet.optString("title"))
                val channel = normalizeYoutubeText(snippet.optString("channelTitle"))

                val titleScore = similarityScore(targetTitle, resultTitle)
                val artistScore = if (targetArtist == "unbekannter kuenstler" || targetArtist == "unbekannter kunstler") {
                    0
                } else {
                    maxOf(similarityScore(targetArtist, channel), similarityScore(targetArtist, resultTitle))
                }
                val bonus = when {
                    resultTitle.contains("official audio") -> 8
                    resultTitle.contains("official") -> 5
                    resultTitle.contains("lyrics") -> 3
                    resultTitle.contains("live") -> -2
                    resultTitle.contains("cover") -> -4
                    resultTitle.contains("karaoke") -> -6
                    resultTitle.contains("tutorial") -> -6
                    else -> 0
                }
                val score = titleScore * 2 + artistScore + bonus
                if (score > bestScore) {
                    bestScore = score
                    bestId = id
                }
            }

            if (bestId == null) YoutubeMatch("ok")
            else YoutubeMatch("ok", bestId, bestScore.coerceIn(0,100))
        } catch (_:Throwable) {
            YoutubeMatch("ok")
        } finally {
            connection?.disconnect()
        }
    }

    private fun normalizeYoutubeText(value: String): String =
        value.lowercase(Locale.ROOT)
            .replace("ä", "ae").replace("ö", "oe").replace("ü", "ue").replace("ß", "ss")
            .replace(Regex("""[^a-z0-9 ]"""), " ")
            .replace(Regex("""\s+"""), " ")
            .trim()

    private fun similarityScore(a: String, b: String): Int {
        if (a.isBlank() || b.isBlank()) return 0
        if (a == b) return 100
        if (b.contains(a) || a.contains(b)) return 82
        val aw = a.split(" ").filter { it.length >= 3 }.toSet()
        val bw = b.split(" ").filter { it.length >= 3 }.toSet()
        if (aw.isEmpty() || bw.isEmpty()) return 0
        val overlap = aw.intersect(bw).size.toDouble() / maxOf(aw.size, bw.size).toDouble()
        return (overlap * 70.0).toInt()
    }

    private fun resumePendingYoutubeLinking() {
        val source = youtubePrefs.getString("pending_pdf_uri", null) ?: return
        if (!youtubeAccessToken.isNullOrBlank()) startYoutubeAutoLinking(source)
    }

'''
if "private fun startYoutubeAutoLinking(source: String)" not in s:
    if methods_anchor not in s:
        raise SystemExit("FEHLER: YouTube-Methodeneinfügepunkt nicht gefunden.")
    s=s.replace(methods_anchor,methods+methods_anchor,1)

# Resume after YouTube OAuth succeeds.
s=s.replace("                fetchYoutubeChannel()\n", "                fetchYoutubeChannel()\n                resumePendingYoutubeLinking()\n", 1)
s=s.replace("                        fetchYoutubeChannel()\n", "                        fetchYoutubeChannel()\n                        resumePendingYoutubeLinking()\n", 1)

# Home: show a clear continuation action whenever an import is still waiting for YouTube matches.
home_anchor='        val import = button("＋  PDF analysieren & Songs importieren")'
home_block='''        val pendingYoutube = youtubePrefs.getString("pending_pdf_uri", null)
        if (!pendingYoutube.isNullOrBlank() && youtubeConnected) {
            val pendingCount = db.unlinkedForSource(pendingYoutube).size
            if (pendingCount > 0) {
                val continueYoutube = button("▶  YouTube-Verknüpfung fortsetzen ($pendingCount offen)")
                continueYoutube.setOnClickListener { startYoutubeAutoLinking(pendingYoutube) }
                root.addView(continueYoutube)
            }
        }
'''
if "YouTube-Verknüpfung fortsetzen (" not in s:
    if home_anchor not in s:
        raise SystemExit("FEHLER: Songbook-Home-Einfügepunkt nicht gefunden.")
    s=s.replace(home_anchor,home_block+home_anchor,1)

required=[
    "fun unlinkedForSource(source: String)",
    "private fun startYoutubeAutoLinking(source: String)",
    "private fun findBestYoutubeMatch(token: String, song: SongbookSong)",
    "https://www.googleapis.com/youtube/v3/search?part=snippet&type=video",
    'youtubePrefs.edit().putString("pending_pdf_uri", source).apply()',
    "Alle importierten Songs wurden mit passenden YouTube-Videos verknüpft."
]
missing=[x for x in required if x not in s]
if missing:
    raise SystemExit("FEHLER: automatische YouTube-Importverknüpfung unvollständig: "+", ".join(missing))

path.write_text(s,encoding="utf-8")
(root/"SONGBOOK_AUTO_YOUTUBE_IMPORT_V1.txt").write_text(
    "SaitenWerk Songbook Auto-YouTube Import V1\n"
    "Imported songs are persisted first, then matched against YouTube search results by title/artist with a quota-aware 100-search batch and resumable pending queue.\n",
    encoding="utf-8"
)
print("SONGBOOK-AUTO-YOUTUBE-IMPORT: PASS")
