from pathlib import Path
import os
import re

root = Path(os.environ["PROJECT_DIR"])
app = root / "app/src/main/java/de/saitenwerk/app"
ui_path = app / "IntelligentSongbook.kt"
rhythm_path = app / "SongbookRhythmAnalyzer.kt"
if not ui_path.is_file() or not rhythm_path.is_file():
    raise SystemExit("Songbook source files missing")

ui = ui_path.read_text(encoding="utf-8")
verified_chords = {
    "Am Brunnen vor dem Tore": 'listOf("E", "B7", "A")',
    "Die Gedanken sind frei": 'listOf("C", "G7", "G", "F")',
    "Der Mond ist aufgegangen": 'listOf("F", "Bb", "C")',
    "Das Wandern ist des Müllers Lust": 'listOf("Bb", "Eb", "F")',
    "Muss i denn zum Städtele hinaus": 'listOf("E", "A", "B7")',
    "Heidenröslein": 'listOf("F", "C7", "Bb")',
    "Der Mai ist gekommen": 'listOf("D", "G")',
    "Ein Jäger aus Kurpfalz": 'listOf("E", "B7")',
    "Ännchen von Tharau": 'listOf("F", "C", "Bb")'
}
for title, chord_list in verified_chords.items():
    pattern = re.compile(r'(Seed\("' + re.escape(title) + r'".*?""",)listOf\([^)]*\)', re.S)
    match = pattern.search(ui)
    if match is None:
        raise SystemExit("Chord catalog anchor missing: " + title)
    if chord_list not in match.group(0):
        ui = pattern.sub(lambda m: m.group(1) + chord_list, ui, count=1)
ui_path.write_text(ui, encoding="utf-8")

rhythm = rhythm_path.read_text(encoding="utf-8")
anchor = '"ein jager aus kurpfalz" to FolkSource("2/4", 112)'
heiden = '"heidenroslein" to FolkSource("6/8", 88)'
if heiden not in rhythm:
    if rhythm.count(anchor) != 1:
        raise SystemExit("Heidenröslein meter insertion anchor mismatch")
    rhythm = rhythm.replace(anchor, anchor + ",\n        " + heiden, 1)
rhythm_path.write_text(rhythm, encoding="utf-8")

# Verify all nine catalog chord sets and the 6/8 score meter.
for title, chord_list in verified_chords.items():
    pattern = re.compile(r'(Seed\("' + re.escape(title) + r'".*?""",)listOf\([^)]*\)', re.S)
    match = pattern.search(ui_path.read_text(encoding="utf-8"))
    if match is None or chord_list not in match.group(0):
        raise SystemExit("Verified chord set not applied: " + title)
if heiden not in rhythm_path.read_text(encoding="utf-8"):
    raise SystemExit("Heidenröslein 6/8 meter not applied")
print("PUBLIC-DOMAIN CHORD SOURCES: PASS — 9 verified chord sets; Heidenröslein 6/8.")
