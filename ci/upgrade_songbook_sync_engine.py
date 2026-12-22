#!/usr/bin/env python3
"""Replace duplicate polling/jumpy lyric scrolling with one timestamp-driven sync clock."""
from pathlib import Path
import os

root = Path(os.environ["PROJECT_DIR"])
p = root / "app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
s = p.read_text(encoding="utf-8")
marker = "SAITENWERK_SONGBOOK_SYNC_ENGINE_V2"
if marker in s:
    print("SONGBOOK-SYNC-ENGINE: already applied")
    raise SystemExit(0)

# The IFrame API callback is the only playback clock. The former 250 ms
# evaluateJavascript poll raced the WebView timer and emitted duplicate frames.
poll_start = s.find("        val liveSyncPoll = object : Runnable {")
poll_end = s.find("\n\n    }\n\n    private fun songbookSyncedYoutubeHtml", poll_start)
if poll_start < 0 or poll_end < 0:
    raise SystemExit("FEHLER: Live-Sync-Poller-Anker nicht eindeutig.")
s = s[:poll_start] + "        // SAITENWERK_SYNC_SINGLE_CLOCK_V2: YouTube IFrame callbacks are the only video clock.\n" + s[poll_end:]

anchor = '''        fun scrollToSongLine(index: Int) {
            if (index !in rows.indices) return
            scroll.post {
                val contentTop = (lyricsContainer?.top ?: 0) + rows[index].top
                scroll.smoothScrollTo(0, (contentTop - scroll.height / 3).coerceAtLeast(0))
            }
        }
'''
if s.count(anchor) != 1:
    raise SystemExit("FEHLER: scrollToSongLine-Anker nicht eindeutig.")
replacement = anchor.replace(
    """        fun scrollToSongLine(index: Int) {
            if (index !in rows.indices) return
            scroll.post {
""",
    """        // Keep the Songbook page fixed behind the full-screen playback overlay.
        var playbackOverlayActive = false
        fun scrollToSongLine(index: Int) {
            if (playbackOverlayActive || index !in rows.indices) return
            scroll.post {
                if (playbackOverlayActive) return@post
"""
) + r'''
        // One timeline drives active lyrics, word highlighting, chords and the viewport.
        // Only stored/verified timestamps are anchors; no guessed video-duration timing is added.
        fun updateSmoothAutoScroll(videoSeconds: Double) {
            if (playbackOverlayActive || !autoScroll || !videoSeconds.isFinite() || rows.isEmpty() || scroll.height <= 0) return
            val anchors = lines.indices.mapNotNull { index ->
                val value = playbackTimes.optDouble(index.toString(), Double.NaN)
                if (value.isFinite() && value >= 0.0 && index in rows.indices) index to value else null
            }.sortedWith(compareBy<Pair<Int, Double>> { it.second }.thenBy { it.first })
            if (anchors.isEmpty()) return

            fun targetY(index: Int): Float {
                val contentTop = (lyricsContainer?.top ?: 0) + rows[index].top
                return (contentTop - scroll.height / 3).coerceAtLeast(0).toFloat()
            }

            val first = anchors.first()
            val last = anchors.last()
            val target = when {
                videoSeconds <= first.second -> targetY(first.first)
                videoSeconds >= last.second -> targetY(last.first)
                else -> {
                    val rightIndex = anchors.indexOfFirst { it.second > videoSeconds }
                    if (rightIndex <= 0) targetY(first.first) else {
                        val left = anchors[rightIndex - 1]
                        val right = anchors[rightIndex]
                        val span = (right.second - left.second).coerceAtLeast(0.001)
                        val fraction = ((videoSeconds - left.second) / span).toFloat().coerceIn(0f, 1f)
                        val from = targetY(left.first)
                        val to = targetY(right.first)
                        from + (to - from) * fraction
                    }
                }
            }
            // Direct frame-position update avoids overlapping smoothScrollTo animations.
            scroll.scrollTo(0, target.toInt())
        }
'''
s = s.replace(anchor, replacement, 1)

old = '''            if (autoScroll && activeLine in rows.indices && activeLine != previousLine) {
                val targetLine = activeLine
                scroll.post {
                    if (autoScroll && targetLine == songbookActiveLine && targetLine in rows.indices) {
                        scrollToSongLine(targetLine)
                    }
                }
            }
'''
if s.count(old) != 1:
    raise SystemExit("FEHLER: Auto-Scroll-Block nicht eindeutig gefunden.")
s = s.replace(old, "            if (autoScroll) updateSmoothAutoScroll(seconds)\n", 1)

