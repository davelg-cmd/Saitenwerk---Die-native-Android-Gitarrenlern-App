#!/usr/bin/env python3
"""Veredelt die Akkordbibliothek, ohne Suche, Filter, Favoriten oder Griffdarstellung umzubauen."""
from pathlib import Path
import os

target = Path(os.environ["PROJECT_DIR"]) / "app/src/main/java/de/saitenwerk/app/MainActivity.kt"
source = target.read_text(encoding="utf-8")

# Navigation auch bei bereits vorhandener V2-Optik zuverlässig nachziehen.
# Der frühe Idempotenz-Exit darf die Funktionskorrektur nicht überspringen.
old_nav = 'footer.setOnClickListener { a.openSection(5) }'
new_nav = 'footer.setOnClickListener { SaitenwerkNavigationIntent.launchChordQuiz = true; a.openSection(5) }'
if old_nav in source:
    if source.count(old_nav) != 1:
        raise SystemExit("FEHLER: Blitztrainer-Navigation nicht eindeutig gefunden.")
    source = source.replace(old_nav, new_nav, 1)
    target.write_text(source, encoding="utf-8")
elif source.count(new_nav) != 1:
    raise SystemExit("FEHLER: Blitztrainer-Navigation fehlt oder ist nicht eindeutig.")

marker = "SAITENWERK_CHORDS_PREMIUM_V2"
if marker in source:
    print("CHORDS PREMIUM: PASS – Design vorhanden; Navigation geprüft und korrigiert.")
    raise SystemExit(0)

start = source.find("class ChordsFragment : Fragment(), SaitenWerkBackHandler {")
end = source.find("\nclass ", start + 10)
if start < 0 or end < 0:
    raise SystemExit("FEHLER: ChordsFragment-Grenzen nicht eindeutig gefunden.")
block = source[start:end]
if block.count("a.openSection(5)") != 1:
    raise SystemExit("FEHLER: Blitztrainer-Verweis nicht eindeutig gefunden.")
block = block.replace(
    "a.openSection(5)",
    "SaitenwerkNavigationIntent.launchChordQuiz = true\n                    a.openSection(5)",
    1,
)


def replace(old, new, label, expected=1):
    global block
    count = block.count(old)
    if count != expected:
        raise SystemExit(f"FEHLER: {label}: {count} Treffer, erwartet {expected}.")
    block = block.replace(old, new, expected)

replace("    // SAITENWERK_CHORDS_PREMIUM_V1",
        "    // SAITENWERK_CHORDS_PREMIUM_V1\n    // SAITENWERK_CHORDS_PREMIUM_V2", "Versionsmarker")
replace("""        val root = LinearLayout(a).apply { orientation = LinearLayout.VERTICAL }
        val scroll = ScrollView(a).apply { clipToPadding = false; isFillViewport = true }
        val page = LinearLayout(a).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(a.dp(18), a.dp(10), a.dp(18), a.dp(30))
        }""",
"""        val root = LinearLayout(a).apply { orientation = LinearLayout.VERTICAL }
        val scroll = ScrollView(a).apply { clipToPadding = false; isFillViewport = true; isVerticalScrollBarEnabled = false }
        val page = LinearLayout(a).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(a.dp(14), a.dp(8), a.dp(14), a.dp(18))
        }""", "Seitenraster")
replace("""        heroBox.addView(TextView(a).apply {
            text = "AKKORDBIBLIOTHEK"
            textSize = 10f; letterSpacing = .16f
            setTypeface(typeface, android.graphics.Typeface.BOLD)
            setTextColor(a.getColor(R.color.sw_copper))
        })""",
"""        heroBox.addView(TextView(a).apply {
            text = "DEIN AKKORD-ATLAS"
            textSize = 11f; letterSpacing = .14f
            typeface = SaitenwerkTypography.semiBold(a)
            setTextColor(a.getColor(R.color.sw_color_accent_bright))
        })""", "Atlas-Label")
