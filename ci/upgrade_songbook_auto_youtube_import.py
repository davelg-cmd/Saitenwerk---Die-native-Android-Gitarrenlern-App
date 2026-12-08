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
                val songs=SongbookLayoutImporter.importPdf(
                    requireContext().applicationContext,
                    uri,
                    uri.toString()
                ) { message,current,total ->
                    activity?.runOnUiThread {
                        if(isAdded) {
                            progress.max=total.coerceAtLeast(1)
                            progress.progress=current.coerceIn(0,progress.max)
                            progressStatus.text=message
                        }
                    }
                }
                activity?.runOnUiThread {
                    if(isAdded) {
                        progress.progress=progress.max
                        progressStatus.text=songs.size.toString()+" Songs erkannt – Datenbank wird aktualisiert …"
                    }
                }
                if(songs.isEmpty()) error("Es konnten keine eindeutig abgrenzbaren Liedseiten erkannt werden. Es wurde nichts gespeichert.")
                val savedCount=songs.count { db.upsert(it)>0L }
                if(savedCount==0) error("Songs erkannt, aber kein Song konnte gespeichert werden.")
                db.registerPdf(uri.toString(),queryPdfDisplayName(uri),savedCount)
                requireActivity().runOnUiThread {
                    if(progressCard.parent!=null) root.removeView(progressCard)
                    if(youtubeAccessToken.isNullOrBlank()) {
                        youtubePrefs.edit().putString("pending_pdf_uri",uri.toString()).apply()
                        AlertDialog.Builder(requireContext())
                            .setTitle("PDF importiert")
                            .setMessage(savedCount.toString()+" Songs erkannt und gespeichert.\\n\\nSoll SaitenWerk jetzt für jeden importierten Song automatisch ein passendes YouTube-Video suchen und verknüpfen?")
                            .setNegativeButton("Später",null)
                            .setPositiveButton("YouTube verbinden & verknüpfen"){_,_->authorizeYoutube()}
                            .show()
                    } else {
                        AlertDialog.Builder(requireContext())
                            .setTitle("PDF importiert")
                            .setMessage(savedCount.toString()+" Songs erkannt und gespeichert.\\n\\nÖffne das Songbook, um die automatische YouTube-Verknüpfung mit sichtbarem Fortschritt zu starten.")
                            .setPositiveButton("Songbook öffnen"){_,_->
                                buildHome()
                                startYoutubeAutoLinking(uri.toString())
                            }
                            .show()
                    }
                }
            } catch(t:Throwable) {
                requireActivity().runOnUiThread {
                    if(progressCard.parent!=null) root.removeView(progressCard)
                    AlertDialog.Builder(requireContext())
                        .setTitle("Import fehlgeschlagen")
                        .setMessage(buildString {
                            append("Fehlertyp: ").append(t.javaClass.name)
                            append("\\nMeldung: ").append(t.message ?: "keine")
                            t.cause?.let { append("\\nUrsache: ").append(it.javaClass.name).append(": ").append(it.message ?: "keine Meldung") }
                        })
                        .setPositiveButton("OK",null)
                        .show()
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
        val token = youtubeAccessToken
        if (token.isNullOrBlank()) {
            youtubePrefs.edit().putString("pending_pdf_uri", source).apply()
            if (isAdded) {
                AlertDialog.Builder(requireContext())
                    .setTitle("YouTube erneut verbinden")
                    .setMessage("Das kurzlebige Google-Zugriffstoken ist nicht mehr verfügbar. Verbinde YouTube erneut, damit SaitenWerk die noch offenen Songs weiter verknüpfen kann.")
                    .setNegativeButton("Später", null)
                    .setPositiveButton("Jetzt verbinden") { _, _ -> authorizeYoutube() }
                    .show()
            }
            return
        }
        if (youtubeAutoLinkRunning) return
        val pending = db.unlinkedForSource(source)
        if (pending.isEmpty()) {
            youtubePrefs.edit().remove("pending_pdf_uri").apply()
            return
        }

        // YouTube's current default search quota is 100 search.list calls/day.
        // Process a bounded batch and keep the remaining songs pending for a later continuation.
        val batch = pending.take(100)
        val appContext = requireContext().applicationContext
        val performancePrefs = appContext.getSharedPreferences("songbook_performance_v1", Context.MODE_PRIVATE)
        youtubeAutoLinkRunning = true
        youtubePrefs.edit().putString("pending_pdf_uri", source).apply()

        // Live status for the per-song YouTube check. Each imported song is evaluated separately.
        val syncProgressCard = card()
        val syncProgressStatus = label("Song-Abgleich wird vorbereitet …", 13f, Color.WHITE)
        val syncProgressBar = ProgressBar(requireContext(), null, android.R.attr.progressBarStyleHorizontal).apply {
            max = batch.size.coerceAtLeast(1)
            progress = 0
        }
        syncProgressCard.addView(syncProgressStatus)
        syncProgressCard.addView(syncProgressBar, LinearLayout.LayoutParams(-1, dp(7)).apply { topMargin = dp(8) })
        root.addView(syncProgressCard, 0)

        executor.execute {
            var linked = 0
            var synced = 0
            var syncWithoutCaptions = 0
            var processed = 0
            var quotaStopped = false
            var authStopped = false
            var apiStopped = false
            var apiMessage = ""
            for (song in batch) {
                val current = processed + 1
                activity?.runOnUiThread {
                    if (isAdded) {
                        syncProgressStatus.text = "Song $current von ${batch.size} · Video und Text werden abgeglichen: ${song.title}"
                    }
                }
                val match = findBestYoutubeMatch(token, song)
                when (match.status) {
                    "ok" -> {
                        if (!match.videoId.isNullOrBlank()) {
                            db.updateYoutube(song.id, match.videoId)
                            linked++
                            // Align this song's own lyric lines against its matched video's captions.
                            // The resulting markers are stored per song; no shared/global timing is used.
                            val songLines = song.lyrics.lines().map { it.trim() }.filter { it.isNotBlank() }
                            val aligned = runCatching {
                                autoAlignLyricsFromYoutube(match.videoId, songLines)
                            }.getOrElse { org.json.JSONObject() }
                            if (aligned.length() > 0) {
                                performancePrefs.edit().putString("times_${song.id}", aligned.toString()).apply()
                                synced++
                            } else {
                                syncWithoutCaptions++
                            }
                        }
                    }
                    "quota" -> {
                        quotaStopped = true
                        apiMessage = match.message
                        break
                    }
                    "rate" -> {
                        apiStopped = true
                        apiMessage = match.message
                        break
                    }
                    "auth" -> {
                        authStopped = true
                        break
                    }
                    "error" -> {
                        apiStopped = true
                        apiMessage = match.message
                        break
                    }
                }
                processed++
                val completed = processed
                activity?.runOnUiThread {
                    if (isAdded) {
                        syncProgressBar.max = batch.size.coerceAtLeast(1)
                        syncProgressBar.progress = completed.coerceIn(0, syncProgressBar.max)
                        syncProgressStatus.text = "Synchronisierung: $completed von ${batch.size} Songs · $synced mit Textmarken · $syncWithoutCaptions ohne Untertitel"
                    }
                }
            }

            val remaining = db.unlinkedForSource(source).size
            activity?.runOnUiThread {
                if (isAdded) {
                    syncProgressBar.progress = processed.coerceIn(0, syncProgressBar.max)
                    syncProgressStatus.text = "Synchronisierung beendet: $processed von ${batch.size} Songs geprüft · $linked Videos · $synced mit Textmarken · $remaining offen"
                }
            }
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
                    apiStopped && apiMessage.contains("HTTP 429", true) -> {
                        AlertDialog.Builder(requireContext())
                            .setTitle("YouTube-Suche vorübergehend begrenzt")
                            .setMessage("$linked Songs wurden verknüpft, $synced davon mit Textmarken synchronisiert. $remaining Songs bleiben offen.\n\nYouTube meldet: $apiMessage\n\nBitte warte einige Minuten und setze die Verknüpfung danach fort. Bereits verknüpfte Songs werden nicht erneut gesucht.")
                            .setPositiveButton("OK", null)
                            .show()
                    }
                    apiStopped -> {
                        AlertDialog.Builder(requireContext())
                            .setTitle("YouTube-Suche gestoppt")
                            .setMessage("$linked Songs wurden verknüpft, $synced davon mit Textmarken synchronisiert. $remaining Songs bleiben offen.\n\nFehler: $apiMessage")
                            .setPositiveButton("OK", null)
                            .show()
                    }
                    quotaStopped -> {
                        AlertDialog.Builder(requireContext())
                            .setTitle("YouTube-Suchkontingent erreicht")
                            .setMessage("$linked Songs wurden verknüpft, $synced davon mit Textmarken synchronisiert. $remaining Songs bleiben offen.\n\nYouTube meldet: $apiMessage\n\nBei einem Tageskontingent kann die Suche erst nach der Kontingenterneuerung fortgesetzt werden. Öffne dann das Songbook und tippe auf „YouTube-Verknüpfung fortsetzen“.")
                            .setPositiveButton("OK", null)
                            .show()
                    }
                    remaining > 0 -> {
                        Toast.makeText(requireContext(), "$processed Songs einzeln geprüft, $linked Videos verknüpft und $synced Songs mit Untertitel-Zeitmarken synchronisiert. $remaining Songs sind noch offen.", Toast.LENGTH_LONG).show()
                    }
                    else -> {
                        Toast.makeText(requireContext(), "Alle importierten Songs wurden einzeln geprüft. $linked Videos wurden verknüpft; $synced Songs besitzen gespeicherte Untertitel-Zeitmarken. $syncWithoutCaptions Songs hatten keine nutzbaren Untertitel.", Toast.LENGTH_LONG).show()
                    }
                }
                buildHome()
            }
        }
    }

    private data class YoutubeMatch(val status: String, val videoId: String? = null, val confidence: Int = 0, val message: String = "")

    private fun findBestYoutubeMatch(token: String, song: SongbookSong): YoutubeMatch {
        var connection: java.net.HttpURLConnection? = null
        return try {
            val query = java.net.URLEncoder.encode(song.artist + " " + song.title, "UTF-8")
            val url = java.net.URL(
                "https://www.googleapis.com/youtube/v3/search?part=snippet&type=video&videoEmbeddable=true&videoSyndicated=true&maxResults=15&order=relevance&relevanceLanguage=de&q=$query"
            )
            connection = (url.openConnection() as java.net.HttpURLConnection).apply {
                requestMethod = "GET"
                connectTimeout = 12000
                readTimeout = 15000
                setRequestProperty("Authorization", "Bearer $token")
                setRequestProperty("Accept", "application/json")
            }
            val code = connection.responseCode
            val stream = if (code in 200..299) connection.inputStream else connection.errorStream
            val body = stream?.bufferedReader()?.use { it.readText() }.orEmpty()
            if (code == 401) return YoutubeMatch("auth")
            if (code == 429) {
                val error = runCatching { org.json.JSONObject(body).optJSONObject("error") }.getOrNull()
                val reason = error?.optJSONArray("errors")?.optJSONObject(0)?.optString("reason").orEmpty()
                val message = error?.optString("message").orEmpty()
                val retryAfter = connection.getHeaderField("Retry-After").orEmpty()
                val details = buildString {
                    append("HTTP 429")
                    if (reason.isNotBlank()) append(" – ").append(reason)
                    if (message.isNotBlank()) append(": ").append(message)
                    if (retryAfter.isNotBlank()) append(" (Retry-After: ").append(retryAfter).append(" s)")
                }
                return if (reason.contains("quota",true) || message.contains("quota",true))
                    YoutubeMatch("quota",message=details)
                else YoutubeMatch("rate",message=details)
            }
            if (code == 403) {
                val error = runCatching { org.json.JSONObject(body).optJSONObject("error") }.getOrNull()
                val reason = error?.optJSONArray("errors")?.optJSONObject(0)?.optString("reason").orEmpty()
                val message = reason.ifBlank { error?.optString("message").orEmpty() }.ifBlank { "HTTP 403" }
                return if (reason.contains("quota",true) || reason.contains("rateLimit",true) || reason.contains("dailyLimit",true))
                    YoutubeMatch("quota",message=message)
                else YoutubeMatch("error",message=message)
            }
            if (code !in 200..299) return YoutubeMatch("error",message="HTTP $code")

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
                val broadcastState=snippet.optString("liveBroadcastContent","none").lowercase(Locale.ROOT)
                // Strictly reject live broadcasts and recordings of concerts/live performances.
                // YouTube marks active broadcasts, but archived concert recordings need title/channel filtering too.
                if(broadcastState=="live" || broadcastState=="upcoming") continue
                val liveTerms = Regex("""\b(live|konzert|concert|festival|livestream|live[- ]?stream|stream|unplugged|on[- ]?stage|stage[- ]?performance|live[- ]?(version|performance|recording|session)|full[- ]?show|setlist|tour[- ]?film)\b""")
                if(liveTerms.containsMatchIn(resultTitle) || liveTerms.containsMatchIn(channel)) continue

                val titleScore = similarityScore(targetTitle, resultTitle)
                val unknownArtist = targetArtist == "unbekannter kuenstler" || targetArtist == "unbekannter kunstler"
                val artistScore = if (unknownArtist) 0 else
                    maxOf(similarityScore(targetArtist, channel), similarityScore(targetArtist, resultTitle))
                val officialTitle = resultTitle.contains("official music video") ||
                    resultTitle.contains("official video") || resultTitle.contains("official audio")
                val officialChannel = channel.contains("vevo") || channel.endsWith("topic") ||
                    (!unknownArtist && artistScore >= 82)
                // Never auto-link a merely plausible search hit. Prefer a verified-style
                // official title/channel and require a strong title + artist match.
                if (titleScore < 62) continue
                if (unknownArtist) {
                    if (!officialTitle || titleScore < 82) continue
                } else {
                    if (artistScore < 65 || (!officialTitle && !officialChannel)) continue
                }

                val bonus = when {
                    resultTitle.contains("official music video") -> 30
                    resultTitle.contains("official video") -> 26
                    resultTitle.contains("official") && channel.contains("vevo") -> 24
                    channel.contains("vevo") || channel.endsWith("topic") -> 20
                    resultTitle.contains("official audio") -> 12
                    resultTitle.contains("lyrics") -> 0
                    resultTitle.contains("cover") -> -30
                    resultTitle.contains("karaoke") -> -40
                    resultTitle.contains("tutorial") -> -40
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
        } catch (t:Throwable) {
            YoutubeMatch("error",message=(t.message ?: t.javaClass.simpleName).take(140))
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

# Apply the per-song progress/alignment upgrade even when the source backup already
# contains an older startYoutubeAutoLinking implementation.
sync_start=s.find("    private fun startYoutubeAutoLinking(source: String)")
sync_end=s.find("\n    private data class YoutubeMatch",sync_start)
if sync_start<0 or sync_end<0:
    raise SystemExit("FEHLER: Sammelverknüpfungsfunktion für Fortschrittsanzeige nicht gefunden.")
sync_chunk=s[sync_start:sync_end]
if "val syncProgressCard = card()" not in sync_chunk:
    sync_chunk=sync_chunk.replace(
        "        val batch = pending.take(100)\n        youtubeAutoLinkRunning = true\n        youtubePrefs.edit().putString(\"pending_pdf_uri\", source).apply()",
        """        val batch = pending.take(100)
        val appContext = requireContext().applicationContext
        val performancePrefs = appContext.getSharedPreferences("songbook_performance_v1", Context.MODE_PRIVATE)
        youtubeAutoLinkRunning = true
        youtubePrefs.edit().putString("pending_pdf_uri", source).apply()
        val syncProgressCard = card()
        val syncProgressStatus = label("Song-Abgleich wird vorbereitet …", 13f, Color.WHITE)
        val syncProgressBar = ProgressBar(requireContext(), null, android.R.attr.progressBarStyleHorizontal).apply {
            max = batch.size.coerceAtLeast(1)
            progress = 0
        }
        syncProgressCard.addView(syncProgressStatus)
        syncProgressCard.addView(syncProgressBar, LinearLayout.LayoutParams(-1, dp(7)).apply { topMargin = dp(8) })
        root.addView(syncProgressCard, 0)""",1)
    sync_chunk=sync_chunk.replace(
        "            var linked = 0",
        "            var linked = 0\n            var synced = 0\n            var syncWithoutCaptions = 0\n            var processed = 0",1)
    sync_chunk=sync_chunk.replace(
        """            for (song in batch) {
                val match = findBestYoutubeMatch(token, song)
                when (match.status) {""",
        """            for (song in batch) {
                val current = processed + 1
                activity?.runOnUiThread {
                    if (isAdded) syncProgressStatus.text = "Song $current von ${batch.size} · Video und Text werden abgeglichen: ${song.title}"
                }
                val match = findBestYoutubeMatch(token, song)
                when (match.status) {
                    "ok" -> {
                        if (!match.videoId.isNullOrBlank()) {
                            db.updateYoutube(song.id, match.videoId)
                            linked++
                            val songLines = song.lyrics.lines().map { it.trim() }.filter { it.isNotBlank() }
                            val aligned = runCatching { autoAlignLyricsFromYoutube(match.videoId, songLines) }
                                .getOrElse { org.json.JSONObject() }
                            if (aligned.length() > 0) {
                                performancePrefs.edit().putString("times_${song.id}", aligned.toString()).apply()
                                synced++
                            } else syncWithoutCaptions++
                        }
                    }""",1)
    # Remove the old duplicate ok branch if present immediately after our replacement.
    sync_chunk=sync_chunk.replace(
        """                    "ok" -> {
                        if (!match.videoId.isNullOrBlank()) {
                            db.updateYoutube(song.id, match.videoId)
                            linked++
                        }
                    }
""","",1)
    sync_chunk=sync_chunk.replace(
        """                }
            }

            val remaining = db.unlinkedForSource(source).size""",
        """                }
                processed++
                val completed = processed
                activity?.runOnUiThread {
                    if (isAdded) {
                        syncProgressBar.max = batch.size.coerceAtLeast(1)
                        syncProgressBar.progress = completed.coerceIn(0, syncProgressBar.max)
                        syncProgressStatus.text = "Synchronisierung: $completed von ${batch.size} Songs · $synced mit Textmarken · $syncWithoutCaptions ohne Untertitel"
                    }
                }
            }

            val remaining = db.unlinkedForSource(source).size""",1)
    sync_chunk=sync_chunk.replace(
        "            youtubeAutoLinkRunning = false",
        """            activity?.runOnUiThread {
                if (isAdded) {
                    syncProgressBar.progress = processed.coerceIn(0, syncProgressBar.max)
                    syncProgressStatus.text = "Synchronisierung beendet: $processed von ${batch.size} Songs geprüft · $linked Videos · $synced mit Textmarken · $remaining offen"
                }
            }
            youtubeAutoLinkRunning = false""",1)
    s=s[:sync_start]+sync_chunk+s[sync_end:]
if "autoAlignLyricsFromYoutube(match.videoId, songLines)" not in s:
    raise SystemExit("FEHLER: Songtexte werden nicht pro Video einzeln abgeglichen.")
if "syncProgressBar.progress = completed.coerceIn(0, syncProgressBar.max)" not in s:
    raise SystemExit("FEHLER: Song-Synchronisierungsfortschritt fehlt.")
if "val syncProgressCard = card()" not in s:
    raise SystemExit("FEHLER: Fortschrittsleiste für Song-Abgleich fehlt.")

# Retry transient DNS, connect and read failures for Google YouTube Data API requests.
search_anchor = "    private fun findBestYoutubeMatch(token: String, song: SongbookSong): YoutubeMatch {"
network_helper = """    private fun <T> withYoutubeNetworkRetry(block: () -> T): T {
        var last: java.io.IOException? = null
        for (attempt in 0..2) {
            try {
                return block()
            } catch (e: java.io.IOException) {
                last = e
                if (attempt < 2) Thread.sleep(700L * (attempt + 1))
            }
        }
        throw last ?: java.io.IOException("Google-API-Netzwerk nicht erreichbar")
    }

"""
if "private fun <T> withYoutubeNetworkRetry" not in s:
    if search_anchor not in s:
        raise SystemExit("FEHLER: findBestYoutubeMatch für Google-API-Retry nicht gefunden.")
    s = s.replace(search_anchor, network_helper + search_anchor, 1)

old_request = """            connection = (url.openConnection() as java.net.HttpURLConnection).apply {
                requestMethod = "GET"
                connectTimeout = 12000
                readTimeout = 15000
                setRequestProperty("Authorization", "Bearer $token")
                setRequestProperty("Accept", "application/json")
            }
            val code = connection.responseCode
            val stream = if (code in 200..299) connection.inputStream else connection.errorStream
            val body = stream?.bufferedReader()?.use { it.readText() }.orEmpty()
"""
new_request = """            val response = withYoutubeNetworkRetry {
                val activeConnection = (url.openConnection() as java.net.HttpURLConnection).apply {
                    requestMethod = "GET"
                    connectTimeout = 12000
                    readTimeout = 15000
                    setRequestProperty("Authorization", "Bearer $token")
                    setRequestProperty("Accept", "application/json")
                }
                connection = activeConnection
                val responseCode = activeConnection.responseCode
                val responseStream = if (responseCode in 200..299) activeConnection.inputStream else activeConnection.errorStream
                responseCode to (responseStream?.bufferedReader()?.use { it.readText() }.orEmpty())
            }
            val code = response.first
            val body = response.second
"""
if old_request in s:
    s = s.replace(old_request, new_request, 1)
elif "val response = withYoutubeNetworkRetry" not in s:
    raise SystemExit("FEHLER: Google-API-Requestblock weicht unerwartet ab; Retry wurde nicht eingesetzt.")

if '"withYoutubeNetworkRetry(block: () -> T)"' not in s:
    # Validate the generated Kotlin implementation and its actual API call site.
    s = s.replace(marker, """if "private fun <T> withYoutubeNetworkRetry" not in s:
    raise SystemExit("FEHLER: Google-API-Retry-Helper fehlt.")
if "val response = withYoutubeNetworkRetry" not in s:
    raise SystemExit("FEHLER: Google-API-Suchanfrage nutzt keine Wiederholungslogik.")

"""+marker, 1)

required=[
    "fun unlinkedForSource(source: String)",
    "private fun startYoutubeAutoLinking(source: String)",
    "private fun findBestYoutubeMatch(token: String, song: SongbookSong)",
    "https://www.googleapis.com/youtube/v3/search?part=snippet&type=video",
    'youtubePrefs.edit().putString("pending_pdf_uri", source).apply()',
    "Alle importierten Songs wurden einzeln geprüft. $linked Videos wurden verknüpft; $synced Songs besitzen gespeicherte Untertitel-Zeitmarken. $syncWithoutCaptions Songs hatten keine nutzbaren Untertitel."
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
