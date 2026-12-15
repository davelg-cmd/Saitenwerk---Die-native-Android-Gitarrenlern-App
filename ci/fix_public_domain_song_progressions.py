from pathlib import Path
import os
import re

root = Path(os.environ.get('PROJECT_DIR', '/mnt/data/saitenwerk1266'))
app = root / 'app/src/main/java/de/saitenwerk/app'
ui_path = app / 'IntelligentSongbook.kt'
progression_path = app / 'PublicDomainSongChordProgressions.kt'
if not ui_path.is_file():
    raise SystemExit('FEHLER: IntelligentSongbook.kt fehlt')

progression_source = r'''package de.saitenwerk.app

/**
 * Quellenbezogene Akkordfolgen für den eingebauten gemeinfreien Songkatalog.
 * Ein Eintrag entspricht exakt einer sichtbaren Liedtextzeile; mehrere Akkorde
 * innerhalb einer Zeile werden gleichmäßig über die Zeile verteilt.
 */
internal object PublicDomainSongChordProgressions {
    private fun normalize(value: String): String = value.lowercase(java.util.Locale.ROOT)
        .replace('ä', 'a').replace('ö', 'o').replace('ü', 'u').replace('ß', 's')
        .replace(Regex("[^a-z0-9 ]"), " ").replace(Regex("\\s+"), " ").trim()

    private val progressions: Map<String, List<List<String>>> = mapOf(
        "am brunnen vor dem tore" to listOf(
            listOf("E"), listOf("H7"), listOf("E"), listOf("E", "H7"),
            listOf("E", "H7"), listOf("E", "A"), listOf("E", "H7"), listOf("E", "H7", "E"),
            listOf("E"), listOf("H7"), listOf("E", "H7"), listOf("E")
        ),
        "die gedanken sind frei" to listOf(
            listOf("C"), listOf("G7"), listOf("C"), listOf("C", "G7", "C"),
            listOf("E7", "Am"), listOf("G7", "C"), listOf("F"), listOf("C", "G7", "C"),
            listOf("C"), listOf("G7"), listOf("C"), listOf("C", "G7", "C"),
            listOf("E7", "Am"), listOf("G7", "C"), listOf("F")
        ),
        "der mond ist aufgegangen" to listOf(
            listOf("F", "B"), listOf("C", "F"), listOf("B", "F"),
            listOf("C", "B"), listOf("C", "F"), listOf("B", "F", "C", "F"),
            listOf("F", "B"), listOf("C", "F"), listOf("B", "F"),
            listOf("C", "B"), listOf("C", "F"), listOf("B", "F", "C", "F")
        ),
        "das wandern ist des mullers lust" to listOf(
            listOf("B", "Es", "B"), listOf("F", "B"), listOf("F", "B"),
            listOf("B", "F"), listOf("Es", "B", "F"), listOf("B", "F"), listOf("B", "F", "B"),
            listOf("B"), listOf("Es", "B"), listOf("F", "B"), listOf("B", "F"),
            listOf("B", "F", "B")
        ),
        "kein schoner land in dieser zeit" to listOf(
            listOf("G", "D"), listOf("G", "D"), listOf("G", "D7", "Em", "D"),
            listOf("G", "G", "D7", "Em", "D7", "G"),
            listOf("G", "D"), listOf("G", "D"), listOf("G", "D7", "Em", "D"),
            listOf("G", "G", "D7", "Em", "D7", "G")
        ),
        "muss i denn zum stadtele hinaus" to listOf(
            listOf("E", "A", "E"), listOf("H7", "E"), listOf("A", "E"),
            listOf("H7", "E"), listOf("H7", "E", "A"), listOf("E"), listOf("H7", "E"),
            listOf("E", "A", "E"), listOf("H7", "E"), listOf("A", "E"),
            listOf("H7", "E", "A"), listOf("E", "H7", "E")
        ),
        "heidenroslein" to listOf(
            listOf("G", "D7"), listOf("G", "C", "D7"), listOf("G"),
            listOf("D7"), listOf("G", "D7"), listOf("G", "C", "D7", "G"), listOf("D7"),
            listOf("G", "D7"), listOf("G", "C", "D7"), listOf("G"),
            listOf("D7"), listOf("G", "D7")
        ),
        "der mai ist gekommen" to listOf(
            listOf("D", "G", "D"), listOf("D"), listOf("G", "D"), listOf("D"),
            listOf("D", "G", "D"), listOf("D"), listOf("G", "D"), listOf("D")
        ),
        "bunt sind schon die walder" to listOf(
            listOf("G"), listOf("D", "G"), listOf("A7", "G", "A7", "D"),
            listOf("G"), listOf("Em", "D"), listOf("C", "G", "D", "G"),
            listOf("G"), listOf("D", "G"), listOf("A7", "G", "A7", "D"),
            listOf("G"), listOf("Em", "D"), listOf("C", "G", "D", "G")
        ),
        "ein jager aus kurpfalz" to listOf(
            listOf("E"), listOf("H7"), listOf("H7"), listOf("E"),
            listOf("H7"), listOf("E", "H7"), listOf("E")
        ),
        "im schonsten wiesengrunde" to listOf(
            listOf("C", "G"), listOf("D7"),
            listOf("G", "C"), listOf("G", "D7", "G"),
            listOf("G", "D"), listOf("G", "C"),
            listOf("G", "D7"), listOf("G"),
            listOf("C", "G", "D7"), listOf("G", "C", "G"),
            listOf("D7", "G"), listOf("G")
        ),
        "wem gott will rechte gunst erweisen" to listOf(
            listOf("C", "Dm", "C"), listOf("G7", "F", "C"),
            listOf("F", "C"), listOf("C", "G7", "C"),
            listOf("C", "Dm", "C"), listOf("G7", "F", "C"),
            listOf("F", "C"), listOf("C", "G7", "C")
        ),
        "guter mond du gehst so stille" to listOf(
            listOf("C7", "F"), listOf("C7", "F"), listOf("C7", "F"),
            listOf("C7", "F"), listOf("F", "C7", "B"), listOf("C7", "F"),
            listOf("C7", "F"), listOf("C7", "F")
        ),
        "horch was kommt von drausen rein" to listOf(
            listOf("C", "G7"), listOf("C"), listOf("C", "G7"),
            listOf("C"), listOf("F", "C", "G7", "C"), listOf("F", "C", "G7", "C")
        ),
        "annchen von tharau" to listOf(
            listOf("F", "C", "F"), listOf("C", "B", "F"),
            listOf("C", "C", "F"), listOf("C", "B", "F"),
            listOf("C", "F", "C"), listOf("F", "C", "F")
        )
    )

    fun forSong(title: String): List<List<String>>? = progressions[normalize(title)]
}
'''