replace("""            text = "$total Akkorde · vollständig durchsuchbar"
            textSize = 20f; setTypeface(typeface, android.graphics.Typeface.BOLD)
            setTextColor(a.getColor(R.color.sw_text)); setPadding(0, a.dp(7), 0, a.dp(5))""",
"""            text = "$total Akkorde. Ein Griff nach dem anderen."
            textSize = 18f; typeface = SaitenwerkTypography.semiBold(a)
            setTextColor(a.getColor(R.color.sw_color_text_primary)); setPadding(0, a.dp(8), 0, a.dp(6))""", "Atlas-Titel")
replace("""            text = "Finde deinen Klang, sieh dir den Fingersatz an und höre jeden Akkord direkt in der App."
            textSize = 13f; setLineSpacing(a.dp(2).toFloat(), 1f)
            setTextColor(a.getColor(R.color.sw_muted))""",
"""            text = "Finde deinen Klang, sieh dir den Fingersatz an und höre jeden Akkord direkt in der App."
            textSize = 12f; typeface = SaitenwerkTypography.regular(a); setLineSpacing(a.dp(2).toFloat(), 1f)
            setTextColor(a.getColor(R.color.sw_color_text_secondary))""", "Atlas-Beschreibung")
replace("""            box.addView(TextView(a).apply { text = value; textSize = 18f; setTypeface(typeface, 1); setTextColor(a.getColor(R.color.sw_copper)) })
            box.addView(TextView(a).apply { text = label; textSize = 11f; setTextColor(a.getColor(R.color.sw_muted)); setPadding(0, a.dp(2), 0, 0) })""",
"""            box.addView(TextView(a).apply { text = value; textSize = 19f; typeface = SaitenwerkTypography.semiBold(a); setTextColor(a.getColor(R.color.sw_color_accent_bright)) })
            box.addView(TextView(a).apply { text = label; textSize = 11f; typeface = SaitenwerkTypography.regular(a); setTextColor(a.getColor(R.color.sw_color_text_secondary)); setPadding(0, a.dp(3), 0, 0) })""", "Atlas-Statistiken")
replace("""                cornerRadius = a.dp(16).toFloat(); setColor(a.getColor(R.color.sw_surface))
                setStroke(a.dp(1), a.getColor(R.color.sw_outline))""",
"""            cornerRadius = a.dp(16).toFloat(); setColor(a.getColor(R.color.sw_color_surface))
            setStroke(a.dp(1), a.getColor(R.color.sw_color_outline))""", "Suchfeld-Hintergrund")
replace("""            textSize = 14f; setSingleLine(true)
            setTextColor(a.getColor(R.color.sw_text)); setHintTextColor(a.getColor(R.color.sw_muted))""",
"""            textSize = 15f; typeface = SaitenwerkTypography.regular(a); setSingleLine(true)
            setTextColor(a.getColor(R.color.sw_color_text_primary)); setHintTextColor(a.getColor(R.color.sw_color_text_muted))""", "Suchfeld-Typografie")
replace("""            textSize = 12f; setTextColor(a.getColor(R.color.sw_muted)); setPadding(a.dp(2), 0, 0, a.dp(9))""",
"""            textSize = 12f; typeface = SaitenwerkTypography.medium(a); setTextColor(a.getColor(R.color.sw_color_text_secondary)); setPadding(a.dp(2), 0, 0, a.dp(10))""", "Trefferzähler")
replace("""        val detailCard = a.card().apply { visibility = View.GONE; radius = a.dp(22).toFloat(); strokeColor = a.getColor(R.color.sw_outline); strokeWidth = a.dp(1) }
        val detail = LinearLayout(a).apply { orientation = LinearLayout.VERTICAL; setPadding(a.dp(17), a.dp(16), a.dp(17), a.dp(17)) }""",
"""        val detailCard = a.card().apply { visibility = View.GONE; radius = a.dp(22).toFloat(); strokeColor = a.getColor(R.color.sw_color_outline); strokeWidth = a.dp(1) }
        val detail = LinearLayout(a).apply { orientation = LinearLayout.VERTICAL; setPadding(a.dp(13), a.dp(12), a.dp(13), a.dp(12)) }""", "Detailkarte")
