#!/usr/bin/env python3
"""Use explicit lyric offsets for sourced public-domain song chord events."""
from pathlib import Path
import os, re

root = Path(os.environ["PROJECT_DIR"])
app = root / "app/src/main/java/de/saitenwerk/app"
ui_path = app / "IntelligentSongbook.kt"
progression_path = app / "PublicDomainSongChordProgressions.kt"
if not ui_path.is_file() or not progression_path.is_file():
    raise SystemExit("FEHLER: Gemeinfreier Songkatalog oder Songbook-Renderer fehlt.")
ui = ui_path.read_text(encoding="utf-8")
progressions = progression_path.read_text(encoding="utf-8")

heiden_stanzas = [
    [
        [("G", 0), ("D7", 25)],
        [("G", 0), ("C", 8), ("D7", 16)],
        [("G", 0)],
        [("D7", 0)],
        [("G", 0), ("D7", 17)],
        [("G", 0), ("C", 9), ("D7", 18), ("G", 26)],
        [("D7", 0)],
    ],
    [
        [("G", 0), ("D7", 25)],
        [("G", 0), ("C", 8), ("D7", 16)],
        [("G", 0)],
        [("D7", 0)],
        [("G", 0), ("D7", 21)],
        [("G", 0), ("C", 9), ("D7", 18), ("G", 26)],
        [("D7", 0)],
    ],
    [
        [("G", 0), ("D7", 20)],
        [("G", 3), ("C", 11), ("D7", 19)],
        [("G", 0)],
        [("D7", 0)],
        [("G", 0), ("D7", 14)],
        [("G", 0), ("C", 9), ("D7", 18), ("G", 26)],
        [("D7", 0)],
    ],
]
heiden_rows = [row for stanza in heiden_stanzas for row in stanza]
bunt_stanzas = [
    [
        [("G", 0), ("D", 20), ("G", 23)],
        [("G", 0), ("D7", 16), ("G", 19)],
        [("D", 0), ("A7", 8), ("D", 17), ("D7", 23)],
        [("G", 0), ("Em", 5), ("C", 13)],
        [("Am", 0), ("A7", 6), ("D", 12), ("D7", 15)],
        [("G", 0), ("D7", 7), ("G", 16)],
    ],
    [
        [("G", 0), ("D", 14), ("G", 18)],
        [("G", 0), ("D7", 13), ("G", 16)],
        [("D", 0), ("A7", 6), ("D", 13), ("D7", 20)],
        [("G", 0), ("Em", 3), ("C", 12)],
        [("Am", 0), ("A7", 6), ("D", 15), ("D7", 20)],
        [("G", 0), ("D7", 8), ("G", 15)],
    ],
    [
        [("G", 0), ("D", 14), ("G", 19)],
        [("G", 0), ("D7", 16), ("G", 19)],
        [("D", 0), ("A7", 6), ("D", 13), ("D7", 17)],
        [("G", 0), ("Em", 6), ("C", 13)],
        [("Am", 0), ("A7", 9), ("D", 15), ("D7", 17)],
        [("G", 0), ("D7", 8), ("G", 16)],
    ],
    [
        [("G", 0), ("D", 15), ("G", 18)],
        [("G", 0), ("D7", 13), ("G", 15)],
        [("D", 0), ("A7", 7), ("D", 13), ("D7", 19)],
        [("G", 0), ("Em", 6), ("C", 12)],
        [("Am", 0), ("A7", 7), ("D", 13), ("D7", 16)],
        [("G", 0), ("D7", 7), ("G", 12)],
    ],
]
bunt_rows = [row for stanza in bunt_stanzas for row in stanza]
kein_schoener_land_rows = [
    [("G", 13), ("D", 28)],
    [("G", 13), ("D", 28)],
    [("G", 11), ("D", 29)],
    [("G", 10)],
    [("G", 9), ("D", 23)],
    [("G", 9), ("D", 22)],
    [("G", 10), ("D", 29)],
    [("G", 9)],
    [("G", 13), ("D", 28)],
    [("G", 13), ("D", 28)],
    [("G", 12), ("D", 34)],
    [("G", 11)],
    [("G", 15), ("D", 25)],
    [("G", 12), ("D", 25)],
    [("G", 10), ("D", 22)],
    [("G", 9)],
]
wem_gott_base = [
    [("C", 4), ("C", 27)],
    [("Dm", 4), ("C", 22), ("G7", 28)],
    [("G7", 0), ("F", 4), ("C", 12), ("F", 25)],
    [("C", 3), ("G7", 26), ("C", 30)],
]

