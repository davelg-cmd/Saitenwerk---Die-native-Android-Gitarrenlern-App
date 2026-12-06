#!/usr/bin/env python3
"""Repair Songbook playback clock polling and lyric/chord refresh."""
from pathlib import Path
import os
import re

root = Path(os.environ["PROJECT_DIR"])
p = root / "app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
s = p.read_text(encoding="utf-8")

class_anchor = "class SongbookFragment : Fragment() {"
if "private val songSyncHandler = android.os.Handler" not in s:
    if class_anchor not in s:
        raise SystemExit("SongbookFragment class declaration missing")
    s = s.replace(class_anchor, class_anchor + """
    private val songSyncHandler = android.os.Handler(android.os.Looper.getMainLooper())
    private var songSyncPoll: Runnable? = null
    private var songSyncActive = false
""", 1)

if "override fun onDestroyView()" not in s:
    anchor = "    override fun onCreateView("
    cleanup = """    override fun onDestroyView() {
        songSyncActive = false
        songSyncPoll?.let { songSyncHandler.removeCallbacks(it) }
        songSyncPoll = null
        songSyncHandler.removeCallbacksAndMessages(null)
        super.onDestroyView()
    }

"""
    if anchor not in s:
        raise SystemExit("Songbook onCreateView anchor missing")
    s = s.replace(anchor, cleanup + anchor, 1)

show_anchor = "    private fun showSong(song: SongbookSong) {"
if show_anchor not in s:
    raise SystemExit("Songbook showSong anchor missing")
if "songSyncActive = true" not in s:
    s = s.replace(show_anchor, show_anchor + """
        songSyncPoll?.let { songSyncHandler.removeCallbacks(it) }
        songSyncPoll = null
        songSyncActive = true
""", 1)

home_anchor = "    private fun buildHome() {"
if home_anchor in s and "songSyncActive = false" not in s:
    s = s.replace(home_anchor, home_anchor + """
        songSyncActive = false
        songSyncPoll?.let { songSyncHandler.removeCallbacks(it) }
        songSyncPoll = null
""", 1)

if "fun lineTimeCount(): Int" not in s:
    lines_match = re.search(r"(?m)^([ \t]*)val lines\s*=\s*song\.lyrics\.lines\(\).*?$", s)
    if not lines_match:
        raise SystemExit("Songbook lyric lines declaration missing")
    indent = lines_match.group(1)
    helper = "\n" + indent + """fun lineTimeCount(): Int = times.keys().asSequence().count { key ->
""" + indent + """    val index = key.toIntOrNull()
""" + indent + """    index != null && index in lines.indices && times.optDouble(key, Double.NaN).isFinite()
""" + indent + """}
"""
    s = s[:lines_match.end()] + helper + s[lines_match.end():]

if "// SONGBOOK_SYNC_STOP_ON_HOME" not in s:
    home_anchor = "    private fun buildHome() {"
    if home_anchor not in s:
        raise SystemExit("Songbook buildHome anchor missing")
    s = s.replace(home_anchor, home_anchor + """
        songSyncActive = false
        songSyncPoll?.let { songSyncHandler.removeCallbacks(it) }
        songSyncPoll = null
        // SONGBOOK_SYNC_STOP_ON_HOME
""", 1)

if "val liveSyncPoll = object : Runnable" not in s:
    show_start = s.find(show_anchor)
    next_method = s.find("\n    private fun ", show_start + len(show_anchor))
    if show_start < 0 or next_method < 0:
        raise SystemExit("Songbook showSong end boundary missing")
    show_chunk = s[show_start:next_method]
    close = show_chunk.rfind("\n    }")
    if close < 0:
        raise SystemExit("Songbook showSong closing brace missing")
    poller = """
        val liveSyncPoll = object : Runnable {
            override fun run() {
                val playerView = web
                if (!songSyncActive || playerView == null || !isAdded) return
                playerView.evaluateJavascript("(window.player && typeof player.getCurrentTime==='function' ? String(player.getCurrentTime()) : '-1')") { raw ->
                    val seconds = raw?.trim()?.trim('"')?.toDoubleOrNull()
                    if (seconds != null && seconds.isFinite() && seconds >= 0.0) {
                        applyVideoTime(seconds)
                    }
                }
                if (songSyncActive && web != null && isAdded) songSyncHandler.postDelayed(this, 250L)
            }
        }
        songSyncPoll = liveSyncPoll
        songSyncHandler.postDelayed(liveSyncPoll, 500L)
"""
    insert_at = show_start + close
    s = s[:insert_at] + poller + s[insert_at:]

