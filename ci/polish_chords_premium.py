#!/usr/bin/env python3
"""Kompakte, eigenständige Akkordbibliothek ohne Blitztrainer-Verknüpfung."""
from pathlib import Path
import os

target = Path(os.environ["PROJECT_DIR"]) / "app/src/main/java/de/saitenwerk/app/MainActivity.kt"
source = target.read_text(encoding="utf-8")
start = source.find("class ChordsFragment : Fragment(), SaitenWerkBackHandler {")
end = source.find("\nclass ", start + 10)
if start < 0 or end < 0:
    raise SystemExit("FEHLER: ChordsFragment-Grenzen nicht eindeutig.")
block = source[start:end]

# Der Verweis wird in jedem Fall entfernt – auch aus bereits erzeugten V2-Ständen.
footer_start = block.find('        val footer = a.button("⚡  Akkord-Blitztrainer öffnen")')
if footer_start >= 0:
    footer_end_marker = '        page.addView(footer, LinearLayout.LayoutParams(-1, a.dp(52)).apply { topMargin = a.dp(18) })'
    footer_end = block.find(footer_end_marker, footer_start)
    if footer_end < 0:
        raise SystemExit("FEHLER: Ende des Blitztrainer-Fußbereichs nicht gefunden.")
    footer_end += len(footer_end_marker)
    block = block[:footer_start] + block[footer_end:]
if "Akkord-Blitztrainer öffnen" in block or "launchChordQuiz = true" in block:
    raise SystemExit("FEHLER: Blitztrainer-Verweis in der Akkordbibliothek verblieben.")

marker = "SAITENWERK_CHORDS_PREMIUM_V3"
if marker in block:
    source = source[:start] + block + source[end:]
    target.write_text(source, encoding="utf-8")
    print("CHORDS PREMIUM V3: PASS – Navigation entfernt; Design bereits integriert.")
    raise SystemExit(0)

def replace(old, new, label, expected=1):
    global block
    count = block.count(old)
    if count != expected:
        raise SystemExit(f"FEHLER: {label}: {count} Treffer, erwartet {expected}.")
    block = block.replace(old, new, expected)

replace("    // SAITENWERK_CHORDS_PREMIUM_V2",
        "    // SAITENWERK_CHORDS_PREMIUM_V2\n    // SAITENWERK_CHORDS_PREMIUM_V3", "Versionsmarker")
replace("setPadding(a.dp(20), a.dp(16), a.dp(20), a.dp(32))",
        "setPadding(a.dp(12), a.dp(7), a.dp(12), a.dp(14))", "Kompaktes Seitenraster")
replace('''        page.addView(a.title("Akkorde"))
        page.addView(a.body("Deine Akkordbibliothek · entdecken, anhören und sicher greifen"))

''', "", "Doppelte Seitenüberschrift")
hero_start = block.find("        val total = ChordLibrary.all.distinctBy { it.name }.size")
hero_end = block.find("        val searchWrap =", hero_start)
if hero_start < 0 or hero_end < 0:
    raise SystemExit("FEHLER: Kopfbereich der Akkordbibliothek nicht gefunden.")
compact_header = '''        val total = ChordLibrary.all.distinctBy { it.name }.size
        val hero = a.card().apply { radius = a.dp(16).toFloat(); strokeColor = a.getColor(R.color.sw_color_outline); strokeWidth = a.dp(1) }
        val heroBox = LinearLayout(a).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(a.dp(13), a.dp(10), a.dp(13), a.dp(10))
            background = android.graphics.drawable.GradientDrawable().apply {
                cornerRadius = a.dp(16).toFloat()
                setColor(a.getColor(R.color.sw_color_surface))
            }
        }
        heroBox.addView(TextView(a).apply {
            text = "DEIN AKKORD-ATLAS"
            textSize = 10f; letterSpacing = .13f
            typeface = SaitenwerkTypography.semiBold(a)
            setTextColor(a.getColor(R.color.sw_color_accent_bright))
        })
        heroBox.addView(TextView(a).apply {
            text = "$total Akkorde · vollständig durchsuchbar"
            textSize = 16f; typeface = SaitenwerkTypography.semiBold(a)
            setTextColor(a.getColor(R.color.sw_color_text_primary)); setPadding(0, a.dp(3), 0, 0)
        })
        hero.addView(heroBox)
        page.addView(hero, LinearLayout.LayoutParams(-1, -2).apply { bottomMargin = a.dp(9) })

'''
block = block[:hero_start] + compact_header + block[hero_end:]
replace("setPadding(a.dp(14), 0, a.dp(12), 0)", "setPadding(a.dp(11), 0, a.dp(10), 0)", "Suchfeld-Abstand")
replace("a.dp(54)", "a.dp(46)", "Suchfeld-Höhe", expected=2)
replace("a.dp(48)).apply { bottomMargin = a.dp(15)", "a.dp(40)).apply { bottomMargin = a.dp(8)", "Filterleiste")
replace("setPadding(a.dp(15), a.dp(15), a.dp(14), a.dp(15))",
        "setPadding(a.dp(10), a.dp(9), a.dp(9), a.dp(9))", "Karten-Innenabstand")
replace("textSize = 23f; typeface = SaitenwerkTypography.semiBold(a)",
        "textSize = 20f; typeface = SaitenwerkTypography.semiBold(a)", "Akkordnamen")
replace("setPadding(0, a.dp(3), 0, a.dp(9))",
        "setPadding(0, a.dp(2), 0, a.dp(5))", "Karten-Metadaten")
replace("bottomMargin = a.dp(10)", "bottomMargin = a.dp(6)", "Kartenabstand")
replace("text = " + '"Griff ansehen  ›"; textSize = 12f',
        "text = " + '"Griff ansehen  ›"; textSize = 11f', "Kartenaktion")
checks = {
    "alle Akkorde bleiben enthalten": "ChordLibrary.all.distinctBy { it.name }" in block,
    "Suche bleibt erhalten": "search.addTextChangedListener" in block,
    "Filter bleiben erhalten": 'listOf("Alle", "Favoriten", "Dur", "Moll", "Septakkorde", "Sus", "Add", "Power")' in block,
    "Favoriten bleiben erhalten": 'putStringSet(favKey, now)' in block,
    "Griffdiagramm und Audio bleiben erhalten": "ChordDiagramView(a, ch)" in block and "ChordPreviewPlayer.play(ch, a)" in block,
    "kein Blitztrainer-Verweis": "Akkord-Blitztrainer" not in block and "launchChordQuiz = true" not in block,
    "kompaktes V3-Design": marker in block,
}
missing = [k for k,v in checks.items() if not v]
if missing:
    raise SystemExit("FEHLER: Validierung fehlgeschlagen: " + ", ".join(missing))
source = source[:start] + block + source[end:]
target.write_text(source, encoding="utf-8")
print("CHORDS PREMIUM V3: PASS – kompakter Kopf, kleinere Such-/Filterleiste und Karten; vollständige Bibliothek, Suche, Filter, Favoriten, Griffdiagramm und Audio erhalten; Blitztrainer entfernt.")
