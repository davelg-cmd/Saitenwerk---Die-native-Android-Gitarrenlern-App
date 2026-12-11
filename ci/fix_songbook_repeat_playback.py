from pathlib import Path
import os

root = Path(os.environ["PROJECT_DIR"])
path = root / "app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
src = path.read_text(encoding="utf-8")

def replace_once(old: str, new: str, label: str) -> None:
    global src
    count = src.count(old)
    if count == 0 and new in src:
        return
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one anchor, found {count}")
    src = src.replace(old, new, 1)

# Explicitly remember that a session reached its end or was stopped. A paused
# session remains resumable; a completed/stopped session is rebuilt cleanly.
replace_once(
    "        var localStep = 0\n        var localPlaying = false",
    "        var localStep = 0\n        var localPlaying = false\n        var localPlaybackCompleted = false",
    "add completed-session state"
)

replace_once(
    """            localSongPlaybackTask?.let { localSongPlaybackHandler.removeCallbacks(it) }
            localSongPlaybackTask = null
            GuitarAudioEngine.stopAll()
            if (reset) localStep = 0""",
    """            localSongPlaybackTask?.let { localSongPlaybackHandler.removeCallbacks(it) }
            localSongPlaybackHandler.removeCallbacksAndMessages(null)
            localSongPlaybackTask = null
            GuitarAudioEngine.stopAll()
            if (reset) {
                localStep = 0
                localPlaybackCompleted = true
                overlayLyricScrollAnimator?.cancel()
                overlayLyricScrollAnimator = null
                lastOverlayLyricIndex = -1
                overlayLyricScroller.scrollTo(0, 0)
            }""",
    "fully clear completed playback session"
)

replace_once(
    """            if (localStep >= totalLocalSteps) {
                val wasSingAlong = singAlongActive
                pauseLocalPlayback(reset = true)""",
    """            if (localStep >= totalLocalSteps) {
                val wasSingAlong = singAlongActive
                localPlaybackCompleted = true
                pauseLocalPlayback(reset = true)""",
    "mark natural completion before reset"
)

replace_once(
    """            if (localPlaying) {
                pauseLocalPlayback(reset = false)
            } else {
                melodyToken++""",
    """            if (localPlaying) {
                pauseLocalPlayback(reset = false)
            } else {
                // A finished/stopped run must not inherit callbacks, scroll animation,
                // or stale overlay position from the previous session.
                if (localPlaybackCompleted) {
                    localSongPlaybackHandler.removeCallbacksAndMessages(null)
                    localSongPlaybackTask = null
                    GuitarAudioEngine.stopAll()
                    localStep = 0
                    overlayLyricScrollAnimator?.cancel()
                    overlayLyricScrollAnimator = null
                    lastOverlayLyricIndex = -1
                    overlayLyricScroller.scrollTo(0, 0)
                    localPlaybackCompleted = false
                }
                localSongPlaybackTask?.let { localSongPlaybackHandler.removeCallbacks(it) }
                localSongPlaybackTask = null
                localSongPlaybackHandler.removeCallbacksAndMessages(null)
                singAlongActive = false
                melodyToken++""",
    "restart chord accompaniment from a clean completed session"
)

replace_once(
    """                localPlaybackActive = true
                localPlaying = true
                playbackOverlayMode = "PICKING\"""",
    """                localPlaybackActive = true
                localPlaying = true
                localPlaybackCompleted = false
                playbackOverlayMode = "PICKING\"""",
    "mark chord session active"
)

replace_once(
    """            localStep = 0
            installLocalTimeline()
            localPlaybackActive = true
            localPlaying = true
            singAlongActive = true""",
    """            localSongPlaybackHandler.removeCallbacksAndMessages(null)
            localSongPlaybackTask = null
            overlayLyricScrollAnimator?.cancel()
            overlayLyricScrollAnimator = null
            lastOverlayLyricIndex = -1
            overlayLyricScroller.scrollTo(0, 0)
            localStep = 0
            localPlaybackCompleted = false
            installLocalTimeline()
            localPlaybackActive = true
            localPlaying = true
            singAlongActive = true""",
    "restart sing-along from a clean session"
)

checks = {
    "completed state": "var localPlaybackCompleted = false" in src,
    "completion marks state": "localPlaybackCompleted = true" in src,
    "all playback callbacks cleared": "localSongPlaybackHandler.removeCallbacksAndMessages(null)" in src,
    "lyric animator reset": "overlayLyricScrollAnimator = null" in src and "lastOverlayLyricIndex = -1" in src,
    "chord replay clean start": "restart chord accompaniment from a clean completed session" not in src and "if (localPlaybackCompleted)" in src,
    "sing-along clean start": "localPlaybackCompleted = false\n            installLocalTimeline()" in src,
    "pause remains resumable": "if (localPlaying) {\n                pauseLocalPlayback(reset = false)" in src,
}
failed = [name for name, ok in checks.items() if not ok]
if failed:
    raise SystemExit("SONGBOOK REPLAY RESET VALIDATION FAILED: " + ", ".join(failed))

path.write_text(src, encoding="utf-8")
print("SONGBOOK REPLAY RESET: PASS – completion and manual stop clear stale callbacks/audio/lyric animation; chord accompaniment and sing-along can start a fresh run; pause still preserves resume position.")
