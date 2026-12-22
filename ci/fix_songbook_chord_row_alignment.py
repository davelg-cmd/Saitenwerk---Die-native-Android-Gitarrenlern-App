#!/usr/bin/env python3
"""Prevent unrelated PDF chord rows from piling onto a short lyric row.

The indexed-TOC and fallback parsers must use the same geometric matcher.
A chord-only row is paired with at most one lyric row, and a lyric row can
receive at most one chord-only row. Chord symbols within that matched row are
preserved with their horizontal anchors.
"""
from pathlib import Path
import os

root = Path(os.environ["PROJECT_DIR"])
path = root / "app/src/main/java/de/saitenwerk/app/SongbookLayoutImporter.kt"
if not path.is_file():
    raise SystemExit("FEHLER: SongbookLayoutImporter.kt fehlt.")
source = path.read_text(encoding="utf-8")

start = source.find("    private fun attachChordRows(")
end = source.find("\n    private fun letters(", start)
if start < 0 or end < 0:
    raise SystemExit("FEHLER: Grenzen der Akkordzeilen-Zuordnung nicht gefunden.")

replacement = r'''    private fun attachChordRows(chordRows:List<LayoutLine>,textRows:List<LayoutLine>):Pair<Map<LayoutLine,MutableList<LayoutLine>>,List<LayoutLine>> {
        data class Match(val chord:LayoutLine,val lyric:LayoutLine,val score:Float)
        val matches=mutableListOf<Match>()
        chordRows.forEach { chordLine ->
            val cLeft=chordLine.tokens.minOfOrNull{it.x} ?: chordLine.x
            val cRight=chordLine.tokens.maxOfOrNull{it.x+it.width} ?: (chordLine.x+1f)
            val maxDistance=max(28f,chordLine.height*3.0f)
            textRows.forEach textLoop@{ textLine ->
                val distance=abs(textLine.y-chordLine.y)
                if(distance>maxDistance) return@textLoop
                val tLeft=textLine.tokens.minOfOrNull{it.x} ?: textLine.x
                val tRight=textLine.tokens.maxOfOrNull{it.x+it.width} ?: (textLine.x+1f)
                val overlap=(min(cRight,tRight)-max(cLeft,tLeft)).coerceAtLeast(0f)
                val gap=(max(cLeft,tLeft)-min(cRight,tRight)).coerceAtLeast(0f)
                if(overlap<=0f && gap>max(26f,chordLine.height*3.0f)) return@textLoop
                val abovePenalty=if(textLine.y < chordLine.y-chordLine.height*0.25f) 48f else 0f
                val score=distance + gap*2.2f - min(overlap,40f)*0.25f + abovePenalty
                matches += Match(chordLine,textLine,score)
            }
        }
        // Each chord row keeps only its geometrically best lyric candidate.
        // If several chord rows target one lyric row, retain only the strongest
        // match instead of pushing the others onto neighboring short lyric rows.
        val bestPerChord=matches.groupBy{it.chord}.values.mapNotNull{candidates ->
            candidates.minByOrNull{it.score}
        }
        val selected=bestPerChord.groupBy{it.lyric}.values.mapNotNull{candidates ->
            candidates.minByOrNull{it.score}
        }
        val attached=linkedMapOf<LayoutLine,MutableList<LayoutLine>>()
        selected.forEach { match ->
            attached.getOrPut(match.lyric){mutableListOf()}.add(match.chord)
        }
        val assignedChords=selected.map{it.chord}.toSet()
        val unattached=chordRows.filter{it !in assignedChords}
        return attached to unattached
    }
'''
source = source[:start] + replacement + source[end:]

old = '''                    val attached=mutableMapOf<LayoutLine,MutableList<LayoutLine>>()
                    chordRows.forEach { chordLine ->
                        val nearest=textRows.minByOrNull{abs(it.y-chordLine.y)}
                        if(nearest!=null && abs(nearest.y-chordLine.y)<=max(22f,chordLine.height*2.6f))
                            attached.getOrPut(nearest){mutableListOf()}.add(chordLine)
                    }'''
new = '''                    val attached=attachChordRows(chordRows,textRows).first'''
if old in source:
    source = source.replace(old,new,1)
elif new not in source:
    raise SystemExit("FEHLER: Naive TOC-Akkordzuordnung nicht gefunden; Änderung abgebrochen.")

required = [
    "private fun attachChordRows(",
    "data class Match(val chord:LayoutLine,val lyric:LayoutLine,val score:Float)",
    "val bestPerChord=matches.groupBy{it.chord}.values.mapNotNull",
    "val selected=bestPerChord.groupBy{it.lyric}.values.mapNotNull",
    "selected.forEach",
    "val attached=attachChordRows(chordRows,textRows).first",
]
missing = [marker for marker in required if marker not in source]
if missing:
    raise SystemExit("FEHLER: Akkordzuordnungs-Prüfung unvollständig: " + ", ".join(missing))
if "val nearest=textRows.minByOrNull{abs(it.y-chordLine.y)}" in source:
    raise SystemExit("FEHLER: Alte many-to-one Akkordzuordnung ist noch aktiv.")

path.write_text(source, encoding="utf-8")
(root / "SONGBOOK_CHORD_ROW_ALIGNMENT_V3.txt").write_text(
    "Songbook chord-row alignment V3: both PDF import paths use the same "
    "geometric matcher. Each chord row is assigned to its best lyric candidate; "
    "when several chord rows target one lyric row, only the strongest match is kept. "
    "row. Chord symbols and their horizontal anchors inside the selected row "
    "are preserved.\n",
    encoding="utf-8",
)
print("SONGBOOK-CHORD-ROW-ALIGNMENT-V3: PASS")
print("Beide PDF-Importpfade nutzen eine globale 1:1-Zuordnung; Mehrfach-Akkordzeilen auf Kurzzeilen werden verhindert.")