progression_path.write_text(progression_source, encoding='utf-8')
ui = ui_path.read_text(encoding='utf-8')

seed_palettes = {
    'Am Brunnen vor dem Tore': ['E', 'H7', 'A'],
    'Die Gedanken sind frei': ['C', 'G7', 'E7', 'Am', 'F'],
    'Der Mond ist aufgegangen': ['F', 'B', 'C'],
    'Das Wandern ist des Müllers Lust': ['B', 'Es', 'F'],
    'Kein schöner Land in dieser Zeit': ['G', 'D', 'D7', 'Em'],
    'Muss i denn zum Städtele hinaus': ['E', 'A', 'H7'],
    'Heidenröslein': ['G', 'D7', 'C'],
    'Der Mai ist gekommen': ['D', 'G'],
    'Bunt sind schon die Wälder': ['G', 'D', 'A7', 'Em', 'C'],
    'Ein Jäger aus Kurpfalz': ['E', 'H7'],
    'Im schönsten Wiesengrunde': ['G', 'C', 'D', 'D7', 'Am'],
    'Wem Gott will rechte Gunst erweisen': ['C', 'Dm', 'G7', 'F'],
    'Guter Mond, du gehst so stille': ['F', 'C7', 'B'],
    'Horch, was kommt von draußen rein': ['C', 'G7', 'F'],
    'Ännchen von Tharau': ['F', 'C', 'B'],
}
for title, chords in seed_palettes.items():
    pattern = re.compile(r'(Seed\("' + re.escape(title) + r'".*?""",)listOf\([^)]*\)', re.S)
    ui, count = pattern.subn(lambda match: match.group(1) + 'listOf(' + ', '.join('"' + c + '"' for c in chords) + ')', ui, count=1)
    if count != 1:
        raise SystemExit('FEHLER: Akkordpalette nicht eindeutig gefunden: ' + title)

pattern = re.compile(r"        val lines = song\.lyrics\.lines\(\)\.map \{ it\.trimEnd\(\) \}\.filter \{ line ->.*?\n        \}", re.S)
new_lines = r'''        val rawLyricLines = song.lyrics.lines()
        val firstLyricIndex = rawLyricLines.indexOfFirst { raw ->
            raw.replaceFirst(Regex("""^\[\[CHORDS:([^]]+)]]"""), "").isNotBlank()
        }
        val lines = rawLyricLines.mapIndexedNotNull { sourceIndex, raw ->
            val line = raw.trimEnd()
            val lyric = line.replaceFirst(Regex("""^\[\[CHORDS:([^]]+)]]"""), "").trim()
            if (lyric.isBlank() || (sourceIndex != firstLyricIndex && lyric.equals(song.title.trim(), ignoreCase = true))) null
            else line
        }'''
