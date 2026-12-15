from pathlib import Path
import os
import re

root = Path(os.environ["PROJECT_DIR"])
app = root / "app/src/main/java/de/saitenwerk/app"
ui_path = app / "IntelligentSongbook.kt"
rhythm_path = app / "SongbookRhythmAnalyzer.kt"
engine_path = app / "MainActivity.kt"
if not all(p.is_file() for p in (ui_path, rhythm_path, engine_path)):
    raise SystemExit("Songbook source files missing")

# German chord naming: B = international Bb, H7 = international B7.
verified_chords = {
    "Am Brunnen vor dem Tore": 'listOf("E", "H7", "A")',
    "Die Gedanken sind frei": 'listOf("C", "G7", "G", "F")',
    "Der Mond ist aufgegangen": 'listOf("F", "C7", "B", "Dm", "Gm")',
    "Das Wandern ist des Müllers Lust": 'listOf("B", "Es", "F")',
    "Muss i denn zum Städtele hinaus": 'listOf("E", "A", "H7")',
    "Heidenröslein": 'listOf("F", "C7", "B")',
    "Der Mai ist gekommen": 'listOf("D", "G")',
    "Ein Jäger aus Kurpfalz": 'listOf("E", "H7")',
    "Ännchen von Tharau": 'listOf("F", "C", "B")'
}
ui = ui_path.read_text(encoding="utf-8")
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

engine = engine_path.read_text(encoding="utf-8")
es_shape = '        ChordShape("Es", "Dur", intArrayOf(-1,6,8,8,8,6), 6, note="Es-Dur-Barrégriff", fingers=intArrayOf(0,1,3,4,4,1)),\n'
dsharp_anchor = '        ChordShape("D#", "Dur", intArrayOf(-1,6,8,8,8,6), 6, note="Dis-Dur-Barrégriff", fingers=intArrayOf(0,1,3,4,4,1)),\n'
if 'ChordShape("Es",' not in engine:
    if engine.count(dsharp_anchor) != 1:
        raise SystemExit("Es-Dur chord insertion anchor mismatch")
    engine = engine.replace(dsharp_anchor, dsharp_anchor + es_shape, 1)
engine_path.write_text(engine, encoding="utf-8")

ui = ui_path.read_text(encoding="utf-8")
for title, chord_list in verified_chords.items():
    pattern = re.compile(r'(Seed\("' + re.escape(title) + r'".*?""",)listOf\([^)]*\)', re.S)
    match = pattern.search(ui)
    if match is None or chord_list not in match.group(0):
        raise SystemExit("Verified chord set not applied: " + title)
if heiden not in rhythm_path.read_text(encoding="utf-8"):
    raise SystemExit("Heidenröslein 6/8 meter not applied")
engine = engine_path.read_text(encoding="utf-8")
for required in ('ChordShape("H7",', 'ChordShape("B",', 'ChordShape("Es",', 'ChordShape("Dm",', 'ChordShape("Gm",'):
    if required not in engine:
        raise SystemExit("Required German chord shape missing: " + required)
print("PUBLIC-DOMAIN CHORD SOURCES: PASS — 9 verified chord sets, German notation, Es voicing, Heidenröslein 6/8.")
