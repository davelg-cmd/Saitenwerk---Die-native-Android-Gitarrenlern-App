from pathlib import Path
import os

root = Path(os.environ.get("PROJECT_DIR", "/mnt/data/saitenwerk1266"))
path = root / "app/src/main/java/de/saitenwerk/app/SongbookLayoutImporter.kt"
if not path.exists():
    raise SystemExit("FEHLER: SongbookLayoutImporter.kt fehlt.")

source = path.read_text(encoding="utf-8")
old = "val maxDistance=max(48f,chordLine.height*5.5f)"
new = "val maxDistance=max(28f,chordLine.height*3.0f)"
if old in source:
    source = source.replace(old, new, 1)
elif new not in source:
    raise SystemExit("FEHLER: Unerwartete Akkordzeilen-Zuordnung; sichere Änderung abgebrochen.")

# Keep chord rows close to their actual lyric row. A wide catchment area can
# attach unrelated chord lines to short neighboring lyric lines, creating
# several chord labels above only a few words.
checks = [
    "private fun attachChordRows(",
    "val maxDistance=max(28f,chordLine.height*3.0f)",
    "minByOrNull{it.second}?.first",
    "if(candidate!=null) attached.getOrPut(candidate){mutableListOf()}.add(chordLine)",
]
missing = [item for item in checks if item not in source]
if missing:
    raise SystemExit("FEHLER: Akkordzeilen-Prüfung unvollständig: " + ", ".join(missing))

path.write_text(source, encoding="utf-8")
(root / "SONGBOOK_CHORD_ROW_ALIGNMENT_V2.txt").write_text(
    "Songbook chord-row alignment V2: chord-only PDF rows are assigned only "
    "to nearby lyric rows using a tighter vertical tolerance (28 PDF units / "
    "3.0 line heights), reducing unrelated chord rows being merged into one "
    "short lyric line. Each chord row still maps to its single best lyric row.\n",
    encoding="utf-8",
)
print("SONGBOOK-CHORD-ROW-ALIGNMENT-V2: PASS")
print("Akkordzeilen werden enger und jeweils nur ihrer besten Textzeile zugeordnet.")