s = s.replace('times.length() + " Zeitmarken"', 'lineTimeCount() + " Textmarken"')
s = s.replace('times.length() + " von " + lines.size + " Zeilen"', 'lineTimeCount() + " von " + lines.size + " Zeilen"')


# Keep estimated playback timing separate from exact, persisted subtitle timestamps.
show_start = s.find(show_anchor)
show_end = s.find("\n    private fun ", show_start + len(show_anchor))
show_chunk = s[show_start:show_end]
if "val playbackTimes = org.json.JSONObject(times.toString())" not in show_chunk:
    helper_end = re.search(r"(?m)^([ \t]*)}\s*$", show_chunk[show_chunk.find("fun lineTimeCount(): Int"):])
    helper_start = show_chunk.find("fun lineTimeCount(): Int")
    if helper_start < 0 or helper_end is None:
        raise SystemExit("Songbook lineTimeCount helper boundary missing")
    insert_at = helper_start + helper_end.end()
    show_chunk = show_chunk[:insert_at] + "\n        val playbackTimes = org.json.JSONObject(times.toString())" + show_chunk[insert_at:]

apply_start = show_chunk.find("fun applyVideoTime(seconds: Double) {")
apply_end = show_chunk.find("\n        }", apply_start)
if apply_start < 0 or apply_end < 0:
    raise SystemExit("Songbook applyVideoTime block missing")
apply_chunk = show_chunk[apply_start:apply_end]
apply_chunk = apply_chunk.replace("updateSongbookLine(seconds, times,", "updateSongbookLine(seconds, playbackTimes,")
apply_chunk = apply_chunk.replace(
    'val chord = karaokeChords.lastOrNull { it.line==activeLine && it.position<=fraction }\\n                currentChord.text = if(chord==null) "AKKORD JETZT: —" else "AKKORD JETZT: " + chord.name\\n                chordDiagram.setChord(chord?.name ?: chordMap.optString(activeLine.toString()).substringBefore(" · ").trim())',
    ''
)
apply_chunk = apply_chunk.replace('times.optDouble(activeLine.toString(), seconds)', 'playbackTimes.optDouble(activeLine.toString(), seconds)')
apply_chunk = apply_chunk.replace('if(times.has(idx.toString())) times.optDouble(idx.toString())', 'if(playbackTimes.has(idx.toString())) playbackTimes.optDouble(idx.toString())')
apply_chunk = apply_chunk.replace(
    'currentChord.text = if(chord==null) "AKKORD JETZT: —" else "AKKORD JETZT: " + chord.name',
    'currentChord.text = if(chord==null) "AKKORD JETZT: —" else "AKKORD JETZT: " + chord.name\n                chordDiagram.setChord(chord?.name ?: chordMap.optString(activeLine.toString()).substringBefore(" · ").trim())'
)
show_chunk = show_chunk[:apply_start] + apply_chunk + show_chunk[apply_end:]

# Re-run caption alignment when word-level timings are missing, even if line starts exist.
show_chunk = show_chunk.replace(
    "if (times.length() < lines.size && !song.youtubeId.isNullOrBlank() && lines.isNotEmpty()) {",
    "if ((lineTimeCount() < lines.size || times.keys().asSequence().none { it.startsWith(\"w_\") }) && !song.youtubeId.isNullOrBlank() && lines.isNotEmpty()) {"
)

# If captions do not yield line timestamps, use video duration for a visible estimated fallback.
onready_anchor = 'if(duration.isFinite() && duration > 0.0) videoDuration=duration'
if onready_anchor not in show_chunk:
    raise SystemExit("Songbook onReady duration anchor missing")
show_chunk = show_chunk.replace(onready_anchor, onready_anchor + '''
                            if (lineTimeCount() == 0 && videoDuration > 0.0 && lines.isNotEmpty()) {
                                playbackTimes.keys().asSequence().filter { it.toIntOrNull() != null }.toList().forEach { playbackTimes.remove(it) }
                                lines.indices.forEach { index -> playbackTimes.put(index.toString(), videoDuration * index.toDouble() / lines.size.toDouble()) }
                            }''', 1)