def replace_song_rows(source: str, key: str, rows: list[list[tuple[str, int]]]) -> str:
    pattern = re.compile(r'("' + re.escape(key) + r'" to listOf\()(.*?)(\n        \))', re.S)
    block = '"' + key + '" to listOf(\n' + ',\n'.join(
        '            listOf(' + ', '.join(f'"{name}@#{offset}"' for name, offset in row) + ')'
        for row in rows
    ) + '\n        )'
    result, count = pattern.subn(lambda _m: block, source, count=1)
    if count != 1:
        raise SystemExit("FEHLER: Akkordfolge nicht eindeutig gefunden: " + key)
    return result

progressions = replace_song_rows(progressions, "heidenroslein", heiden_rows)
progressions = replace_song_rows(progressions, "bunt sind schon die walder", bunt_rows)
progressions = replace_song_rows(progressions, "kein schoner land in dieser zeit", kein_schoener_land_rows)
progressions = replace_song_rows(progressions, "wem gott will rechte gunst erweisen", wem_gott_base * 4)
progressions = progressions.replace(
    " * Ein Eintrag entspricht exakt einer sichtbaren Liedtextzeile; mehrere Akkorde\n * innerhalb einer Zeile werden gleichmäßig über die Zeile verteilt.",
    " * Ein Eintrag entspricht exakt einer sichtbaren Liedtextzeile. Mehrere Akkorde\n * tragen explizite Zeichenpositionen als name@#offset; es gibt keine Gleichverteilung."
)
progression_path.write_text(progressions, encoding="utf-8")

def replace_once(old: str, new: str, label: str, expected: int = 1):
    global ui
    count = ui.count(old)
    if count != expected:
        raise SystemExit(f"FEHLER: {label}: {count} statt {expected} Treffer")
    ui = ui.replace(old, new, expected)

replace_once('chordMap.put(lineIndex.toString(), names.joinToString(" · "))',
             'chordMap.put(lineIndex.toString(), names.joinToString(","))', "Katalog-Akkordmap")
replace_once('chordMap.put(index.toString(), chordNames.joinToString(" · "))',
             'chordMap.put(index.toString(), chordNames.joinToString(","))', "Gedanken-Akkordmap")
replace_once('catalogChordProgression.flatten().distinct()',
             'catalogChordProgression.flatten().map { it.substringBefore("@").trim() }.filter { it.isNotBlank() }.distinct()',
             "sichtbare Akkordliste")
replace_once('isGedankenSindFrei -> gedankenChordProgression.getOrNull(lineIndex).orEmpty()',
             'isGedankenSindFrei -> gedankenChordProgression.getOrNull(lineIndex).orEmpty().map { it.substringBefore("@").trim() }',
             "Gedanken-Player")
replace_once('catalogChordProgression != null -> catalogChordProgression.getOrNull(lineIndex).orEmpty()',
             'catalogChordProgression != null -> catalogChordProgression.getOrNull(lineIndex).orEmpty().map { it.substringBefore("@").trim() }',
             "Katalog-Player")
replace_once('val mapped = chordMap.optString(lineIndex.toString(), "").split("·").map { it.trim() }.filter { it.isNotBlank() }',
             'val mapped = chordMap.optString(lineIndex.toString(), "").split(",").map { it.trim() }.filter { it.isNotBlank() }',
             "Overlay-Akkordmap")
replace_once('val chordFromMap = chordMap.optString(index.toString(), "").split("·")\n                .firstOrNull()?.trim().orEmpty()',
             'val chordFromMap = chordMap.optString(index.toString(), "").substringBefore(",").substringBefore("@").trim()',
             "aktueller Overlay-Akkord")
replace_once('val fallback = chordMap.optString(lineIndex.toString(), "").split("·")\n                .map { it.trim() }.filter { it.isNotBlank() }',
             'val fallback = chordMap.optString(lineIndex.toString(), "").split(",")\n                .map { it.substringBefore("@").trim() }.filter { it.isNotBlank() }',
             "Akkorde für lokale Wiedergabe")

