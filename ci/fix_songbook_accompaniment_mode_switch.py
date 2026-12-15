#!/usr/bin/env python3
"""Make Songbook accompaniment mode changes start from a fully closed playback session."""
from pathlib import Path
import os

root = Path(os.environ["PROJECT_DIR"])
path = root / "app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
source = path.read_text(encoding="utf-8")
marker = "SAITENWERK_ACCOMPANIMENT_MODE_SESSION_RESET_V1"

if marker not in source:
    old = """            } else {
                // Rebuild a finished session instead of inheriting stale callbacks or overlay state.
                if (localPlaybackCompleted) {
"""
    new = """            } else {
                // Always close the previous mode before preparing another one. This also
                // clears stale mode flags when the overlay was stopped while audio was loading.
                pauseLocalPlayback(reset = false)
                // Rebuild a finished session instead of inheriting stale callbacks or overlay state.
                if (localPlaybackCompleted) {
"""
    if source.count(old) != 1:
        raise SystemExit(f"Gitarrenbegleitung start anchor: expected 1, found {source.count(old)}")
    source = source.replace(old, new, 1)

    old = """            if (localPlaying) pauseLocalPlayback(reset = false)
            melodyToken++
"""
    new = """            // Gesangsbegleitung always starts with a clean session, even if the previous
            // mode has already stopped and left only stale UI/audio lifecycle state behind.
            pauseLocalPlayback(reset = false)
            melodyToken++
"""
    if source.count(old) != 1:
        raise SystemExit(f"Gesangsbegleitung start anchor: expected 1, found {source.count(old)}")
    source = source.replace(old, new, 1)
    source += "\n// " + marker + "\n"
    path.write_text(source, encoding="utf-8")

# Static lifecycle checks: both accompaniment entry points must reset before scheduling audio.
source = path.read_text(encoding="utf-8")
checks = [
    ("guitar mode pre-reset", "pauseLocalPlayback(reset = false)\n                // Rebuild a finished session"),
    ("sing-along pre-reset", "// Gesangsbegleitung always starts with a clean session"),
    ("stale callback cancellation", "localSongPlaybackHandler.removeCallbacksAndMessages(null)"),
    ("audio session cancellation", "GuitarAudioEngine.stopAll()"),
    ("mode state reset", "singAlongActive = false"),
    ("generation invalidation", "localSongPlaybackToken++"),
    ("idempotence marker", marker),
]
missing = [label for label, token in checks if token not in source]
if missing:
    raise SystemExit("Playback lifecycle validation failed: " + ", ".join(missing))
print("SAITENWERK ACCOMPANIMENT SESSION RESET: PASS")
print("Both accompaniment modes close old callbacks/audio/state before starting a fresh timeline.")
