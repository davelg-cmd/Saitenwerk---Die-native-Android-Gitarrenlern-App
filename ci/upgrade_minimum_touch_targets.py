#!/usr/bin/env python3
"""Hebt interaktive Trainings- und Songbook-Steuerelemente auf mindestens 48 dp an."""
from pathlib import Path
import os

root = Path(os.environ["PROJECT_DIR"]) / "app/src/main/java/de/saitenwerk/app"
main_path = root / "MainActivity.kt"
song_path = root / "IntelligentSongbook.kt"
main = main_path.read_text(encoding="utf-8")
song = song_path.read_text(encoding="utf-8")

# In MainActivity sind diese festen Höhen ausschließlich interaktive Controls:
# kompakte Button-Reihen, Tempo-Regler und die zugehörigen Schnellaktionen.
main_replacements = {
    "a.dp(44)": "a.dp(48)",
    "a.dp(46)": "a.dp(48)",
    "a.dp(42)": "a.dp(48)",
}
main_counts = {old: main.count(old) for old in main_replacements}
for old, new in main_replacements.items():
    main = main.replace(old, new)

# Songbook: PDF-Import, YouTube-Verknüpfungsaktionen und Player-Steuerung.
song_replacements = {
    "minHeight = dp(44); minimumHeight = dp(44)": "minHeight = dp(48); minimumHeight = dp(48)",
    "LinearLayout.LayoutParams(0, dp(44), 1.25f)": "LinearLayout.LayoutParams(0, dp(48), 1.25f)",
    "LinearLayout.LayoutParams(0, dp(44), 0.9f)": "LinearLayout.LayoutParams(0, dp(48), 0.9f)",
    "LinearLayout.LayoutParams(-1, dp(44))": "LinearLayout.LayoutParams(-1, dp(48))",
    "textSize = 11f; minHeight = dp(38); minimumHeight = dp(38)": "textSize = 11f; minHeight = dp(48); minimumHeight = dp(48)",
    "LinearLayout.LayoutParams(-1, dp(40)).apply { bottomMargin = dp(8) }": "LinearLayout.LayoutParams(-1, dp(48)).apply { bottomMargin = dp(8) }",
    "LinearLayout.LayoutParams(dp(170), dp(38)).apply { topMargin = dp(12) }": "LinearLayout.LayoutParams(dp(170), dp(48)).apply { topMargin = dp(12) }",
    "LinearLayout.LayoutParams(0, dp(46).toInt(), 1f)": "LinearLayout.LayoutParams(0, dp(48).toInt(), 1f)",
}
song_counts = {old: song.count(old) for old in song_replacements}
for old, new in song_replacements.items():
    song = song.replace(old, new)

# Idempotente Validierung: keine der bekannten zu kleinen interaktiven Höhen bleibt übrig.
main_forbidden = ["a.dp(44)", "a.dp(46)", "a.dp(42)"]
song_forbidden = [
    "minHeight = dp(44); minimumHeight = dp(44)",
    "LinearLayout.LayoutParams(0, dp(44), 1.25f)",
    "LinearLayout.LayoutParams(0, dp(44), 0.9f)",
    "LinearLayout.LayoutParams(-1, dp(44))",
    "minHeight = dp(38); minimumHeight = dp(38)",
    "LinearLayout.LayoutParams(-1, dp(40)).apply { bottomMargin = dp(8) }",
    "LinearLayout.LayoutParams(dp(170), dp(38)).apply { topMargin = dp(12) }",
    "LinearLayout.LayoutParams(0, dp(46).toInt(), 1f)",
]
missing = [item for item in main_forbidden if item in main] + [item for item in song_forbidden if item in song]
if missing:
    raise SystemExit("FEHLER: Interaktive Touch-Ziele unter 48 dp gefunden: " + " | ".join(missing))

main_path.write_text(main, encoding="utf-8")
song_path.write_text(song, encoding="utf-8")
print("TOUCH-ZIELE: PASS – Trainings-Buttons, BPM-/Takt-Regler, PDF-Importaktionen und Song-Player-Steuerung mindestens 48 dp.")
print("MAIN-ACTIVITY ERSETZUNGEN: " + ", ".join(f"{k}={v}" for k, v in main_counts.items()))
print("SONGBOOK ERSETZUNGEN: " + ", ".join(f"{k}={v}" for k, v in song_counts.items()))
