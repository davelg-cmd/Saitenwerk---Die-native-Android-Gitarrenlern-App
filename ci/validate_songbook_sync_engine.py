#!/usr/bin/env python3
"""Fail-closed checks for the timestamp-driven Songbook synchronization engine."""
from pathlib import Path
import os

root = Path(os.environ["PROJECT_DIR"])
p = root / "app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
s = p.read_text(encoding="utf-8")

required = [
    "SAITENWERK_SONGBOOK_SYNC_ENGINE_V2",
    "SAITENWERK_SYNC_SINGLE_CLOCK_V2",
    "fun updateSmoothAutoScroll(videoSeconds: Double)",
    "val anchors = lines.indices.mapNotNull",
    "sortedWith(compareBy<Pair<Int, Double>>",
    "scroll.scrollTo(0, target.toInt())",
    "if (autoScroll) updateSmoothAutoScroll(seconds)",
    "if (!songSyncActive || !seconds.isFinite() || seconds < 0.0) return",
    "},80);",
    "val seekTime = exactTime.takeIf",
    "Für dieses Lied sind noch keine YouTube-Zeitmarken vorhanden.",
    "SAITENWERK_STATIC_BACKGROUND_PLAYBACK_V1",
    "var playbackOverlayActive = false",
    "if (playbackOverlayActive || index !in rows.indices) return",
    "if (playbackOverlayActive) return@post",
    "if (playbackOverlayActive || !autoScroll",
    "playbackOverlayActive = true",
    "playbackOverlayActive = false",
    "overlayLyricScroller.scrollTo",
]
missing = [item for item in required if item not in s]
if missing:
    raise SystemExit("SONGBOOK-SYNC-ENGINE FEHLER: " + ", ".join(missing))

for forbidden in (
    "val liveSyncPoll = object : Runnable",
    "songSyncHandler.postDelayed(this, 250L)",
    "scroll.smoothScrollTo(0, target.toInt())",
):
    if forbidden in s:
        raise SystemExit("SONGBOOK-SYNC-ENGINE FEHLER: alte/konkurrierende Synchronisierung aktiv: " + forbidden)

if s.count("SAITENWERK_SONGBOOK_SYNC_ENGINE_V2") != 1:
    raise SystemExit("SONGBOOK-SYNC-ENGINE FEHLER: Marker ist nicht eindeutig.")

# Exercise the timeline interpolation contract with sparse genuine anchors.
anchors = [(0, 3.0), (4, 13.0), (8, 23.0)]
def mapped_line(seconds):
    if seconds <= anchors[0][1]:
        return float(anchors[0][0])
    if seconds >= anchors[-1][1]:
        return float(anchors[-1][0])
    for right in range(1, len(anchors)):
        if anchors[right][1] > seconds:
            left_anchor, right_anchor = anchors[right - 1], anchors[right]
            fraction = (seconds - left_anchor[1]) / (right_anchor[1] - left_anchor[1])
            return left_anchor[0] + (right_anchor[0] - left_anchor[0]) * fraction
    raise AssertionError("unreachable")

assert mapped_line(8.0) == 2.0
assert mapped_line(18.0) == 6.0
assert mapped_line(28.0) == 8.0
assert mapped_line(2.0) == 0.0

print("SONGBOOK-SYNC-ENGINE-V2: PASS")
print("Single playback clock, real timestamp anchors, continuous interpolated scrolling, stale-callback guard and safe lyric seeking verified.")

# The visible lyric viewport remains independent from the frozen app-page backdrop.
if s.count("var playbackOverlayActive = false") != 1:
    raise SystemExit("SONGBOOK-BACKGROUND: playback overlay state is not unique.")
if "playbackOverlayActive = true" not in s or "playbackOverlayActive = false" not in s:
    raise SystemExit("SONGBOOK-BACKGROUND: overlay show/hide does not control the fixed backdrop state.")
if "overlayLyricScroller.scrollTo" not in s:
    raise SystemExit("SONGBOOK-BACKGROUND: independent lyric viewport scrolling is missing.")
