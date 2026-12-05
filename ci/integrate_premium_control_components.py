#!/usr/bin/env python3
"""Bindet die zentralen Premium-Stile an Tempo-Regler und Lern-Checkboxen an."""
from pathlib import Path
import os

main = Path(os.environ["PROJECT_DIR"]) / "app/src/main/java/de/saitenwerk/app/MainActivity.kt"
source = main.read_text(encoding="utf-8")

seek_old = "val slider = SeekBar(a).apply { max = 110; progress = rhythmBpm - 50 }"
seek_new = seek_old + ".also { SaitenwerkControlComponents.styleSeekBar(a, it) }"
seek_old_bpm = "val slider = SeekBar(a).apply { max = 110; progress = bpm - 50 }"
seek_new_bpm = seek_old_bpm + ".also { SaitenwerkControlComponents.styleSeekBar(a, it) }"

if seek_old in source:
    source = source.replace(seek_old, seek_new, 1)
if seek_old_bpm in source:
    source = source.replace(seek_old_bpm, seek_new_bpm, 1)

checkbox_patterns = [
    (
        'val cb = CheckBox(a).apply { text = task; textSize = 14f; setTextColor(a.getColor(R.color.sw_text)); isChecked = (prefs.getInt("learn_routine_done", 0) and (1 shl index)) != 0 }',
        'val cb = CheckBox(a).apply { text = task; textSize = 14f; setTextColor(a.getColor(R.color.sw_text)); isChecked = (prefs.getInt("learn_routine_done", 0) and (1 shl index)) != 0 }.also { SaitenwerkControlComponents.styleCheckBox(a, it) }'
    ),
    (
        'val check = CheckBox(a).apply { text = "Lernstufe abgeschlossen"; setTextColor(a.getColor(R.color.sw_text)); isChecked = (prefs.getInt(key, 0) and (1 shl index)) != 0 }',
        'val check = CheckBox(a).apply { text = "Lernstufe abgeschlossen"; setTextColor(a.getColor(R.color.sw_text)); isChecked = (prefs.getInt(key, 0) and (1 shl index)) != 0 }.also { SaitenwerkControlComponents.styleCheckBox(a, it) }'
    )
]
for old, new in checkbox_patterns:
    if old in source:
        source = source.replace(old, new, 1)

if source.count("SaitenwerkControlComponents.styleSeekBar(a, it)") != 2:
    raise SystemExit("FEHLER: Nicht beide Tempo-Regler wurden zentral angebunden.")
if source.count("SaitenwerkControlComponents.styleCheckBox(a, it)") != 2:
    raise SystemExit("FEHLER: Nicht beide Lern-Checkboxen wurden zentral angebunden.")

main.write_text(source, encoding="utf-8")
print("SAITENWERK STEUERUNGEN: PASS – beide Tempo-Regler und beide Lern-Checkboxen nutzen die zentralen Premium-Stile.")