old_timeline = '''                    val mapped = chordMap.optString(lineIndex.toString(), "").split(",").map { it.trim() }.filter { it.isNotBlank() }
                    val names = tagged.ifEmpty { mapped }.ifEmpty {
                        if (song.chords.isNotEmpty()) listOf(song.chords[(lineIndex / 2).coerceAtMost(song.chords.lastIndex)]) else emptyList()
                    }
                    names.forEachIndexed { i, name -> add(KaraokeChord(lineIndex, i.toFloat() / names.size.coerceAtLeast(1), name)) }'''
new_timeline = '''                    val mapped = chordMap.optString(lineIndex.toString(), "").split(",").map { it.trim() }.filter { it.isNotBlank() }
                    val names = tagged.ifEmpty { mapped }.ifEmpty {
                        if (song.chords.isNotEmpty()) listOf(song.chords[(lineIndex / 2).coerceAtMost(song.chords.lastIndex)]) else emptyList()
                    }
                    val lyricText = line.replaceFirst(Regex("""^\\[\\[CHORDS:[^]]+]]"""), "")
                    names.forEach { rawEvent ->
                        val parts = rawEvent.split("@", limit = 2)
                        val name = parts.firstOrNull()?.trim().orEmpty()
                        val rawPosition = parts.getOrNull(1).orEmpty()
                        val position = if (rawPosition.startsWith("#")) {
                            (rawPosition.drop(1).toFloatOrNull()?.takeIf { it.isFinite() } ?: 0f) /
                                lyricText.length.coerceAtLeast(1)
                        } else rawPosition.toFloatOrNull()?.takeIf { it.isFinite() } ?: 0f
                        if (name.isNotBlank()) add(KaraokeChord(lineIndex, position.coerceIn(0f, 1f), name))
                    }'''
replace_once(old_timeline, new_timeline, "Overlay-Timeline")

old_render = '''            val fallback=chords.optString(index.toString(),"")
            val entries=if(payload.isNotBlank()) payload.split(",") else if(fallback.isNotBlank()) listOf(fallback+"@0") else emptyList()'''
new_render = '''            val fallback=chords.optString(index.toString(),"")
            val fallbackEntries=fallback.split(",").map { raw ->
                val entry=raw.trim()
                if (entry.isBlank()) "" else if (entry.contains("@")) entry else entry+"@#0"
            }.filter { it.isNotBlank() }
            val entries=if(payload.isNotBlank()) payload.split(",") else fallbackEntries'''
replace_once(old_render, new_render, "statische Akkordzeilen")

old_seed = '''                val values = android.content.ContentValues().apply {
                    put("title", song.title); put("artist", song.artist); put("lyrics", song.lyrics)
                    put("chords", JSONArray(song.chords).toString()); put("source", "builtin:public-domain")'''
new_seed = '''                val canonicalChords = PublicDomainSongChordProgressions.forSong(song.title)
                    ?.flatten()?.map { it.substringBefore("@").trim() }?.filter { it.isNotBlank() }?.distinct()
                    ?: song.chords
                val values = android.content.ContentValues().apply {
                    put("title", song.title); put("artist", song.artist); put("lyrics", song.lyrics)
                    put("chords", JSONArray(canonicalChords).toString()); put("source", "builtin:public-domain")'''
if old_seed in ui:
    replace_once(old_seed, new_seed, "konsistente Akkordpalette")
elif 'canonicalChords = PublicDomainSongChordProgressions.forSong(song.title)' in ui:
    print("Katalog-Seed: kanonische Akkordpalette bereits vorhanden")
else:
    print("Katalog-Seed: Legacy-Einfügepunkt nicht vorhanden; vorhandene Seed-Implementierung bleibt unverändert")

if 'i.toFloat() / names.size.coerceAtLeast(1)' in ui:
    raise SystemExit("FEHLER: Gleichverteilung der Katalogakkorde ist weiterhin aktiv.")
if 'rawPosition.startsWith("#")' not in ui:
    raise SystemExit("FEHLER: Explizite Akkordpositionen werden im Overlay nicht gelesen.")
