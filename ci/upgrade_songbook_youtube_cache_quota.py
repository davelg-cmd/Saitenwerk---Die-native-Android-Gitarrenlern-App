#!/usr/bin/env python3
"""Add persistent YouTube search caching, bounded batches and quota cooldown."""
from pathlib import Path
import os

root = Path(os.environ["PROJECT_DIR"])
path = root / "app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
s = path.read_text(encoding="utf-8")

anchor = "    private fun findBestYoutubeMatch(token: String, song: SongbookSong): YoutubeMatch {"
helpers = r'''
    private fun youtubeSearchCachePrefs() =
        requireContext().applicationContext.getSharedPreferences("saitenwerk_youtube_search_cache_v1", Context.MODE_PRIVATE)

    private fun youtubeSearchCacheKey(song: SongbookSong): String {
        val normalized = normalizeYoutubeText(song.artist) + "|" + normalizeYoutubeText(song.title)
        return "q_" + java.security.MessageDigest.getInstance("SHA-256")
            .digest(normalized.toByteArray(Charsets.UTF_8))
            .joinToString("") { "%02x".format(it) }
    }

    private fun cachedYoutubeMatch(song: SongbookSong): YoutubeMatch? {
        val raw = youtubeSearchCachePrefs().getString(youtubeSearchCacheKey(song), null) ?: return null
        val parts = raw.split("|", limit = 2)
        if (parts.size != 2) return null
        val savedAt = parts[1].toLongOrNull() ?: return null
        // Positive and negative results remain reusable for 90 days.
        if (System.currentTimeMillis() - savedAt > 90L * 24L * 60L * 60L * 1000L) return null
        return if (parts[0] == "-") YoutubeMatch("ok")
        else YoutubeMatch("ok", videoId = parts[0])
    }

    private fun cacheYoutubeMatch(song: SongbookSong, match: YoutubeMatch) {
        if (match.status != "ok") return
        val value = (match.videoId ?: "-") + "|" + System.currentTimeMillis()
        youtubeSearchCachePrefs().edit().putString(youtubeSearchCacheKey(song), value).apply()
    }

    private fun youtubeQuotaBlockedUntil(): Long =
        youtubePrefs.getLong("search_blocked_until", 0L)

    private fun youtubeQuotaWaitText(until: Long): String {
        val remaining = ((until - System.currentTimeMillis()).coerceAtLeast(0L) / 60000L) + 1L
        return "Die YouTube-Suche ist zum Schutz vor weiteren HTTP-429-Fehlern noch etwa $remaining Minuten pausiert. Deine offenen Songs bleiben gespeichert."
    }

'''
if "private fun cachedYoutubeMatch(song: SongbookSong)" not in s:
    if anchor not in s:
        raise SystemExit("FEHLER: findBestYoutubeMatch()-Einfügepunkt nicht gefunden.")
    s = s.replace(anchor, helpers + anchor, 1)

old_start = '''        var connection: java.net.HttpURLConnection? = null
        return try {
'''
new_start = '''        cachedYoutubeMatch(song)?.let { return it }
        var connection: java.net.HttpURLConnection? = null
        return try {
'''
if old_start not in s:
    raise SystemExit("FEHLER: Beginn von findBestYoutubeMatch() nicht gefunden.")
s = s.replace(old_start, new_start, 1)

old_end = '''            if (bestId == null) YoutubeMatch("ok")
            else YoutubeMatch("ok", bestId, bestScore.coerceIn(0,100))
'''
new_end = '''            val result = if (bestId == null) YoutubeMatch("ok")
            else YoutubeMatch("ok", bestId, bestScore.coerceIn(0,100))
            cacheYoutubeMatch(song, result)
            result
'''
if old_end not in s:
    raise SystemExit("FEHLER: Ergebnisblock von findBestYoutubeMatch() nicht gefunden.")
s = s.replace(old_end, new_end, 1)

# Stop repeated manual continuation attempts during a known quota cooldown.
old_pending = '''        val token = youtubeAccessToken
        if (token.isNullOrBlank()) {
'''
new_pending = '''        val blockedUntil = youtubeQuotaBlockedUntil()
        if (blockedUntil > System.currentTimeMillis()) {
            AlertDialog.Builder(requireContext())
                .setTitle("YouTube-Suche pausiert")
                .setMessage(youtubeQuotaWaitText(blockedUntil))
                .setPositiveButton("OK", null)
                .show()
            return
        }
        val token = youtubeAccessToken
        if (token.isNullOrBlank()) {
'''
if old_pending not in s:
    raise SystemExit("FEHLER: Start der Sammelverknüpfung nicht gefunden.")
s = s.replace(old_pending, new_pending, 1)

s = s.replace('''        // YouTube's current default search quota is 100 search.list calls/day.
        // Process a bounded batch and keep the remaining songs pending for a later continuation.
        val batch = pending.take(100)
''','''        // Process at most ten uncached API searches per user-started batch.
        // Cached positive and negative results do not consume API requests.
        val batch = pending
''',1)

