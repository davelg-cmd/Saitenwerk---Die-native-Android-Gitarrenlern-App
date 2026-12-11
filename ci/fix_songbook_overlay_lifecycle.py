from pathlib import Path
import os

root = Path(os.environ["PROJECT_DIR"])
path = root / "app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
source = path.read_text(encoding="utf-8")

def replace_once(old: str, new: str, label: str) -> None:
    global source
    count = source.count(old)
    if count == 0 and new in source:
        return
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one anchor, found {count}")
    source = source.replace(old, new, 1)

# A pause event is expected when native accompaniment pauses the embedded
# YouTube player. It must not dismiss the native playback overlay.
replace_once(
    """                            if (state == 1) showPlaybackOverlay()
                            else if (state == 0 || state == 2 || state == -1) hidePlaybackOverlay()""",
    """                            if (!localPlaybackActive) {
                                if (state == 1) showPlaybackOverlay()
                                else if (state == 0 || state == 2 || state == -1) hidePlaybackOverlay()
                            }""",
    "isolate YouTube overlay events from native playback"
)

# The original tab melody is also a native playback session. Mark it active
# so delayed YouTube pause/end callbacks cannot tear down its overlay.
replace_once(
    """            pauseLocalPlayback(reset = false)
            melodyToken++
            melodyHandler.removeCallbacksAndMessages(null)
            GuitarAudioEngine.stopAll()
            val token = melodyToken""",
    """            pauseLocalPlayback(reset = false)
            localPlaybackActive = true
            melodyToken++
            melodyHandler.removeCallbacksAndMessages(null)
            GuitarAudioEngine.stopAll()
            val token = melodyToken""",
    "mark native melody playback active"
)

replace_once(
    """                        if (token == melodyToken) {
                            melodyButton.text = "♪  Originalmelodie zupfen"
                            hidePlaybackOverlay()""",
    """                        if (token == melodyToken) {
                            localPlaybackActive = false
                            melodyButton.text = "♪  Originalmelodie zupfen"
                            hidePlaybackOverlay()""",
    "clear native melody playback state on completion"
)

checks = {
    "YouTube state callback guarded": "if (!localPlaybackActive) {\n                                if (state == 1) showPlaybackOverlay()" in source,
    "native melody sets active state": "pauseLocalPlayback(reset = false)\n            localPlaybackActive = true\n            melodyToken++" in source,
    "native melody clears active state": "localPlaybackActive = false\n                            melodyButton.text = \"♪  Originalmelodie zupfen\"" in source,
    "existing repeat-reset behavior retained": "if (localPlaybackCompleted)" in source,
    "native accompaniment still marks active": "localPlaybackActive = true\n                localPlaying = true" in source,
}
failed = [name for name, ok in checks.items() if not ok]
if failed:
    raise SystemExit("SONGBOOK OVERLAY LIFECYCLE VALIDATION FAILED: " + ", ".join(failed))

path.write_text(source, encoding="utf-8")
print("SONGBOOK OVERLAY LIFECYCLE: PASS – YouTube pause/end callbacks cannot dismiss an active native playback overlay; original melody joins the same guarded lifecycle; completion clears native playback state.")