old_callback = '''                    fun onTime(seconds: Double) {
                        activity?.runOnUiThread { if (!localPlaybackActive) applyVideoTime(seconds) }
                    }
'''
new_callback = '''                    fun onTime(seconds: Double) {
                        if (!songSyncActive || !seconds.isFinite() || seconds < 0.0) return
                        activity?.runOnUiThread {
                            if (songSyncActive && isAdded && !localPlaybackActive) applyVideoTime(seconds)
                        }
                    }
'''
if s.count(old_callback) != 1:
    raise SystemExit("FEHLER: YouTube onTime-Bridge nicht eindeutig gefunden.")
s = s.replace(old_callback, new_callback, 1)
if s.count("                    },200);") != 1:
    raise SystemExit("FEHLER: YouTube-Zeitgeber nicht eindeutig gefunden.")
s = s.replace("                    },200);", "                    },80);", 1)

old_seek = '''            web?.evaluateJavascript(
                "window.seekTo && window.seekTo(" + times.optDouble(index.toString(), 0.0) + ");",
                null
            )
'''
new_seek = '''            val exactTime = playbackTimes.optDouble(index.toString(), Double.NaN)
            val previousAnchor = (0 until index).mapNotNull { anchorIndex ->
                val value = playbackTimes.optDouble(anchorIndex.toString(), Double.NaN)
                if (value.isFinite() && value >= 0.0) value else null
            }.lastOrNull()
            val nextAnchor = (index + 1 until lines.size).mapNotNull { anchorIndex ->
                val value = playbackTimes.optDouble(anchorIndex.toString(), Double.NaN)
                if (value.isFinite() && value >= 0.0) value else null
            }.firstOrNull()
            val seekTime = exactTime.takeIf { it.isFinite() && it >= 0.0 } ?: previousAnchor ?: nextAnchor
            if (seekTime != null) {
                web?.evaluateJavascript("window.seekTo && window.seekTo(" + seekTime + ");", null)
            } else {
                status?.text = "Für dieses Lied sind noch keine YouTube-Zeitmarken vorhanden."
            }
'''
if s.count(old_seek) != 1:
    raise SystemExit("FEHLER: Songzeilen-Seek-Anker nicht eindeutig.")
s = s.replace(old_seek, new_seek, 1)

blur_anchor = "        fun setSongbookPlaybackBackgroundBlur(enabled: Boolean) {\\n"
if s.count(blur_anchor) != 1:
    raise SystemExit("FEHLER: Blur-Lifecycle für den statischen Songbook-Hintergrund fehlt oder ist nicht eindeutig.")
s = s.replace(blur_anchor, blur_anchor + "            playbackOverlayActive = enabled\\n", 1)
if "setSongbookPlaybackBackgroundBlur(true)" not in s or "setSongbookPlaybackBackgroundBlur(false)" not in s:
    raise SystemExit("FEHLER: Playback-Overlay aktiviert/deaktiviert den Hintergrundschutz nicht.")

s += "\n// " + marker + "\n// SAITENWERK_STATIC_BACKGROUND_PLAYBACK_V1\n"
required = [
    "fun updateSmoothAutoScroll(videoSeconds: Double)",
    "sortedWith(compareBy<Pair<Int, Double>>",
    "scroll.scrollTo(0, target.toInt())",
    "if (!songSyncActive || !seconds.isFinite() || seconds < 0.0) return",
    "},80);",
    "val seekTime = exactTime.takeIf",
    "var playbackOverlayActive = false",
    "if (playbackOverlayActive || index !in rows.indices) return",
    "if (playbackOverlayActive) return@post",
    "if (playbackOverlayActive || !autoScroll",
    "playbackOverlayActive = enabled",
    "SAITENWERK_STATIC_BACKGROUND_PLAYBACK_V1",
    "// SAITENWERK_SYNC_SINGLE_CLOCK_V2",
]
missing = [item for item in required if item not in s]
if missing:
    raise SystemExit("FEHLER: Sync-Engine unvollständig: " + ", ".join(missing))
if "val liveSyncPoll = object : Runnable" in s:
    raise SystemExit("FEHLER: Der konkurrierende WebView-Poller ist weiterhin vorhanden.")
p.write_text(s, encoding="utf-8")
print("SONGBOOK-SYNC-ENGINE-V2: PASS – ein YouTube-Zeitgeber, echte Zeitmarken, interpolierter kontinuierlicher Auto-Scroll, Seek ohne 0:00-Fallback.")
