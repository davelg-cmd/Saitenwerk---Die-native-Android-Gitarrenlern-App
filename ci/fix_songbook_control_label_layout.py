#!/usr/bin/env python3
"""Fix Songbook control layout so labels are visible on narrow phones."""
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

# Put the primary chord accompaniment control on its own full-width row.
old_layout = """        val songControlButtons = listOfNotNull(localPlayButton, localMelodyButton, localSingAlongButton)
        songControlButtons.chunked(2).forEachIndexed { rowIndex, rowButtons ->
            val row = LinearLayout(requireContext()).apply { orientation = LinearLayout.HORIZONTAL }
            rowButtons.forEach { control ->
                row.addView(control, LinearLayout.LayoutParams(0, dp(50), 1f).apply {
                    leftMargin = dp(3)
                    rightMargin = dp(3)
                })
            }
            localControls.addView(row, LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT
            ).apply { if (rowIndex > 0) topMargin = dp(6) })
        }"""
new_layout = """        // The primary accompaniment action gets a full-width row so its
        // complete German label remains visible on compact phone screens.
        localPlayButton.textSize = 13f
        localPlayButton.isSingleLine = false
        localPlayButton.maxLines = 2
        localControls.addView(localPlayButton, LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT, dp(52)
        ))
        val secondarySongButtons = listOfNotNull(localMelodyButton, localSingAlongButton)
        if (secondarySongButtons.isNotEmpty()) {
            val secondaryRow = LinearLayout(requireContext()).apply {
                orientation = LinearLayout.HORIZONTAL
            }
            secondarySongButtons.forEach { control ->
                control.textSize = 13f
                control.isSingleLine = false
                control.maxLines = 2
                secondaryRow.addView(control, LinearLayout.LayoutParams(0, dp(50), 1f).apply {
                    leftMargin = dp(3)
                    rightMargin = dp(3)
                })
            }
            localControls.addView(secondaryRow, LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT
            ).apply { topMargin = dp(6) })
        }"""
replace_once(old_layout, new_layout, "full-width accompaniment control layout")

# Keep the video toggle short enough for its half-width slot, and reflect
# the actual player state instead of always displaying the start action.
old_video_label = 'playPauseButton?.text = "▶  Video starten / pausieren"'
video_label_count = src.count(old_video_label)
if video_label_count != 2:
    raise SystemExit(f"video state labels: expected exactly two old labels, found {video_label_count}")
src = src.replace(old_video_label,
                  'playPauseButton?.text = if (state == 1) "Ⅱ  Video pausieren" else "▶  Video starten"',
                  1)
replace_once('playPauseButton = button("▶  Video starten / pausieren")',
             'playPauseButton = button("▶  Video starten")',
             "compact video start label")
replace_once('playPauseButton?.text = "▶  Video starten / pausieren"',
             'playPauseButton?.text = "▶  Video starten"',
             "compact video reset label")

# Use consistent compact sizing for the video and auto-scroll controls.
replace_once('        val scrollToggle = button("↕  Auto-Scroll: AN")',
             '        playPauseButton?.textSize = 13f\n        playPauseButton?.isSingleLine = false\n        playPauseButton?.maxLines = 2\n        val scrollToggle = button("↕  Auto-Scroll: AN").apply { textSize = 13f; isSingleLine = false; maxLines = 2 }',
             "compact video and autoscroll sizing")

checks = {
    "primary accompaniment uses full width": "ViewGroup.LayoutParams.MATCH_PARENT, dp(52)" in src and "localControls.addView(localPlayButton" in src,
    "secondary controls remain grouped": "secondarySongButtons" in src,
    "video starts with compact label": 'playPauseButton = button("▶  Video starten")' in src,
    "video pause state is explicit": 'if (state == 1) "Ⅱ  Video pausieren" else "▶  Video starten"' in src,
    "video reset label is compact": 'playPauseButton?.text = "▶  Video starten"' in src,
    "old long video label removed": "Video starten / pausieren" not in src,
    "old two-column primary layout removed": "songControlButtons.chunked(2)" not in src,
}
failed = [name for name, ok in checks.items() if not ok]
if failed:
    raise SystemExit("SONGBOOK CONTROL LAYOUT VALIDATION FAILED: " + ", ".join(failed))

path.write_text(src, encoding="utf-8")
print("SONGBOOK CONTROL LAYOUT: PASS – full-width labeled accompaniment and compact state-aware video toggle.")
