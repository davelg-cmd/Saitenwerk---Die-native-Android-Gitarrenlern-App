#!/usr/bin/env python3
"""Give both Songbook play controls explicit, persistent labels."""
import os
from pathlib import Path

root = Path(os.environ["PROJECT_DIR"])
path = root / "app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
src = path.read_text(encoding="utf-8")

def replace(old, new, label):
    global src
    count = src.count(old)
    if count == 1:
        src = src.replace(old, new, 1)
    elif count == 0 and new in src:
        return
    else:
        raise SystemExit(f"{label}: expected exactly one anchor, found {count}")

# The main playback row controls the embedded YouTube video.
replace('playPauseButton = button("▶  Start")',
        'playPauseButton = button("▶  Video abspielen")',
        "video play button")
replace('playPauseButton?.text = if (state == 1) "Ⅱ  Pause" else "▶  Start"',
        'playPauseButton?.text = if (state == 1) "Ⅱ  Video pausieren" else "▶  Video abspielen"',
        "video state label")
replace('playPauseButton?.text = "▶  Start"',
        'playPauseButton?.text = "▶  Video abspielen"',
        "video stop reset label")

# The first of the three offline guitar modes must be as explicit as the
# original-melody and vocal-accompaniment controls.
replace('val localPlayButton = button("▶  Gitarrenbegleitung")',
        'val localPlayButton = button("▶  Akkordbegleitung")',
        "offline accompaniment button")
replace('localPlayButton.text = if (reset) "▶  Gitarrenbegleitung" else "▶  Fortsetzen"',
        'localPlayButton.text = if (reset) "▶  Akkordbegleitung" else "▶  Fortsetzen"',
        "offline accompaniment reset label")
replace('localPlayButton.text = "▶  Gitarrenbegleitung"',
        'localPlayButton.text = "▶  Akkordbegleitung"',
        "offline accompaniment stop label")
replace('localPlayButton.text = "↻  Gitarrenbegleitung erneut"',
        'localPlayButton.text = "↻  Akkordbegleitung erneut"',
        "offline accompaniment replay label")

checks = {
    "video play button is named": 'playPauseButton = button("▶  Video abspielen")' in src,
    "video pause state is named": '"Ⅱ  Video pausieren"' in src,
    "video resume state is named": '"▶  Video abspielen"' in src,
    "offline accompaniment is named": 'button("▶  Akkordbegleitung")' in src,
    "offline reset label is named": '"▶  Akkordbegleitung"' in src,
    "no generic video start label remains": 'button("▶  Start")' not in src and 'else "▶  Start"' not in src,
    "no generic offline guitar label remains": 'button("▶  Gitarrenbegleitung")' not in src,
}
failed = [name for name, ok in checks.items() if not ok]
if failed:
    raise SystemExit("SONGBOOK PLAY LABEL VALIDATION FAILED: " + ", ".join(failed))

path.write_text(src, encoding="utf-8")
print("SONGBOOK PLAY LABELS: PASS – video playback and chord accompaniment have explicit labels.")