if 'fallbackEntries=fallback.split(",")' not in ui:
    raise SystemExit("FEHLER: Explizite Akkordpositionen werden in der Songansicht nicht gelesen.")

def extract_rows(key: str):
    match = re.search(r'"' + re.escape(key) + r'" to listOf\((.*?)\n        \)', progressions, re.S)
    if not match:
        raise SystemExit("FEHLER: Katalogeintrag fehlt: " + key)
    rows = []
    for row in re.findall(r'listOf\(([^()]*)\)', match.group(1)):
        events = []
        for raw in re.findall(r'"([^"]+)"', row):
            name, sep, position = raw.partition("@")
            offset = int(position[1:]) if sep and position.startswith("#") and position[1:].isdigit() else (None if not sep else -1)
            if not name or offset == -1:
                raise SystemExit("FEHLER: Ungültiger Akkordanker: " + raw)
            events.append((name, offset))
        if len(events) > 1 and any(offset is None for _, offset in events):
            raise SystemExit("FEHLER: Mehrere Akkorde ohne explizite Textposition in " + key)
        rows.append(events)
    return rows

catalog_titles = [
    ("Am Brunnen vor dem Tore", "am brunnen vor dem tore"),
    ("Die Gedanken sind frei", "die gedanken sind frei"),
    ("Der Mond ist aufgegangen", "der mond ist aufgegangen"),
    ("Das Wandern ist des Müllers Lust", "das wandern ist des mullers lust"),
    ("Kein schöner Land in dieser Zeit", "kein schoner land in dieser zeit"),
    ("Muss i denn zum Städtele hinaus", "muss i denn zum stadtele hinaus"),
    ("Heidenröslein", "heidenroslein"),
    ("Der Mai ist gekommen", "der mai ist gekommen"),
    ("Bunt sind schon die Wälder", "bunt sind schon die walder"),
    ("Ein Jäger aus Kurpfalz", "ein jager aus kurpfalz"),
    ("Im schönsten Wiesengrunde", "im schonsten wiesengrunde"),
    ("Wem Gott will rechte Gunst erweisen", "wem gott will rechte gunst erweisen"),
    ("Guter Mond, du gehst so stille", "guter mond du gehst so stille"),
    ("Horch, was kommt von draußen rein", "horch was kommt von drausen rein"),
    ("Ännchen von Tharau", "annchen von tharau"),
]
for title, key in catalog_titles:
    seed = re.search(r'Seed\("' + re.escape(title) + r'".*?"""(.*?)"""', ui, re.S)
    if not seed:
        raise SystemExit("FEHLER: Liedtext fehlt: " + title)
    lyrics = [line.strip() for line in seed.group(1).splitlines() if line.strip()]
    rows = extract_rows(key)
    if len(rows) != len(lyrics):
        raise SystemExit(f"FEHLER: {title}: {len(rows)} Akkordzeilen / {len(lyrics)} Textzeilen")
    for index, events in enumerate(rows):
        if not events:
            raise SystemExit(f"FEHLER: {title}, Zeile {index+1}: keine Akkordereignisse")
        if len(events) > 4:
            raise SystemExit(f"FEHLER: {title}, Zeile {index+1}: unplausible Akkorddichte ({len(events)})")
        if len(events) > 1 and any(offset is None for _, offset in events):
            raise SystemExit(f"FEHLER: {title}, Zeile {index+1}: mehrere Akkorde ohne Textanker")
        positions = [offset for _, offset in events if offset is not None]
        if positions != sorted(positions):
            raise SystemExit(f"FEHLER: {title}, Zeile {index+1}: Akkordanker nicht aufsteigend")
        for _, offset in events:
            if offset is not None and offset > len(lyrics[index]):
                raise SystemExit(f"FEHLER: {title}, Zeile {index+1}: Akkordanker außerhalb des Textes")

chord_library_source = (app / "MainActivity.kt").read_text(encoding="utf-8")
chord_names = re.findall(r'ChordShape\("([^"]+)"', chord_library_source)
available_chords = set(chord_names)
if len(chord_names) != len(available_chords):
    raise SystemExit("FEHLER: Doppelte Akkordnamen in ChordLibrary.")