if 'firstLyricIndex' not in ui:
    ui, count = pattern.subn(lambda _: new_lines, ui, count=1)
    if count != 1:
        raise SystemExit('FEHLER: Lyrics-Zeilenfilter nicht eindeutig gefunden')

# Replace the complete legacy "Die Gedanken sind frei" progression block.
# The former prefix-only replacement left the old list entries behind as invalid Kotlin.
if 'val catalogChordProgression = if (song.source.startsWith("builtin:public-domain"))' not in ui:
    progression_block = re.compile(
        r'        val isGedankenSindFrei = song\.title\.trim\(\)\.equals\("Die Gedanken sind frei", ignoreCase = true\)\n'
        r'        val gedankenChordProgression = listOf\(.*?^        \)',
        re.S | re.M
    )
    replacement = '''        val catalogChordProgression = if (song.source.startsWith("builtin:public-domain"))
            PublicDomainSongChordProgressions.forSong(song.title) else null
        val isGedankenSindFrei = song.title.trim().equals("Die Gedanken sind frei", ignoreCase = true)
        val gedankenChordProgression = catalogChordProgression.orEmpty()'''
    ui, count = progression_block.subn(lambda _: replacement, ui, count=1)
    if count != 1:
        raise SystemExit('FEHLER: Vollständiger alter Gedanken-Akkordblock nicht eindeutig gefunden')

anchor = '''        val isGedankenSindFrei = song.title.trim().equals("Die Gedanken sind frei", ignoreCase = true)'''
insert = '''        catalogChordProgression?.forEachIndexed { lineIndex, names ->
            if (lineIndex in lines.indices && names.isNotEmpty() && chordMap.optString(lineIndex.toString()).isBlank()) {
                chordMap.put(lineIndex.toString(), names.joinToString(" · "))
            }
        }
        val isGedankenSindFrei = song.title.trim().equals("Die Gedanken sind frei", ignoreCase = true)'''
if 'catalogChordProgression?.forEachIndexed { lineIndex, names ->' not in ui:
    idx = ui.find(anchor, ui.find('val chordMap = org.json.JSONObject()'))
    if idx < 0:
        raise SystemExit('FEHLER: Katalog-Akkordzuordnung konnte nicht verankert werden')
    ui = ui[:idx] + insert + ui[idx+len(anchor):]

old_visible = '''        val visibleSongChords = if (isGedankenSindFrei) {
            listOf("C", "G7", "E7", "Am", "F")
        } else (song.chords + lines.flatMap { line ->'''
new_visible = '''        val visibleSongChords = if (catalogChordProgression != null) {
            catalogChordProgression.flatten().distinct()
        } else if (isGedankenSindFrei) {
            listOf("C", "G7", "E7", "Am", "F")
        } else (song.chords + lines.flatMap { line ->'''
if 'val visibleSongChords = if (catalogChordProgression != null)' not in ui:
    if ui.count(old_visible) != 1:
        raise SystemExit('FEHLER: sichtbare Akkordliste nicht eindeutig gefunden')
    ui = ui.replace(old_visible, new_visible, 1)

old_summary_fallback = '''            if (lines.isNotEmpty() && chordMap.length() == 0) {
                lines.indices.forEach { lineIndex ->
                    chordMap.put(lineIndex.toString(), song.chords[(lineIndex / 2).coerceAtMost(song.chords.lastIndex)])
                }
            }'''
new_summary_fallback = '''            if (lines.isNotEmpty() && chordMap.length() == 0 && !song.source.startsWith("builtin:public-domain")) {
                lines.indices.forEach { lineIndex ->
                    chordMap.put(lineIndex.toString(), song.chords[(lineIndex / 2).coerceAtMost(song.chords.lastIndex)])
                }
            }'''
if 'chordMap.length() == 0 && !song.source.startsWith("builtin:public-domain")' not in ui:
    if ui.count(old_summary_fallback) != 1:
        raise SystemExit('FEHLER: Zusammenfassungs-Fallback nicht eindeutig gefunden')
    ui = ui.replace(old_summary_fallback, new_summary_fallback, 1)

old_fallback = '''                song.chords.isNotEmpty() -> listOf(song.chords[(lineIndex / 2).coerceAtMost(song.chords.lastIndex)])
                else -> emptyList()'''
new_fallback = '''                catalogChordProgression != null -> catalogChordProgression.getOrNull(lineIndex).orEmpty()
                song.source.startsWith("builtin:public-domain") -> emptyList()
                song.chords.isNotEmpty() -> listOf(song.chords[(lineIndex / 2).coerceAtMost(song.chords.lastIndex)])
                else -> emptyList()'''
