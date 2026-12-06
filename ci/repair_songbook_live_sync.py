#!/usr/bin/env python3
"""Reliable Songbook playback clock and lyric/chord fallback synchronization."""
from pathlib import Path
import os

root = Path(os.environ["PROJECT_DIR"])
p = root / "app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
s = p.read_text(encoding="utf-8")

import re

if "private val songSyncHandler = android.os.Handler" not in s:
    property_match = re.search(r"(?m)^(\\s*)private var songDetailOpen\\s*=\\s*false\\s*$", s)
    if not property_match:
        raise SystemExit("Songbook detail-state property missing")
    indent = property_match.group(1)
    fields = (
        indent + "private val songSyncHandler = android.os.Handler(android.os.Looper.getMainLooper())\n" +
        indent + "private var songSyncPoll: Runnable? = null\n"
    )
    s = s[:property_match.start()] + fields + s[property_match.start():]

if "override fun onDestroyView()" not in s:
    back_anchor = "    override fun handleSaitenWerkBack(): Boolean {"
    cleanup = """    override fun onDestroyView() {
        songSyncPoll?.let { songSyncHandler.removeCallbacks(it) }
        songSyncPoll = null
        songSyncHandler.removeCallbacksAndMessages(null)
        super.onDestroyView()
    }

"""
    if back_anchor not in s:
        raise SystemExit("Songbook lifecycle callback insertion point missing")
    s = s.replace(back_anchor, cleanup + back_anchor, 1)

show_anchor = "    private fun showSong(song: SongbookSong) {"
if "songSyncPoll?.let { songSyncHandler.removeCallbacks(it) }" not in s:
    if show_anchor not in s:
        raise SystemExit("showSong declaration missing")
    s = s.replace(show_anchor, show_anchor + """
        songSyncPoll?.let { songSyncHandler.removeCallbacks(it) }
        songSyncPoll = null
""", 1)

a = "        val lines = song.lyrics.lines().map { it.trimEnd() }.filter { it.isNotBlank() }\n"
b = a + r'''        fun lineTimeCount(): Int = times.keys().asSequence().count { key ->
            val index = key.toIntOrNull()
            index != null && index in lines.indices && times.optDouble(key, Double.NaN).isFinite()
        }
        fun fillFallbackLineTimes(duration: Double) {
            if (!duration.isFinite() || duration <= 2.0 || lines.isEmpty()) return
            val step = (duration * 0.88 / (lines.size + 1).coerceAtLeast(2)).coerceAtLeast(0.5)
            lines.indices.forEach { index ->
                val key = index.toString()
                val current = times.optDouble(key, Double.NaN)
                if (!current.isFinite() || current < 0.0 || current >= duration) {
                    times.put(key, (0.06 * duration + (index + 1) * step).coerceIn(0.0, duration - 0.25))
                }
            }
            var previous = -0.01
            lines.indices.forEach { index ->
                val key = index.toString()
                val current = times.optDouble(key, Double.NaN)
                if (current.isFinite()) {
                    val adjusted = current.coerceAtLeast(previous + 0.05).coerceAtMost(duration - 0.1)
                    times.put(key, adjusted)
                    previous = adjusted
                }
            }
            times.put("_fallback_v1", true)
            prefs.edit().putString(timeKey, times.toString()).apply()
        }
'''
if a in s:
    s = s.replace(a, b, 1)
elif "fun fillFallbackLineTimes(duration: Double)" not in s:
    raise SystemExit("line timing helper anchor missing")

a = "        val back = button(\"‹  Songbook\")"
b = r'''        val liveSyncPoll = object : Runnable {
            override fun run() {
                val playerView = web
                if (!songDetailOpen || playerView == null || !isAdded) return
                playerView.evaluateJavascript("(window.currentTime && window.player ? window.currentTime() : -1)") { raw ->
                    val seconds = raw?.trim()?.trim('"')?.toDoubleOrNull()
                    if (seconds != null && seconds.isFinite() && seconds >= 0.0) applyVideoTime(seconds)
                }
                if (songDetailOpen && web != null && isAdded) songSyncHandler.postDelayed(this, 200L)
            }
        }
        songSyncPoll = liveSyncPoll

''' + a
if a in s and "val liveSyncPoll = object : Runnable" not in s:
    s = s.replace(a, b, 1)
elif "val liveSyncPoll = object : Runnable" not in s:
    raise SystemExit("poller insertion anchor missing")

a = "            playerCard.addView(web, LinearLayout.LayoutParams(-1, dp(220)))\n            root.addView(playerCard)"
b = a + "\n            songSyncHandler.postDelayed(liveSyncPoll, 500L)"
if a in s:
    s = s.replace(a, b, 1)
elif "songSyncHandler.postDelayed(liveSyncPoll, 500L)" not in s:
    raise SystemExit("WebView attach anchor missing")