replace("""            nameBlock.addView(TextView(a).apply { text = ch.name; textSize = 31f; setTypeface(typeface, 1); setTextColor(a.getColor(R.color.sw_copper)) })
            nameBlock.addView(TextView(a).apply { text = ch.quality + if (ch.note.isNotBlank()) " · ${ch.note}" else ""; textSize = 12f; setTextColor(a.getColor(R.color.sw_muted)); setPadding(0, a.dp(2), 0, 0) })""",
"""            nameBlock.addView(TextView(a).apply { text = ch.name; textSize = 27f; typeface = SaitenwerkTypography.semiBold(a); setTextColor(a.getColor(R.color.sw_color_accent_bright)) })
            nameBlock.addView(TextView(a).apply { text = ch.quality + if (ch.note.isNotBlank()) " · ${ch.note}" else ""; textSize = 13f; typeface = SaitenwerkTypography.regular(a); setTextColor(a.getColor(R.color.sw_color_text_secondary)); setPadding(0, a.dp(3), 0, 0) })""", "Detailkopf")
replace("""                orientation = LinearLayout.VERTICAL; gravity = Gravity.CENTER
                setPadding(a.dp(8), a.dp(8), a.dp(8), a.dp(8))
                background = android.graphics.drawable.GradientDrawable().apply { cornerRadius = a.dp(18).toFloat(); setColor(a.getColor(R.color.sw_surface2)) }""",
"""                orientation = LinearLayout.VERTICAL; gravity = Gravity.CENTER
                setPadding(a.dp(7), a.dp(7), a.dp(7), a.dp(7))
                background = android.graphics.drawable.GradientDrawable().apply { cornerRadius = a.dp(18).toFloat(); setColor(a.getColor(R.color.sw_color_surface_elevated)) }""", "Griffbild-Panel")
replace("""                textSize = 11f; setLineSpacing(a.dp(2).toFloat(), 1f); setTextColor(a.getColor(R.color.sw_muted)); setPadding(a.dp(2), a.dp(9), a.dp(2), a.dp(8))""",
"""                textSize = 12f; typeface = SaitenwerkTypography.regular(a); setLineSpacing(a.dp(3).toFloat(), 1f); setTextColor(a.getColor(R.color.sw_color_text_secondary)); setPadding(a.dp(2), a.dp(10), a.dp(2), a.dp(10))""", "Griffbild-Legende")
replace("""            detail.addView(favorite, LinearLayout.LayoutParams(-1, a.dp(50)).apply { topMargin = a.dp(8) })""",
"""            detail.addView(favorite, LinearLayout.LayoutParams(-1, a.dp(52)).apply { topMargin = a.dp(8) })""", "Favoriten-Touchfläche")
old='text = filter; textSize = 12f; gravity = Gravity.CENTER; setPadding(a.dp(10), 0, a.dp(10), 0)'
if block.count(old)!=1: raise SystemExit("FEHLER: Filter-Chip-Anker nicht eindeutig.")
block=block.replace(old,'text = filter; textSize = 12f; typeface = SaitenwerkTypography.medium(a); gravity = Gravity.CENTER; setPadding(a.dp(15), 0, a.dp(15), 0)',1)
replace("""                        val card = a.card().apply {
                            radius = a.dp(17).toFloat(); strokeColor = a.getColor(R.color.sw_outline); strokeWidth = a.dp(1)""",
"""                        val card = a.card().apply {
                            radius = a.dp(18).toFloat(); strokeColor = a.getColor(R.color.sw_color_outline); strokeWidth = a.dp(1)""", "Akkordkarten")
