#!/usr/bin/env python3
"""Use only genuine per-word caption offsets; never fabricate word timing inside phrase captions."""
from pathlib import Path
import os
import re

root = Path(os.environ["PROJECT_DIR"])
path = root / "app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
s = path.read_text(encoding="utf-8")

old = "data class TimedWord(val word:String,val time:Double)"
new = "data class TimedWord(val word:String,val time:Double,val precise:Boolean)"
if old in s:
    s = s.replace(old, new, 1)
elif new not in s:
    raise SystemExit("TimedWord declaration not found")

old_block = re.compile(
    r'(?m)^(?P<indent>[ \t]*)val t=if\(offset\.isFinite\(\)\) base else base\+duration\*k/pieces\.size\.coerceAtLeast\(1\)\r?\n'
    r'(?P=indent)add\(TimedWord\(word,t\)\)'
)
def replace_token_time(match):
    indent = match.group("indent")
    return (
        indent + "// Phrase segments do not provide individual word timestamps.\\n" +
        indent + "val t=base\\n" +
        indent + "add(TimedWord(word,t,offset.isFinite() && pieces.size==1))"
    )
s, replacements = old_block.subn(replace_token_time, s, count=1)
if replacements == 0 and "offset.isFinite() && pieces.size==1" not in s:
    raise SystemExit("Caption token timestamp block not found")

old_chord = """                        val chordTime=if(wordIndex in spoken.indices) spoken[wordIndex].time else spoken[bestStart].time
                        result.put("c_"+lineIndex+"_"+chordIndex,chordTime)"""
new_chord = """                        // Chord timing is persisted only when the matched caption token has
                        // its own timestamp; phrase-start estimates are not word-accurate.
                        if(wordIndex in spoken.indices && spoken[wordIndex].precise) {
                            result.put("c_"+lineIndex+"_"+chordIndex,spoken[wordIndex].time)
                        }"""
if old_chord in s:
    s = s.replace(old_chord, new_chord, 1)
elif "spoken[wordIndex].precise" not in s:
    raise SystemExit("Chord timestamp block not found")

old_word = """                    bestWordMatches.forEach { (wordIndex, captionIndex) ->
                        if (captionIndex in spoken.indices) result.put("w_"+lineIndex+"_"+wordIndex, spoken[captionIndex].time)
                    }"""
new_word = """                    bestWordMatches.forEach { (wordIndex, captionIndex) ->
                        if (captionIndex in spoken.indices && spoken[captionIndex].precise) {
                            result.put("w_"+lineIndex+"_"+wordIndex, spoken[captionIndex].time)
                        }
                    }"""
if old_word in s:
    s = s.replace(old_word, new_word, 1)
elif "captionIndex in spoken.indices && spoken[captionIndex].precise" not in s:
    raise SystemExit("Word timestamp persistence block not found")


# Explicitly type both fetcher result builders and their exception fallbacks.
catch_clause = '}catch(_:Throwable){emptyList()}finally{connection.disconnect()}'
if catch_clause in s:
    s = s.replace(catch_clause, '}catch(_:Throwable){emptyList<Track>()}finally{connection.disconnect()}', 1)
    if catch_clause in s:
        s = s.replace(catch_clause, '}catch(_:Throwable){emptyList<TimedWord>()}finally{connection.disconnect()}', 1)

# Explicitly type only the two caption fetch builders; other buildList calls
# in this file (e.g. chord-label layout) must retain their own inferred types.
track_fn = s.find("fun fetchTracks():List<Track>")
word_fn = s.find("fun fetchWords(track:Track):List<TimedWord>")
if track_fn < 0 or word_fn < track_fn:
    raise SystemExit("Caption fetch function boundaries not found")
track_builder = s.find("buildList{", track_fn, word_fn)
word_builder = s.find("buildList {", word_fn)
if track_builder < 0:
    track_builder = s.find("buildList{", track_fn, word_fn)
if word_builder < 0:
    word_builder = s.find("buildList{", word_fn)
if track_builder < 0 or word_builder < 0:
    raise SystemExit("Caption fetch builders not found")
s = s[:track_builder] + "buildList<Track>{" + s[track_builder + len("buildList{"):]
word_builder = s.find("buildList {", word_fn)
if word_builder >= 0:
    s = s[:word_builder] + "buildList<TimedWord> {" + s[word_builder + len("buildList {"):]
else:
    word_builder = s.find("buildList{", word_fn)
    s = s[:word_builder] + "buildList<TimedWord>{" + s[word_builder + len("buildList{"):]