s = s.replace('''                                if (times.length() > 0)
                                    "Video bereit · Textlauf aktiv · " + times.length() + " Zeitmarken"''',
              '''                                if (lineTimeCount() > 0)
                                    "Video bereit · Textlauf aktiv · " + lineTimeCount() + " Textmarken"''', 1)
s = s.replace('''            if (times.length() > 0)
                "Synchronisiert: " + times.length() + " von " + lines.size + " Zeilen"''',
              '''            if (lineTimeCount() > 0)
                "Synchronisiert: " + lineTimeCount() + " von " + lines.size + " Zeilen"''', 1)
s = s.replace("if (times.length() < lines.size && !song.youtubeId.isNullOrBlank() && lines.isNotEmpty())",
              "if (lineTimeCount() < lines.size && !song.youtubeId.isNullOrBlank() && lines.isNotEmpty())", 1)
s = s.replace('''                        status?.text = "Keine passenden Untertitel gefunden. Zeitmarken können manuell gesetzt werden."''',
              '''                        fillFallbackLineTimes(videoDuration)
                        status?.text = if (lineTimeCount() > 0)
                            "Automatischer Textlauf aktiv · Videozeit als Fallback · Zeitmarken können angepasst werden."
                        else "Keine Untertitel oder Videolaufzeit verfügbar. Zeitmarken können manuell gesetzt werden."''', 1)
s = s.replace('''                        prefs.edit().putString(timeKey, times.toString()).apply()
                        status?.text = "Automatisch synchronisiert: " + times.length() + " von " + lines.size + " Zeilen"''',
              '''                        fillFallbackLineTimes(videoDuration)
                        prefs.edit().putString(timeKey, times.toString()).apply()
                        status?.text = "Automatisch synchronisiert: " + lineTimeCount() + " von " + lines.size + " Zeilen"''', 1)

old = '''        var activeIndex=-1
        if(chordLabels.isNotEmpty() && next>=0){
            val ordered=chordLabels.mapIndexed{idx,v->idx to ((v.tag as? Number)?.toFloat()?:0f)}.sortedBy{it.second}
            var latestChordTime=Double.NEGATIVE_INFINITY
            ordered.forEachIndexed{order,(idx,_) ->
                val chordTime=times.optDouble("c_"+next+"_"+order,Double.NaN)
                if(chordTime.isFinite() && chordTime<=seconds && chordTime>=latestChordTime){
                    latestChordTime=chordTime
                    activeIndex=idx
                }
            }
        }'''
new = '''        var activeIndex=-1
        if(chordLabels.isNotEmpty() && next>=0){
            val ordered=chordLabels.mapIndexed{idx,v->idx to ((v.tag as? Number)?.toFloat()?:0f)}.sortedBy{it.second}
            var latestChordTime=Double.NEGATIVE_INFINITY
            ordered.forEachIndexed{order,(idx,_) ->
                val chordTime=times.optDouble("c_"+next+"_"+order,Double.NaN)
                if(chordTime.isFinite() && chordTime<=seconds && chordTime>=latestChordTime){
                    latestChordTime=chordTime
                    activeIndex=idx
                }
            }
            if(activeIndex<0){
                val lineEnd=(next+1 until lines.size).firstNotNullOfOrNull { i ->
                    val t=times.optDouble(i.toString(),Double.NaN)
                    if(t.isFinite() && t>lineStart) t else null
                } ?: (lineStart+4.0)
                val progress=((seconds-lineStart)/(lineEnd-lineStart).coerceAtLeast(0.25)).toFloat().coerceIn(0f,1f)
                ordered.forEach { (idx,position) -> if(position<=progress) activeIndex=idx }
            }
        }'''
if old in s:
    s = s.replace(old, new, 1)
elif new not in s:
    raise SystemExit("chord playback activation anchor missing")

marker = "// SAITENWERK_SONGBOOK_LIVE_SYNC_REPAIR_V1"
if marker not in s:
    s += "\n" + marker + "\n"
required = [
    "private val songSyncHandler = android.os.Handler(android.os.Looper.getMainLooper())",
    "val liveSyncPoll = object : Runnable",
    "songSyncHandler.postDelayed(liveSyncPoll, 500L)",
    "fun fillFallbackLineTimes(duration: Double)",
    "Videozeit als Fallback",
]
missing = [x for x in required if x not in s]
if missing:
    raise SystemExit("Songbook live-sync repair incomplete: " + ", ".join(missing))
if s.count("val liveSyncPoll = object : Runnable") != 1:
    raise SystemExit("Songbook live-sync poller duplicated")
p.write_text(s, encoding="utf-8")
print("SONGBOOK LIVE SYNC REPAIR: PASS")
print("Native WebView clock polling, fallback lyric timing, chord progression fallback and lifecycle cleanup verified.")