show_chunk = show_chunk.replace(
    '"Video bereit · warte auf Wiedergabe"',
    '"Video bereit · geschätzter Textlauf aktiv"'
)
show_chunk = show_chunk.replace(
    'if (times.length() > 0)\n                                    "Video bereit · Textlauf aktiv · " + lineTimeCount() + " Textmarken"\n                                else\n                                    "Video bereit · geschätzter Textlauf aktiv"',
    'if (lineTimeCount() > 0)\n                                    "Video bereit · Textlauf aktiv · " + lineTimeCount() + " Textmarken"\n                                else if (videoDuration > 0.0)\n                                    "Video bereit · geschätzter Textlauf aktiv"\n                                else\n                                    "Video bereit · warte auf Wiedergabe"'
)

# When exact subtitle alignment arrives, replace the temporary estimated clock.
auto_anchor = 'prefs.edit().putString(timeKey, times.toString()).apply()'
auto_pos = show_chunk.find(auto_anchor, show_chunk.find("autoAlignLyricsFromYoutube"))
if auto_pos >= 0:
    after = auto_pos + len(auto_anchor)
    sync_copy = '''
                        playbackTimes.keys().asSequence().filter { it.toIntOrNull() != null }.toList().forEach { playbackTimes.remove(it) }
                        times.keys().asSequence().filter { key -> key.toIntOrNull() != null && key.toInt() in lines.indices }.forEach { key -> playbackTimes.put(key, times.optDouble(key)) }'''
    show_chunk = show_chunk[:after] + sync_copy + show_chunk[after:]

s = s[:show_start] + show_chunk + s[show_end:]


# Preserve word-level subtitle timestamps and chord timestamps in the live playback clock.
auto_align_anchor = '''                        result.put("c_"+lineIndex+"_"+chordIndex,chordTime)
                    }
                    cursor=maxOf(cursor,bestEnd)'''
auto_align_replacement = '''                        result.put("c_"+lineIndex+"_"+chordIndex,chordTime)
                    }
                    bestWordMatches.forEach { (wordIndex, captionIndex) ->
                        if (captionIndex in spoken.indices) result.put("w_"+lineIndex+"_"+wordIndex, spoken[captionIndex].time)
                    }
                    cursor=maxOf(cursor,bestEnd)'''
if auto_align_anchor in s:
    s = s.replace(auto_align_anchor, auto_align_replacement, 1)
elif 'result.put("w_"+lineIndex+"_"+wordIndex' not in s:
    raise SystemExit("Songbook word timestamp insertion anchor missing")

# Copy all exact chord/word timing keys, not only numeric line-start keys.
numeric_copy = 'times.keys().asSequence().filter { key -> key.toIntOrNull() != null && key.toInt() in lines.indices }.forEach { key -> playbackTimes.put(key, times.optDouble(key)) }'
if numeric_copy in s:
    s = s.replace(numeric_copy, numeric_copy + '''
                        times.keys().asSequence().filter { it.startsWith("c_") || it.startsWith("w_") }.forEach { key -> playbackTimes.put(key, times.optDouble(key)) }''', 1)
else:
    raise SystemExit("Songbook playback timestamp copy anchor missing")

# Highlight each word at its own caption timestamp; retain the estimate only when word times are unavailable.
old_highlight = '''                var remainingPlayedChars = (lyricViews.sumOf { it.text.length } * fraction).toInt()
                lyricViews.forEach { lyricView ->
                    val plainText = lyricView.text.toString()
                    val playedChars = remainingPlayedChars.coerceIn(0, plainText.length)
                    val karaokeText = android.text.SpannableString(plainText)
                    if (playedChars > 0) karaokeText.setSpan(
                        android.text.style.ForegroundColorSpan(Color.rgb(255, 190, 112)),
                        0, playedChars, android.text.Spanned.SPAN_EXCLUSIVE_EXCLUSIVE
                    )
                    lyricView.text = karaokeText
                    remainingPlayedChars = (remainingPlayedChars - plainText.length).coerceAtLeast(0)
                }'''
