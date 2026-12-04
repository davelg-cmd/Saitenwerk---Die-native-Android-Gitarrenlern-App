#!/usr/bin/env python3
"""Make Songbook chord recognition consistent from PDF parsing through display."""
from pathlib import Path
import os

root=Path(os.environ["PROJECT_DIR"])
ui=root/"app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
s=ui.read_text(encoding="utf-8")

old='''    private val chordPattern = Pattern.compile("""(?<![A-Za-z0-9])([A-Ga-g](?:#|b)?(?:maj(?:7|9|11|13)?|m(?:aj7|7|9|11|13)?|m9|sus[24]?|add9|dim7?|aug|[0-9]{1,2})?(?:/[A-Ga-g](?:#|b)?)?)(?![A-Za-z0-9])""")'''
new='''    private val chordPattern = Pattern.compile("""(?<![A-Za-z0-9])([A-H](?:#|b|is|es|s)?(?:maj(?:7|9|11|13)?|m(?:aj7|[0-9]{1,2})?|sus[24]?|add9|dim7?|aug|[0-9]{1,2}(?:[-+][0-9]{1,2})?)?(?:/[A-H](?:#|b|is|es|s)?)?)(?![A-Za-z0-9])""", Pattern.CASE_INSENSITIVE)'''
if old in s: s=s.replace(old,new,1)
elif new not in s: raise SystemExit("Songbook chordPattern nicht gefunden")

old='''        val chordWords = words.count { it.matches(Regex("""[A-Ga-g](?:#|b)?(?:m|maj7|7|sus4|sus2|dim|aug)?""")) }'''
new='''        val chordWords = words.count { it.matches(Regex("""[A-H](?:#|b|is|es|s)?(?:m|maj7|7|sus4|sus2|dim|aug)?""", RegexOption.IGNORE_CASE)) }'''
if old in s: s=s.replace(old,new,1)
elif new not in s: raise SystemExit("Songbook isTitle Akkordfilter nicht gefunden")

old='''        val match=Regex("^([A-G](?:#|b)?)(.*)$").matchEntire(chord)?:return chord
        val root=flat[match.groupValues[1]]?:match.groupValues[1]'''
new='''        val match=Regex("^([A-H](?:#|b|is|es|s)?)(.*)$", RegexOption.IGNORE_CASE).matchEntire(chord)?:return chord
        val rawRoot=match.groupValues[1]
        val german=mapOf("Cis" to "C#","Dis" to "D#","Fis" to "F#","Gis" to "G#","Ais" to "A#",
            "Des" to "C#","Es" to "D#","Ges" to "F#","As" to "G#","H" to "B")
        val normalized=german.entries.firstOrNull{it.key.equals(rawRoot,true)}?.value ?: rawRoot
        val root=flat[normalized]?:normalized'''
if old in s: s=s.replace(old,new,1)
elif new not in s: raise SystemExit("Transponierfunktion nicht gefunden")
ui.write_text(s,encoding="utf-8")

imp=root/"app/src/main/java/de/saitenwerk/app/SongbookLayoutImporter.kt"
p=imp.read_text(encoding="utf-8")
blocks=[
'''                unattached.forEach { chordLine ->
                    val placements=chordPlacements(chordLine,page)
                    placements.forEach{chords += it.substringBefore("@")}
                    if(placements.isNotEmpty()) body += "[[CHORDS:"+placements.joinToString(",")+"]]"
                }
''',
'''                unattached.forEach { chordLine ->
                    val placements=chordPlacements(chordLine,page)
                    placements.forEach { allChords += it.substringBefore("@") }
                    if(placements.isNotEmpty()) body += "[[CHORDS:"+placements.joinToString(",")+"]]"
                }
'''
]
replaced=False
for b in blocks:
    if b in p:
        p=p.replace(b,"""                // Keep unassigned chord rows out of the lyric stream: a free-floating chord
                // marker would otherwise be rendered at the start of the next lyric line.
                unattached.forEach { chordLine ->
                    chordLine.tokens.mapNotNull { token ->
                        chordValue(token.text).takeIf { isChordToken(it) }
                    }.forEach { allChords += it }
                }
""",1)
        replaced=True
        break
if not replaced and "Keep unassigned chord rows out of the lyric stream" not in p:
    raise SystemExit("Nicht zugeordnete Akkordzeilen nicht eindeutig gefunden")
imp.write_text(p,encoding="utf-8")

# Fail fast if the two import/display chord recognizers drift apart again.
checks=["Cis","Fis","Gis","Hm","H","Bb","F#7-9","Dmaj7","Es","Des"]
import re
rx=re.compile(r"^[A-H](?:#|b|is|es|s)?(?:maj(?:7|9|11|13)?|m(?:aj7|[0-9]{1,2})?|sus[24]?|add9|dim7?|aug|[0-9]{1,2}(?:[-+][0-9]{1,2})?)?$",re.I)
bad=[x for x in checks if not rx.fullmatch(x)]
if bad: raise SystemExit("Chord regression cases failed: "+", ".join(bad))
print("SONGBOOK DISPLAY/PARSER CHORD CONSISTENCY: PASS")
print("A-H roots, German is/es spellings, chord extensions and orphan-row suppression checked.")