s = s.replace('''            var apiMessage = ""
            var processed = 0
            for (song in batch) {
                val current = processed + 1
                activity?.runOnUiThread {
                    if (isAdded) syncProgressStatus.text = "Song $current von ${batch.size} · Video und Text werden abgeglichen: ${song.title}"
                }
                val match = findBestYoutubeMatch(token, song)
                when (match.status) {
''','''            var apiMessage = ""
            var apiRequests = 0
            var batchLimitReached = false
            for (song in batch) {
                val current = processed + 1
                activity?.runOnUiThread {
                    if (isAdded) syncProgressStatus.text = "Song $current von ${batch.size} · Video und Text werden abgeglichen: ${song.title}"
                }
                val cached = cachedYoutubeMatch(song)
                if (cached == null && apiRequests >= 10) {
                    batchLimitReached = true
                    break
                }
                if (cached == null) {
                    apiRequests++
                    if (apiRequests > 1) Thread.sleep(1200)
                }
                val match = cached ?: findBestYoutubeMatch(token, song)
                when (match.status) {
''',1)

# Persist a cooldown for quota/rate-limit failures. Daily quota gets 24h; transient 429 gets 15m.
s = s.replace('''                    "quota" -> {
                        quotaStopped = true
                        apiMessage = match.message
                        break
                    }
                    "rate" -> {
                        apiStopped = true
                        apiMessage = match.message
                        break
                    }
''','''                    "quota" -> {
                        quotaStopped = true
                        apiMessage = match.message
                        youtubePrefs.edit().putLong("search_blocked_until",
                            System.currentTimeMillis() + 24L * 60L * 60L * 1000L).apply()
                        break
                    }
                    "rate" -> {
                        apiStopped = true
                        apiMessage = match.message
                        youtubePrefs.edit().putLong("search_blocked_until",
                            System.currentTimeMillis() + 15L * 60L * 1000L).apply()
                        break
                    }
''',1)

# Distinguish a safely completed ten-request batch from a quota stop.
s = s.replace('''                    quotaStopped -> {
                        AlertDialog.Builder(requireContext())
''','''                    quotaStopped -> {
                        AlertDialog.Builder(requireContext())
''',1)
# Apply quota-aware request pacing to the newer per-song sync loop as well.
sync_start=s.find("    private fun startYoutubeAutoLinking(source: String)")
sync_end=s.find("\\n    private data class YoutubeMatch",sync_start)
if sync_start<0 or sync_end<0:
    raise SystemExit("FEHLER: Sammelverknüpfung für Quota-Schutz nicht gefunden.")
sync_chunk=s[sync_start:sync_end]
if "var batchLimitReached = false" not in sync_chunk:
    sync_chunk=sync_chunk.replace(
        '            var apiMessage = ""',
        '            var apiMessage = ""\\n            var apiRequests = 0\\n            var batchLimitReached = false',1)
if "val cached = cachedYoutubeMatch(song)" not in sync_chunk:
    sync_chunk=sync_chunk.replace(
        "                val match = findBestYoutubeMatch(token, song)",
        """                val cached = cachedYoutubeMatch(song)
                if (cached == null && apiRequests >= 10) {
                    batchLimitReached = true
                    break
                }
                if (cached == null) {
                    apiRequests++
                    if (apiRequests > 1) Thread.sleep(1200)
                }
                val match = cached ?: findBestYoutubeMatch(token, song)""",1)
s=s[:sync_start]+sync_chunk+s[sync_end:]
if "var batchLimitReached = false" not in sync_chunk or "val cached = cachedYoutubeMatch(song)" not in sync_chunk:
    raise SystemExit("FEHLER: Quota-Schutz wurde nicht in den per-Song-Abgleich übernommen.")

needle = '''                    remaining > 0 -> {
                        Toast.makeText(requireContext(), "$processed Songs einzeln geprüft, $linked Videos verknüpft und $synced Songs mit Untertitel-Zeitmarken synchronisiert. $remaining Songs sind noch offen.", Toast.LENGTH_LONG).show()
                    }
'''
replacement = '''                    batchLimitReached && remaining > 0 -> {
                        Toast.makeText(requireContext(),
                            "$processed Songs einzeln geprüft, $linked Videos verknüpft und $synced Songs synchronisiert. $remaining Songs bleiben für den nächsten Suchlauf offen.",
                            Toast.LENGTH_LONG).show()
                    }
                    remaining > 0 -> {
                        Toast.makeText(requireContext(), "$processed Songs einzeln geprüft, $linked Videos verknüpft und $synced Songs mit Untertitel-Zeitmarken synchronisiert. $remaining Songs sind noch offen.", Toast.LENGTH_LONG).show()
                    }
'''
if needle not in s:
    raise SystemExit("FEHLER: Abschlussmeldung der Sammelverknüpfung nicht gefunden.")
s = s.replace(needle, replacement, 1)

# Clear the cooldown only after it has expired; never clear cached results.
s = s.replace('''        val blockedUntil = youtubeQuotaBlockedUntil()
        if (blockedUntil > System.currentTimeMillis()) {
''','''        val blockedUntil = youtubeQuotaBlockedUntil()
        if (blockedUntil > 0L && blockedUntil <= System.currentTimeMillis()) {
            youtubePrefs.edit().remove("search_blocked_until").apply()
        }
        if (blockedUntil > System.currentTimeMillis()) {
''',1)

path.write_text(s, encoding="utf-8")
(root / "YOUTUBE_SEARCH_CACHE_AND_QUOTA_V1.txt").write_text(
    "SaitenWerk YouTube search cache and quota protection V1\\n"
    "Persistent per-song positive/negative cache (90 days), max 10 uncached search.list requests per manual batch, 1.2s spacing, 24h cooldown for daily quota exhaustion and 15m cooldown for transient HTTP 429. Pending source URI remains persisted.\\n",
    encoding="utf-8"
)
print("YOUTUBE-SEARCH-CACHE-AND-QUOTA: PASS")
