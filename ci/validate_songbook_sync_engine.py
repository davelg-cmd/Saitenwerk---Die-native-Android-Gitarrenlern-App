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
    "if (autoScroll) updateSmoothAutoScroll(seconds)",
    "if (!songSyncActive || !seconds.isFinite() || seconds < 0.0) return",
    "},80);",
    "val seekTime = exactTime.takeIf",
    "Für dieses Lied sind noch keine YouTube-Zeitmarken vorhanden.",
    "SAITENWERK_STATIC_BACKGROUND_PLAYBACK_V1",
    "fun scrollToSongLine(index: Int)",
    "if (playbackOverlay.isShowing) refreshPlaybackOverlay()",
    "SAITENWERK_STATIC_BACKGROUND_PLAYBACK_V2",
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

# The main page must remain still; only the separate overlay lyric viewport moves.
def function_body(source, signature):
    start = source.find(signature)
    if start < 0:
        raise SystemExit("SONGBOOK-BACKGROUND: function missing: " + signature)
    brace = source.find("{", start)
    if brace < 0:
        raise SystemExit("SONGBOOK-BACKGROUND: function body missing: " + signature)
    depth = 0
    for index in range(brace, len(source)):
        if source[index] == "{":
            depth += 1
        elif source[index] == "}":
            depth -= 1
            if depth == 0:
                return source[brace + 1:index]
    raise SystemExit("SONGBOOK-BACKGROUND: unclosed function: " + signature)

for signature in ("fun scrollToSongLine(index: Int)", "fun updateSmoothAutoScroll(videoSeconds: Double)"):
    body = function_body(s, signature)
    if any(token in body for token in ("scroll.post", "scroll.scrollTo", "scroll.smoothScrollTo")):
        raise SystemExit("SONGBOOK-BACKGROUND: main page still scrolls in " + signature)

if "if (playbackOverlay.isShowing) refreshPlaybackOverlay()" not in s:
    raise SystemExit("SONGBOOK-BACKGROUND: playback does not refresh the independent lyric overlay.")

source_root = root / "app/src/main/java"
kotlin_sources = list(source_root.rglob("*.kt"))
all_kotlin = "\n".join(file.read_text(encoding="utf-8") for file in kotlin_sources)
if "overlayLyricScroller.scrollTo" not in all_kotlin or "overlayLyricScrollAnimator" not in all_kotlin:
    raise SystemExit("SONGBOOK-BACKGROUND: independent overlay lyric scroller/animator is missing.")
if "android.view.animation.LinearInterpolator()" not in all_kotlin:
    raise SystemExit("SONGBOOK-BACKGROUND: continuous overlay lyric motion is missing.")

print("SONGBOOK-SYNC-ENGINE-V2: PASS")
print("Single playback clock, timestamp anchors, safe lyric seeking and overlay-only scrolling verified.")