if 'catalogChordProgression != null -> catalogChordProgression.getOrNull(lineIndex).orEmpty()' not in ui:
    if ui.count(old_fallback) != 1:
        raise SystemExit('FEHLER: Fallback-Zuordnung für lokale Wiedergabe nicht eindeutig gefunden')
    ui = ui.replace(old_fallback, new_fallback, 1)

ui_path.write_text(ui, encoding='utf-8')

rhythm_path = app / 'SongbookRhythmAnalyzer.kt'
rhythm = rhythm_path.read_text(encoding='utf-8')
extra_rhythms = {
    'kein schoner land in dieser zeit': ('3/4', 80),
    'bunt sind schon die walder': ('6/8', 88),
    'im schonsten wiesengrunde': ('4/4', 100),
    'wem gott will rechte gunst erweisen': ('4/4', 88),
    'guter mond du gehst so stille': ('4/4', 88),
    'horch was kommt von drausen rein': ('2/4', 100),
    'annchen von tharau': ('4/4', 96),
}
for title, (meter, bpm) in extra_rhythms.items():
    entry = f'"{title}" to FolkSource("{meter}", {bpm})'
    if entry not in rhythm:
        anchor = '        "heidenroslein" to FolkSource("6/8", 88)'
        if rhythm.count(anchor) != 1:
            raise SystemExit('FEHLER: Rhythmusanker nicht eindeutig gefunden: ' + title)
        rhythm = rhythm.replace(anchor, anchor + ',\n        ' + entry, 1)
rhythm_path.write_text(rhythm, encoding='utf-8')

def normalize_title(value: str) -> str:
    return re.sub(r'\s+', ' ', re.sub(r'[^a-z0-9 ]', ' ', value.lower().replace('ä','a').replace('ö','o').replace('ü','u').replace('ß','s'))).strip()

required_titles = [
    'Am Brunnen vor dem Tore', 'Die Gedanken sind frei', 'Der Mond ist aufgegangen',
    'Das Wandern ist des Müllers Lust', 'Kein schöner Land in dieser Zeit',
    'Muss i denn zum Städtele hinaus', 'Heidenröslein', 'Der Mai ist gekommen',
    'Bunt sind schon die Wälder', 'Ein Jäger aus Kurpfalz', 'Im schönsten Wiesengrunde',
    'Wem Gott will rechte Gunst erweisen', 'Guter Mond, du gehst so stille',
    'Horch, was kommt von draußen rein', 'Ännchen von Tharau'
]
for title in required_titles:
    if f'"{normalize_title(title)}" to listOf(' not in progression_source:
        raise SystemExit('FEHLER: Akkordfolge fehlt für ' + title)
if 'catalogChordProgression != null -> catalogChordProgression.getOrNull(lineIndex).orEmpty()' not in ui:
    raise SystemExit('FEHLER: Zeilenbezogener Player-Fallback fehlt')
if 'firstLyricIndex' not in ui:
    raise SystemExit('FEHLER: erste Textzeile wird nicht geschützt')
# Validate that every chord row maps one-to-one to an actual nonblank lyric line.
# This catches silent drift when a built-in song's lyrics are edited later.
for title in required_titles:
    seed_match = re.search(r'Seed\\("' + re.escape(title) + r'".*?"""(.*?)"""', ui, re.S)
    if seed_match is None:
        raise SystemExit('FEHLER: Liedtext nicht gefunden für ' + title)
    lyric_rows = [line.strip() for line in seed_match.group(1).splitlines() if line.strip()]
    lyric_rows = [line for index, line in enumerate(lyric_rows)
                  if index == 0 or line.casefold() != title.casefold()]
    key = normalize_title(title)
    progression_match = re.search(
        r'        "' + re.escape(key) + r'" to listOf\\((.*?)\\n        \\)',
        progression_source, re.S
    )
    if progression_match is None:
        raise SystemExit('FEHLER: Akkordzeilen fehlen für ' + title)
    chord_rows = len(re.findall(r'listOf\\(', progression_match.group(1)))
    if chord_rows != len(lyric_rows):
        raise SystemExit(
            f'FEHLER: {title}: {chord_rows} Akkordzeilen für {len(lyric_rows)} Liedtextzeilen'
        )
    if len(set(re.findall(r'"([A-G](?:#|b)?(?:m|maj7|7|sus4|dim)?|H7|Es)"', progression_match.group(1)))) < 2:
        raise SystemExit('FEHLER: Akkordfolge enthält keine echte Harmoniewechsel: ' + title)

print('PUBLIC-DOMAIN SONG PROGRESSIONS: PASS – 15/15 Titel mit zeilenbezogenen Akkordereignissen; erste Liedzeile bleibt erhalten; Katalog-Fallback wiederholt keine Akkordpalette.')
