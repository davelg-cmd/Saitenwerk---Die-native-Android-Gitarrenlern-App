#!/usr/bin/env python3
"""Make Songbook playback controls unambiguous and restore detail scroll on overlay stop."""
import os
from pathlib import Path

root = Path(os.environ["PROJECT_DIR"])
path = root / "app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
src = path.read_text(encoding="utf-8")

def replace_once(old: str, new: str, label: str) -> None:
    global src
    count = src.count(old)
    if count == 1:
        src = src.replace(old, new, 1)
    elif count == 0 and new in src:
        return
    else:
        raise SystemExit(f"{label}: expected exactly one anchor, found {count}")

replace_once('playPauseButton = button("▶  Video abspielen")',
             'playPauseButton = button("▶  Video starten / pausieren")',
             "single video toggle initial label")
replace_once('playPauseButton?.text = if (state == 1) "Ⅱ  Video pausieren" else "▶  Video abspielen"',
             'playPauseButton?.text = "▶  Video starten / pausieren"',
             "single video toggle state label")
replace_once('playPauseButton?.text = "▶  Video abspielen"',
             'playPauseButton?.text = "▶  Video starten / pausieren"',
             "single video toggle reset label")
replace_once('controls:1,', 'controls:0,', "hide duplicate native YouTube controls")

replace_once('val localPlayButton = button("▶  Akkordbegleitung")',
             'val localPlayButton = button("▶  Akkordbegleitung spielen")',
             "first guitar button label")
replace_once('localPlayButton.text = if (reset) "▶  Akkordbegleitung" else "▶  Fortsetzen"',
             'localPlayButton.text = if (reset) "▶  Akkordbegleitung spielen" else "▶  Akkordbegleitung fortsetzen"',
             "guitar resume label")
replace_once('localPlayButton.text = "▶  Akkordbegleitung"',
             'localPlayButton.text = "▶  Akkordbegleitung spielen"',
             "guitar stop reset label")
replace_once('localPlayButton.text = "↻  Akkordbegleitung erneut"',
             'localPlayButton.text = "↻  Akkordbegleitung erneut spielen"',
             "guitar replay label")
replace_once('localPlayButton.text = "Ⅱ  Pause"',
             'localPlayButton.text = "Ⅱ  Akkordbegleitung pausieren"',
             "guitar pause label")

replace_once('val scroll = songbookPageScroll ?: return',
             'val scroll = songbookPageScroll ?: return\n        var playbackReturnScrollY = 0\n        var playbackReturnScrollCaptured = false',
             "playback return scroll state")
replace_once('        fun showPlaybackOverlay() {\n            refreshPlaybackOverlay()',
             '        fun showPlaybackOverlay() {\n            if (!playbackOverlay.isShowing) {\n                playbackReturnScrollY = scroll.scrollY\n                playbackReturnScrollCaptured = true\n            }\n            refreshPlaybackOverlay()',
             "capture song detail scroll position")
replace_once('        fun stopSongPlaybackFromOverlay() {\n            melodyToken++',
             '        fun stopSongPlaybackFromOverlay() {\n            val returnScrollY = if (playbackReturnScrollCaptured) playbackReturnScrollY else scroll.scrollY\n            playbackReturnScrollCaptured = false\n            melodyToken++',
             "capture return position before stopping")
replace_once('            status?.text = "Wiedergabe gestoppt."\n        }\n        overlayStopButton.setOnClickListener',
             '            status?.text = "Wiedergabe gestoppt."\n            scroll.post {\n                val contentHeight = scroll.getChildAt(0)?.height ?: returnScrollY\n                val maxScroll = (contentHeight - scroll.height).coerceAtLeast(0)\n                scroll.scrollTo(0, returnScrollY.coerceIn(0, maxScroll))\n            }\n        }\n        overlayStopButton.setOnClickListener',
             "restore previous song detail scroll position")

checks = {
    "single app video toggle label": 'button("▶  Video starten / pausieren")' in src,
    "native YouTube controls hidden": "controls:0," in src,
    "first accompaniment button explicit": 'button("▶  Akkordbegleitung spielen")' in src,
    "accompaniment pause label explicit": '"Ⅱ  Akkordbegleitung pausieren"' in src,
    "scroll position captured": "playbackReturnScrollY = scroll.scrollY" in src,
    "scroll position restored on overlay stop": "scroll.scrollTo(0, returnScrollY.coerceIn(0, maxScroll))" in src,
    "no native duplicate controls": "controls:1," not in src,
}
failed = [name for name, ok in checks.items() if not ok]
if failed:
    raise SystemExit("SONGBOOK CONTROL/SCROLL VALIDATION FAILED: " + ", ".join(failed))
path.write_text(src, encoding="utf-8")
print("SONGBOOK CONTROLS/SCROLL: PASS – one video toggle, explicit guitar labels, scroll restore verified.")
