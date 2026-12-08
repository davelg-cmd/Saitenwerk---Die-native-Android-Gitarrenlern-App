package de.saitenwerk.app

import java.text.Normalizer
import java.util.Locale

data class SongbookAudioTrack(
    val providerId: String,
    val recordingId: String,
    val title: String,
    val artist: String,
    val album: String? = null,
    val durationMs: Long? = null,
    val isrc: String? = null,
    val streamUri: String,
    val rightsReference: String,
    val mimeType: String? = null
) {
    fun isAuthorizedPlayableSource(): Boolean =
        streamUri.startsWith("https://", true) && rightsReference.isNotBlank()
}

data class SongbookAudioSearchRequest(val title: String, val artist: String)
data class SongbookTimedWord(val text: String, val startMs: Long, val endMs: Long)
data class SongbookTimedLine(
    val text: String,
    val startMs: Long,
    val endMs: Long,
    val words: List<SongbookTimedWord> = emptyList()
)
data class SongbookTimedLyrics(
    val providerId: String,
    val recordingId: String,
    val lines: List<SongbookTimedLine>,
    val licensed: Boolean
)

/** Provider adapters must use documented, commercially authorized APIs only. */
interface SongbookAudioProvider {
    val providerId: String
    fun search(request: SongbookAudioSearchRequest): List<SongbookAudioTrack>
    fun loadTimedLyrics(track: SongbookAudioTrack): SongbookTimedLyrics? = null
}

object SongbookAudioCatalog {
    /** Empty until a contracted provider adapter is configured. */
    @Volatile
    var providers: List<SongbookAudioProvider> = emptyList()

    fun search(song: SongbookSong): List<SongbookAudioTrack> {
        val request = SongbookAudioSearchRequest(song.title, song.artist)
        return providers.flatMap { provider ->
            runCatching { provider.search(request) }.getOrDefault(emptyList())
        }.filter { it.isAuthorizedPlayableSource() }
            .distinctBy { "\${it.providerId}:\${it.recordingId}" }
            .sortedByDescending { matchScore(song.title, song.artist, it) }
    }

    fun loadTimedLyrics(track: SongbookAudioTrack): SongbookTimedLyrics? =
        providers.firstOrNull { it.providerId == track.providerId }
            ?.let { runCatching { it.loadTimedLyrics(track) }.getOrNull() }
            ?.takeIf { it.licensed && it.providerId == track.providerId && it.recordingId == track.recordingId }

    fun matchScore(title: String, artist: String, track: SongbookAudioTrack): Int {
        val titleScore = overlap(tokens(title), tokens(track.title))
        val artistScore = overlap(tokens(artist), tokens(track.artist))
        return ((titleScore * 0.62 + artistScore * 0.38) * 100.0).toInt().coerceIn(0, 100)
    }

    private fun tokens(value: String): Set<String> = Normalizer.normalize(value, Normalizer.Form.NFD)
        .replace(Regex("\\p{M}+"), "")
        .lowercase(Locale.ROOT).replace("ß", "ss")
        .replace(Regex("[^\\p{L}\\p{N}]+"), " ")
        .split(Regex("\\s+")).filter { it.length > 1 }.toSet()

    private fun overlap(a: Set<String>, b: Set<String>): Double {
        if (a.isEmpty() || b.isEmpty()) return 0.0
        return a.intersect(b).size.toDouble() / a.size.coerceAtLeast(b.size).toDouble()
    }
}

/** Accept only provider-supplied timestamps and text-matched lines; never interpolate. */
object SongbookAudioTiming {
    fun align(songLines: List<String>, timed: SongbookTimedLyrics): Map<String, Long> {
        val result = linkedMapOf<String, Long>()
        val used = mutableSetOf<Int>()
        var previousStart = -1L
        songLines.forEachIndexed lineLoop@ { index, rawLine ->
            val wanted = normalize(rawLine)
            if (wanted.length < 3) return@lineLoop
            val best = timed.lines.withIndex().filter { it.index !in used }
                .map { it.index to similarity(wanted, normalize(it.value.text)) }
                .maxByOrNull { it.second } ?: return@lineLoop
            if (best.second < 0.78) return@lineLoop
            val line = timed.lines[best.first]
            if (line.startMs < 0L || line.endMs <= line.startMs || line.startMs < previousStart) return@lineLoop
            used += best.first
            previousStart = line.startMs
            result[index.toString()] = line.startMs
            val songWords = Regex("\\S+").findAll(rawLine).map { it.value }.toList()
            var cursor = 0
            line.words.forEach wordLoop@ { word ->
                if (word.startMs < line.startMs || word.endMs <= word.startMs || word.endMs > line.endMs) return@wordLoop
                val token = normalize(word.text)
                val match = (cursor until songWords.size).firstOrNull { normalize(songWords[it]) == token }
                if (match != null) {
                    result["w_\${index}_\${match}"] = word.startMs
                    cursor = match + 1
                }
            }
        }
        return result
    }

    private fun normalize(value: String): String = Normalizer.normalize(value, Normalizer.Form.NFD)
        .replace(Regex("\\p{M}+"), "").lowercase(Locale.ROOT).replace("ß", "ss")
        .replace(Regex("[^\\p{L}\\p{N}]+"), " ").trim()

    private fun similarity(a: String, b: String): Double {
        if (a == b) return 1.0
        val aa = a.split(Regex("\\s+")).filter { it.length > 1 }.toSet()
        val bb = b.split(Regex("\\s+")).filter { it.length > 1 }.toSet()
        if (aa.isEmpty() || bb.isEmpty()) return 0.0
        return aa.intersect(bb).size.toDouble() / aa.union(bb).size.toDouble()
    }
}