new_highlight = '''                val cleanLine = lines[activeLine].replaceFirst(Regex("""^\\[\\[CHORDS:[^]]+]]"""), "")
                val timedWords = Regex("\\\\S+").findAll(cleanLine).mapNotNull { match ->
                    val normalized = match.value.lowercase(java.util.Locale.ROOT)
                        .replace("ß", "ss").replace(Regex("[^\\\\p{L}\\\\p{N}]"), "")
                    if (normalized.length <= 1) null else {
                        val wordIndex = Regex("\\\\S+").findAll(cleanLine).takeWhile { it.range.first < match.range.first }
                            .count { it.value.lowercase(java.util.Locale.ROOT).replace("ß", "ss").replace(Regex("[^\\\\p{L}\\\\p{N}]"), "").length > 1 }
                        val wordTime = playbackTimes.optDouble("w_" + activeLine + "_" + wordIndex, Double.NaN)
                        if (wordTime.isFinite()) match.range to wordTime else null
                    }
                }.toList()
                var globalOffset = 0
                var remainingPlayedChars = (lyricViews.sumOf { it.text.length } * fraction).toInt()
                lyricViews.forEach { lyricView ->
                    val plainText = lyricView.text.toString()
                    val karaokeText = android.text.SpannableString(plainText)
                    if (timedWords.isNotEmpty()) {
                        timedWords.forEach { (range, wordTime) ->
                            val start = maxOf(range.first, globalOffset) - globalOffset
                            val end = minOf(range.last + 1, globalOffset + plainText.length) - globalOffset
                            if (wordTime <= seconds && start < end) karaokeText.setSpan(
                                android.text.style.ForegroundColorSpan(Color.rgb(255, 190, 112)),
                                start, end, android.text.Spanned.SPAN_EXCLUSIVE_EXCLUSIVE
                            )
                        }
                    } else {
                        val playedChars = remainingPlayedChars.coerceIn(0, plainText.length)
                        if (playedChars > 0) karaokeText.setSpan(
                            android.text.style.ForegroundColorSpan(Color.rgb(255, 190, 112)),
                            0, playedChars, android.text.Spanned.SPAN_EXCLUSIVE_EXCLUSIVE
                        )
                        remainingPlayedChars = (remainingPlayedChars - plainText.length).coerceAtLeast(0)
                    }
                    lyricView.text = karaokeText
                    globalOffset += plainText.length
                }'''
if old_highlight in s:
    s=s.replace(old_highlight,new_highlight,1)
elif 'val timedWords = Regex' not in s:
    raise SystemExit("Songbook karaoke highlight block missing")

# Keep manual corrections in the live clock immediately.
manual_anchor = 'times.put(index.toString(), seconds)'
if manual_anchor in s:
    s=s.replace(manual_anchor, manual_anchor + '\n                    playbackTimes.put(index.toString(), seconds)',1)

# Animate chord labels by their stored in-line position even when word-level chord timestamps are absent.
old_chord_loop = '''            ordered.forEachIndexed{order,(idx,_) ->
                val chordTime=times.optDouble("c_"+next+"_"+order,Double.NaN)
                if(chordTime.isFinite() && chordTime<=seconds && chordTime>=latestChordTime){
                    latestChordTime=chordTime
                    activeIndex=idx
                }
            }'''
new_chord_loop = '''            val lineEnd = if (nextTime.isFinite() && nextTime > lineStart) nextTime else lineStart + 4.0
            val lineProgress = ((seconds - lineStart) / (lineEnd - lineStart).coerceAtLeast(0.25)).toFloat().coerceIn(0f, 1f)
            ordered.forEachIndexed{order,(idx,position) ->
                val chordTime=times.optDouble("c_"+next+"_"+order,Double.NaN)
                if(chordTime.isFinite() && chordTime<=seconds && chordTime>=latestChordTime){
                    latestChordTime=chordTime
                    activeIndex=idx
                } else if (!chordTime.isFinite() && position <= lineProgress) {
                    activeIndex=idx
                }
            }'''
if old_chord_loop in s:
    s = s.replace(old_chord_loop, new_chord_loop, 1)
elif new_chord_loop not in s:
    raise SystemExit("Songbook chord progression anchor missing")


marker = "// SAITENWERK_SONGBOOK_LIVE_SYNC_REPAIR_V2"
if marker not in s:
    s += "\n" + marker + "\n"
required = [
    "private val songSyncHandler = android.os.Handler(android.os.Looper.getMainLooper())",
    "val liveSyncPoll = object : Runnable",
    "songSyncHandler.postDelayed(liveSyncPoll, 500L)",
    "applyVideoTime(seconds)",
    "fun lineTimeCount(): Int",
    'result.put("w_"+lineIndex+"_"+wordIndex',
    'times.keys().asSequence().filter { it.startsWith("c_") || it.startsWith("w_") }',
    "val timedWords = Regex",
]
missing = [item for item in required if item not in s]
if missing:
    raise SystemExit("Songbook sync repair incomplete: " + ", ".join(missing))
if s.count("val liveSyncPoll = object : Runnable") != 1:
    raise SystemExit("Songbook sync poller is not unique")
p.write_text(s, encoding="utf-8")
print("SONGBOOK LIVE SYNC REPAIR V2: PASS")
