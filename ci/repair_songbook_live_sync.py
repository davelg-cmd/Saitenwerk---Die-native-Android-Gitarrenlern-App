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
                        updateSongbookLine(seconds, times, chordMap, lines, rows, scroll, status, currentChord, chordDiagram)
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

marker = "// SAITENWERK_SONGBOOK_LIVE_SYNC_REPAIR_V2"
if marker not in s:
    s += "\n" + marker + "\n"
required = [
    "private val songSyncHandler = android.os.Handler(android.os.Looper.getMainLooper())",
    "val liveSyncPoll = object : Runnable",
    "songSyncHandler.postDelayed(liveSyncPoll, 500L)",
    "updateSongbookLine(seconds, times, lines, lineViews, scroll, status)",
    "fun lineTimeCount(): Int",
]
missing = [item for item in required if item not in s]
if missing:
    raise SystemExit("Songbook sync repair incomplete: " + ", ".join(missing))
if s.count("val liveSyncPoll = object : Runnable") != 1:
    raise SystemExit("Songbook sync poller is not unique")
p.write_text(s, encoding="utf-8")
print("SONGBOOK LIVE SYNC REPAIR V2: PASS")
