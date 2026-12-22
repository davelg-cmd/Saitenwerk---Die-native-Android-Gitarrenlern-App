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
replacement = r'''
        // The playback overlay owns the only moving lyric viewport.
        // Keep the underlying Songbook page and app navigation stationary.
        fun scrollToSongLine(index: Int) {
            // Intentionally no-op: never scroll the background page during playback.
        }

        fun updateSmoothAutoScroll(videoSeconds: Double) {
            // Intentionally no-op: refreshPlaybackOverlay scrolls only overlayLyricScroller.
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
s = s.replace(old, "            if (autoScroll) updateSmoothAutoScroll(seconds)\n            if (playbackOverlay.isShowing) refreshPlaybackOverlay()\n", 1)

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

# Playback overlay lifecycle remains owned by the UI; the sync engine only refreshes its lyric viewport.
s += "\n// " + marker + "\n// SAITENWERK_STATIC_BACKGROUND_PLAYBACK_V2\n"
required = [
    "fun updateSmoothAutoScroll(videoSeconds: Double)",
    "fun scrollToSongLine(index: Int)",
    "if (playbackOverlay.isShowing) refreshPlaybackOverlay()",
    "SAITENWERK_STATIC_BACKGROUND_PLAYBACK_V2",
    "if (!songSyncActive || !seconds.isFinite() || seconds < 0.0) return",
    "},80);",
    "val seekTime = exactTime.takeIf",
    "// SAITENWERK_SYNC_SINGLE_CLOCK_V2",
]
missing = [item for item in required if item not in s]
if missing:
    raise SystemExit("FEHLER: Sync-Engine unvollständig: " + ", ".join(missing))
if "val liveSyncPoll = object : Runnable" in s:
    raise SystemExit("FEHLER: Der konkurrierende WebView-Poller ist weiterhin vorhanden.")
p.write_text(s, encoding="utf-8")
print("SONGBOOK-SYNC-ENGINE-V2: PASS – ein YouTube-Zeitgeber, echte Zeitmarken, Overlay-only Liedtext-Scroll, Seek ohne 0:00-Fallback.")