# Type the corresponding exception fallbacks without touching other methods.
track_end = s.find("fun fetchWords(track:Track)", track_fn)
track_chunk = s[track_fn:track_end]
track_chunk = track_chunk.replace("catch(_:Throwable){emptyList()}", "catch(_:Throwable){emptyList<Track>()}", 1)
s = s[:track_fn] + track_chunk + s[track_end:]
word_fn = s.find("fun fetchWords(track:Track)")
word_end = s.find("\n        val tracks=", word_fn)
word_chunk = s[word_fn:word_end]
word_chunk = word_chunk.replace("catch(_:Throwable){emptyList()}", "catch(_:Throwable){emptyList<TimedWord>()}", 1)
s = s[:word_fn] + word_chunk + s[word_end:]


# Drop stale word/chord timestamps once for each song. Build 1041 and earlier
# could persist fabricated phrase-split timestamps; keep numeric line anchors/manual edits.
cache_anchor = '''        val lines = song.lyrics.lines().map { it.trimEnd() }.filter { it.isNotBlank() }'''
cache_replacement = '''        // One-time migration: discard word/chord timestamps created by the old phrase-splitting algorithm.
        val precisionKey = "caption_precision_v1_" + song.id
        if (!prefs.getBoolean(precisionKey, false)) {
            times.keys().asSequence().filter { it.startsWith("w_") || it.startsWith("c_") }.toList().forEach { times.remove(it) }
            prefs.edit().putString(timeKey, times.toString()).putBoolean(precisionKey, true).apply()
        }

        val lines = song.lyrics.lines().map { it.trimEnd() }.filter { it.isNotBlank() }'''
if cache_anchor in s:
    s = s.replace(cache_anchor, cache_replacement, 1)
elif "caption_precision_v1_" not in s:
    raise SystemExit("Songbook cache migration anchor missing")

# Clearly distinguish genuine word timestamps from line-level/estimated movement.
old_status = '''if (lineTimeCount() > 0)
                                    "Video bereit · Textlauf aktiv · " + lineTimeCount() + " Textmarken"
                                else if (videoDuration > 0.0)'''
new_status = '''if (times.keys().asSequence().any { it.startsWith("w_") })
                                    "Video bereit · Untertitel-Wortmarken aktiv"
                                else if (lineTimeCount() > 0)
                                    "Video bereit · Zeilen-Synchronisierung (geschätzt)"
                                else if (videoDuration > 0.0)'''
if old_status in s:
    s = s.replace(old_status, new_status, 1)
else:
    # Detail screen may use an earlier status initialization variant.
    status_pattern = re.compile(r'''status = label\(\s*if \(times\.length\(\) > 0\)\s*"Synchronisiert: " \+ lineTimeCount\(\) \+ " von " \+ lines\.size \+ " Zeilen"\s*else\s*"Keine Zeitmarken vorhanden – automatische Synchronisierung wird versucht",''')
    s, count = status_pattern.subn('''status = label(
            if (times.keys().asSequence().any { it.startsWith("w_") })
                "Untertitel-Wortmarken aktiv"
            else if (lineTimeCount() > 0)
                "Zeilen-Synchronisierung (geschätzt)"
            else
                "Keine Zeitmarken vorhanden – automatische Synchronisierung wird versucht",''', s, count=1)
    if count == 0 and "Untertitel-Wortmarken aktiv" not in s:
        raise SystemExit("Songbook sync status block not found")

marker = "// SAITENWERK_CAPTION_WORD_PRECISION_V1"
if marker not in s:
    s += "\n" + marker + "\n"

checks = [
    "data class TimedWord(val word:String,val time:Double,val precise:Boolean)",
    "offset.isFinite() && pieces.size==1",
    "spoken[wordIndex].precise",
    "captionIndex in spoken.indices && spoken[captionIndex].precise",
    "Untertitel-Wortmarken aktiv",
    "Zeilen-Synchronisierung (geschätzt)",
    "caption_precision_v1_",
    "buildList<Track>{",
    "buildList<TimedWord>",
    "buildList<TimedWord>{",
    "emptyList<Track>()",
    "emptyList<TimedWord>()",
]
missing = [x for x in checks if x not in s]
if missing:
    raise SystemExit("Caption precision patch incomplete: " + ", ".join(missing))
if "base+duration*k/pieces.size" in s:
    raise SystemExit("Fabricated per-word timing is still present")
path.write_text(s, encoding="utf-8")
print("CAPTION WORD PRECISION: PASS")