used_chords = {
    name
    for _, key in catalog_titles
    for row in extract_rows(key)
    for name, _ in row
}
missing_chords = sorted(used_chords - available_chords)
if missing_chords:
    raise SystemExit("FEHLER: Griffbilder fehlen in ChordLibrary: " + ", ".join(missing_chords))

ui_path.write_text(ui, encoding="utf-8")
(root / "PUBLIC_DOMAIN_SONG_CHORD_SOURCES.md").write_text('''# Quellen und Akkordpositionen – gemeinfreier Songkatalog

Die Liedtexte und historischen Melodien sind gemeinfrei. Akkordpositionen werden als Zeichenoffsets zur sichtbaren Textzeile gespeichert (Akkord@#Offset); sie werden nicht mehr pauschal gleichmäßig verteilt.

## Heidenröslein
- Text: Johann Wolfgang von Goethe; Melodie: Heinrich Werner.
- Gewählte Gitarrenfassung: G-Dur, G / C / D7; die drei Strophen verwenden dieselbe Melodieform.
- Akkordpositionen nach der veröffentlichten Gitarrenfassung: https://www.gitarrenbeginner.de/heidenroeslein-akkorde/
- Die Zeichenoffsets sind auf die sichtbaren Saitenwerk-Zeilen übertragen.

## Bunt sind schon die Wälder
- Text: Johann Gaudenz von Salis-Seewis; Melodie: Johann Friedrich Reichardt; G-Dur, 6/8.
- Gewählte Gitarrenfassung und Akkordzuordnung: https://de.wikibooks.org/wiki/Liederbuch/_Bunt_sind_schon_die_W%C3%A4lder
- Die Wikibooks-Fassung steht unter CC BY-SA 4.0; bei Weitergabe dieser Bearbeitung ist die entsprechende Namensnennung und Share-Alike-Bedingung zu beachten.
- Die Akkordwechsel sind anhand der Text-/Silbenpositionen verankert. Für die abweichende dritte Strophe in Saitenwerk wird dieselbe Melodie- und Harmoniefolge auf die dort verwendeten Wörter übertragen.

## Kein schöner Land in dieser Zeit
- Text und Melodie: Anton Wilhelm von Zuccalmaglio.
- Gewählte Gitarrenfassung: G-Dur, G und D; Akkordpositionen nach https://mandoline-instrument.de/lieder/kein-schoener-land/
- Die Akkordbearbeitung der Quelle steht unter CC BY-SA 4.0. Die Zeichenoffsets sind auf die sichtbaren Saitenwerk-Zeilen übertragen.

## Wem Gott will rechte Gunst erweisen
- Text: Joseph von Eichendorff; Melodie: Friedrich Theodor Fröhlich; C-Dur, 4/4.
- Gitarrenblatt mit positionsgenauer Akkordzuordnung C, Dm, G7 und F: https://www.kinder-wollen-singen.de/song/pdf/wem-gott-will-rechte-gunst-erweisen-gitarre.pdf
- Die Noten und Akkorde sind von der Quelle ausdrücklich unter CC0 1.0 freigegeben. Das harmonische Schema der ersten Strophe wird für die wiederkehrende Melodie der weiteren Saitenwerk-Strophen übernommen.

## Muss i denn zum Städtele hinaus
- Für die E-Dur-Fassung sind E, A und B7 in der historischen Notenvorlage belegt: https://www.kinder-wollen-singen.de/song/pdf/muss-i-denn-zum-staedtele-hinaus.pdf
- Die derzeitige Saitenwerk-Textfassung weicht in der Zeileneinteilung von der Notenvorlage ab. Daher werden hier vorerst keine zusätzlichen Textanker erfunden; die Akkordpositionen bleiben je sichtbarer Zeile konservativ.

## Weitere Titel
Für Titel ohne geprüfte positionsgenaue Gitarrenfassung bleibt vorerst höchstens ein Akkordereignis je Textzeile hinterlegt. Das ist bewusst konservativ und kein Anspruch auf eine vollständige harmonische Transkription.
''', encoding="utf-8")
print(f"PUBLIC-DOMAIN-CHORD-ANCHORS-V2: PASS – 15 Titel, explizite Textpositionen, max. 4 Akkorde je Zeile, {len(available_chords)} eindeutige Griffbilder, keine fehlenden Akkordformen.")