replace("""                        val body = LinearLayout(a).apply { orientation = LinearLayout.VERTICAL; setPadding(a.dp(13), a.dp(13), a.dp(12), a.dp(13)) }""",
"""                        val body = LinearLayout(a).apply { orientation = LinearLayout.VERTICAL; setPadding(a.dp(10), a.dp(10), a.dp(9), a.dp(10)) }""", "Akkordkarten-Innenabstand")
replace("""                        topLine.addView(TextView(a).apply { text = chord.name; textSize = 22f; setTypeface(typeface, 1); setTextColor(a.getColor(R.color.sw_copper)) }, LinearLayout.LayoutParams(0, -2, 1f))""",
"""                        topLine.addView(TextView(a).apply { text = chord.name; textSize = 20f; typeface = SaitenwerkTypography.semiBold(a); setTextColor(a.getColor(R.color.sw_color_accent_bright)) }, LinearLayout.LayoutParams(0, -2, 1f))""", "Akkordnamen")
replace("""                        body.addView(TextView(a).apply { text = chord.quality; textSize = 11f; setTextColor(a.getColor(R.color.sw_muted)); setPadding(0, a.dp(2), 0, a.dp(8)) })
                        val action = TextView(a).apply { text = "Details  ›"; textSize = 11f; setTypeface(typeface, 1); setTextColor(a.getColor(R.color.sw_text)) }""",
"""                        body.addView(TextView(a).apply { text = chord.quality; textSize = 10f; typeface = SaitenwerkTypography.regular(a); setTextColor(a.getColor(R.color.sw_color_text_secondary)); setPadding(0, a.dp(2), 0, a.dp(5)) })
                        val action = TextView(a).apply { text = "Griff ansehen  ›"; textSize = 11f; typeface = SaitenwerkTypography.medium(a); setTextColor(a.getColor(R.color.sw_color_text_primary)) }""", "Karten-Metadaten")
replace("""            text = "Favoriten speichern Griffe für den schnellen Zugriff."
            textSize = 11f; setLineSpacing(a.dp(2).toFloat(), 1f); setTextColor(a.getColor(R.color.sw_muted)); setPadding(a.dp(3), a.dp(11), a.dp(3), 0)""",
"""            text = "Tipp: Speichere häufig benötigte Griffe als Favoriten. So findest du sie beim nächsten Üben sofort wieder."
            textSize = 12f; typeface = SaitenwerkTypography.regular(a); setLineSpacing(a.dp(3).toFloat(), 1f); setTextColor(a.getColor(R.color.sw_color_text_secondary)); setPadding(a.dp(3), a.dp(12), a.dp(3), 0)""", "Hinweistext")

checks = {
    "Bibliothek und Suche bleiben erhalten": "ChordLibrary.all.distinctBy" in block and "search.addTextChangedListener" in block,
    "Favoriten bleiben erhalten": 'putStringSet(favKey, now)' in block,
    "Filter bleiben erhalten": all(x in block for x in ['"Septakkorde"', '"Power"', '"Favoriten"']),
    "Griffdiagramm und Audiowiedergabe bleiben erhalten": "ChordDiagramView(a, ch)" in block and "ChordPreviewPlayer.play(ch, a)" in block,
    "Blitztrainer-Navigation bleibt erhalten": 'a.openSection(5)' in block,
    "Inter und semantische Farben integriert": "SaitenwerkTypography.semiBold(a)" in block and "R.color.sw_color_text_primary" in block,
    "52-dp-Favoritenaktion": "a.dp(52)).apply { topMargin = a.dp(8) }" in block,
}
missing = [k for k,v in checks.items() if not v]
if missing:
    raise SystemExit("FEHLER: Akkord-Validierung fehlgeschlagen: " + ", ".join(missing))

source = source[:start] + block + source[end:]
target.write_text(source, encoding="utf-8")
print("CHORDS PREMIUM: PASS – Akkordbibliothek visuell vereinheitlicht; Suche, Filter, Favoriten, Griffdiagramm, Audiowiedergabe und Navigation unverändert.")
