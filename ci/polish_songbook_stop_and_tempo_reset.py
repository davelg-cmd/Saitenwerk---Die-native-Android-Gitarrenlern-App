#!/usr/bin/env python3
"""Polish the Songbook overlay stop glyph and restore the song's original BPM."""
import os
from pathlib import Path

root = Path(os.environ["PROJECT_DIR"])
path = root / "app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
src = path.read_text(encoding="utf-8")

def replace_once(old, new, label):
    global src
    count = src.count(old)
    if count == 1:
        src = src.replace(old, new, 1)
    elif count == 0 and new in src:
        return
    else:
        raise SystemExit(f"{label}: expected exactly one anchor, found {count}")

old_stop = '''        val overlayStopButton = label("■", 22f, Color.WHITE).apply {
            gravity = android.view.Gravity.CENTER
            contentDescription = "Wiedergabe stoppen"
            isClickable = true
            isFocusable = true
            minWidth = dp(48)
            minHeight = dp(48)
            background = android.graphics.drawable.GradientDrawable().apply {
                shape = android.graphics.drawable.GradientDrawable.OVAL
                setColor(Color.rgb(151, 66, 54))
                setStroke(dp(1), Color.rgb(224, 157, 91))
            }
            visibility = View.GONE
        }'''
new_stop = '''        val overlayStopButton = label("■", 24f, Color.rgb(224, 157, 91)).apply {
            gravity = android.view.Gravity.CENTER
            contentDescription = "Wiedergabe stoppen"
            isClickable = true
            isFocusable = true
            minWidth = dp(48)
            minHeight = dp(48)
            // Keep a generous touch target, but show only the copper stop square.
            background = android.graphics.drawable.ColorDrawable(Color.TRANSPARENT)
            setShadowLayer(9f, 0f, 0f, Color.argb(190, 224, 157, 91))
            alpha = 0.96f
            visibility = View.GONE
        }'''
replace_once(old_stop, new_stop, "copper-only overlay stop glyph")

# Use a verified score's tempo when available; otherwise keep the song's analyzed tempo.
replace_once(
'''        val referenceBpm = measuredBpm ?: rhythmPlan.bpm
        var localBpm = referenceBpm''',
'''        val referenceBpm = measuredBpm ?: rhythmPlan.bpm
        val localMelodyScore = SongbookMelodyGenerator.findOriginalScore(song.title)
        val originalSongBpm = localMelodyScore?.tempoBpm?.coerceIn(50, 180) ?: referenceBpm
        var localBpm = originalSongBpm''',
"original song BPM source"
)
replace_once(
'''        val localMelodyScore = SongbookMelodyGenerator.findOriginalScore(song.title)
        val localMelodyButton = localMelodyScore?.let { button("♪  Originalmelodie zupfen") }''',
'''        val localMelodyButton = localMelodyScore?.let { button("♪  Originalmelodie zupfen") }''',
"reuse early verified score lookup"
)

replace_once(
'''        tempoRow.addView(tempoLabel)
        tempoRow.addView(tempo, LinearLayout.LayoutParams(0, dp(48), 1f))
        localPlayerCard.addView(tempoRow)''',
'''        tempoRow.addView(tempoLabel)
        tempoRow.addView(tempo, LinearLayout.LayoutParams(0, dp(48), 1f))
        val tempoReset = label("↺", 20f, Color.rgb(224, 157, 91)).apply {
            gravity = android.view.Gravity.CENTER
            contentDescription = "Originaltempo des Liedes wiederherstellen"
            isClickable = true
            isFocusable = true
            alpha = 0.78f
            minWidth = dp(36)
            minHeight = dp(40)
            setPadding(0, 0, 0, 0)
        }
        tempoRow.addView(tempoReset, LinearLayout.LayoutParams(dp(36), dp(40)))
        localPlayerCard.addView(tempoRow)''',
"add subtle tempo reset icon"
)

replace_once(
'''        tempo.setOnSeekBarChangeListener(object : android.widget.SeekBar.OnSeekBarChangeListener {''',
'''        tempoReset.setOnClickListener {
            localBpm = originalSongBpm
            tempo.progress = (originalSongBpm - 50).coerceIn(0, 130)
            localTempoWasAdjusted = false
            tempoLabel.text = "$originalSongBpm BPM"
            if (localPlaying) {
                localStartElapsedRealtime = android.os.SystemClock.elapsedRealtime() -
                    (localSongSecondsAtStep(localStep) * 1000.0).toLong()
            }
            status?.text = "Originaltempo wiederhergestellt · $originalSongBpm BPM"
        }
        tempo.setOnSeekBarChangeListener(object : android.widget.SeekBar.OnSeekBarChangeListener {''',
"wire original tempo reset"
)

checks = {
    "only copper stop square": 'label("■", 24f, Color.rgb(224, 157, 91))' in src and
        "GradientDrawable.OVAL" not in src and "setShadowLayer(9f" in src,
    "stop hit target retained": 'minWidth = dp(48)' in src and 'contentDescription = "Wiedergabe stoppen"' in src,
    "original tempo prefers verified score": "val originalSongBpm = localMelodyScore?.tempoBpm" in src,
    "reset icon follows BPM slider": 'label("↺", 20f, Color.rgb(224, 157, 91))' in src,
    "reset restores tempo and clears override": "localBpm = originalSongBpm" in src and "localTempoWasAdjusted = false" in src,
    "playing clock remains continuous": "localSongSecondsAtStep(localStep)" in src,
    "no duplicate score lookup": src.count("val localMelodyScore = SongbookMelodyGenerator.findOriginalScore(song.title)") == 1,
}
failed = [name for name, ok in checks.items() if not ok]
if failed:
    raise SystemExit("SONGBOOK STOP / TEMPO RESET VALIDATION FAILED: " + ", ".join(failed))

path.write_text(src, encoding="utf-8")
print("SONGBOOK STOP / TEMPO RESET: PASS – copper-only glowing square, original-song BPM reset, playback clock continuity.")
