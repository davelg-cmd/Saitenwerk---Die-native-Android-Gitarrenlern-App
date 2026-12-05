#!/usr/bin/env python3
"""Bindet zentrale Premium-Stile idempotent an die vorhandenen Lern-Steuerungen an."""
from pathlib import Path
import os
import re

main = Path(os.environ["PROJECT_DIR"]) / "app/src/main/java/de/saitenwerk/app/MainActivity.kt"
source = main.read_text(encoding="utf-8")

def bind_seekbar(progress_expr: str) -> None:
    global source
    # Akzeptiert kompakte und mehrzeilige Kotlin-Initialisierungen.
    pattern = re.compile(
        r'(val\s+slider\s*=\s*SeekBar\(a\)\.apply\s*\{\s*max\s*=\s*110\s*;\s*progress\s*=\s*'
        + re.escape(progress_expr) +
        r'\s*\})(?!\.also\s*\{\s*SaitenwerkControlComponents\.styleSeekBar)'
    )
    source, count = pattern.subn(
        r'\1.also { SaitenwerkControlComponents.styleSeekBar(a, it) }',
        source,
        count=1,
    )
    if count > 1:
        raise SystemExit("FEHLER: Tempo-Regler-Muster ist nicht eindeutig.")

bind_seekbar("rhythmBpm - 50")
bind_seekbar("bpm - 50")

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
    # Die alte Initialisierung ist Textpräfix der neuen; nur einmal anbinden.
    if new not in source and old in source:
        source = source.replace(old, new, 1)

seek_count = source.count("SaitenwerkControlComponents.styleSeekBar(a, it)")
checkbox_count = source.count("SaitenwerkControlComponents.styleCheckBox(a, it)")
if seek_count != 2:
    lines = [line.strip() for line in source.splitlines() if "SeekBar(a)" in line or "styleSeekBar" in line]
    raise SystemExit(
        "FEHLER: Erwartet wurden zwei zentral angebundene Tempo-Regler, gefunden: "
        + str(seek_count) + ". Fundstellen: " + " | ".join(lines[:8])
    )
if checkbox_count != 2:
    lines = [line.strip() for line in source.splitlines() if "CheckBox(a)" in line or "styleCheckBox" in line]
    raise SystemExit(
        "FEHLER: Erwartet wurden zwei zentral angebundene Lern-Checkboxen, gefunden: "
        + str(checkbox_count) + ". Fundstellen: " + " | ".join(lines[:8])
    )

main.write_text(source, encoding="utf-8")
print("SAITENWERK STEUERUNGEN: PASS – beide Tempo-Regler und beide Lern-Checkboxen nutzen die zentralen Premium-Stile.")
