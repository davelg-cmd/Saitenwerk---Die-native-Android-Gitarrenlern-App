#!/usr/bin/env python3
"""Akkord-Atlas als kompakte, aufklappbare Gruppenansicht ohne Blitztrainer-Verweis."""
from pathlib import Path
import os

target = Path(os.environ["PROJECT_DIR"]) / "app/src/main/java/de/saitenwerk/app/MainActivity.kt"
source = target.read_text(encoding="utf-8")
start = source.find("class ChordsFragment : Fragment(), SaitenWerkBackHandler {")
end = source.find("\nclass ", start + 10)
if start < 0 or end < 0:
    raise SystemExit("FEHLER: ChordsFragment-Grenzen nicht eindeutig.")
block = source[start:end]

footer_start = block.find('        val footer = a.button("⚡  Akkord-Blitztrainer öffnen")')
if footer_start >= 0:
    footer_end_marker = '        page.addView(footer, LinearLayout.LayoutParams(-1, a.dp(52)).apply { topMargin = a.dp(18) })'
    footer_end = block.find(footer_end_marker, footer_start)
    if footer_end < 0:
        raise SystemExit("FEHLER: Ende des Blitztrainer-Fußbereichs nicht gefunden.")
    block = block[:footer_start] + block[footer_end + len(footer_end_marker):]
if "Akkord-Blitztrainer öffnen" in block or "launchChordQuiz = true" in block:
    raise SystemExit("FEHLER: Blitztrainer-Verweis in der Akkordbibliothek verblieben.")

if "SAITENWERK_CHORDS_PREMIUM_V4" not in block:
    # Die geprüfte Lite-Basis enthält je nach Ausgangsstand V2 oder V3.
    # V4 baut auf derselben ChordsFragment-Struktur auf; V3 wird bei Bedarf
    # als Zwischenmarker ergänzt, damit die Versionsprüfung reproduzierbar bleibt.
    if "SAITENWERK_CHORDS_PREMIUM_V3" in block:
        block = block.replace("    // SAITENWERK_CHORDS_PREMIUM_V3",
                              "    // SAITENWERK_CHORDS_PREMIUM_V3\n    // SAITENWERK_CHORDS_PREMIUM_V4", 1)
    elif "SAITENWERK_CHORDS_PREMIUM_V2" in block:
        block = block.replace("    // SAITENWERK_CHORDS_PREMIUM_V2",
                              "    // SAITENWERK_CHORDS_PREMIUM_V2\n    // SAITENWERK_CHORDS_PREMIUM_V3\n    // SAITENWERK_CHORDS_PREMIUM_V4", 1)
    else:
        raise SystemExit("FEHLER: Weder V2- noch V3-Grundlayout der Akkordbibliothek gefunden.")

    anchor = '        var activeFilter = "Alle"\n'
    if block.count(anchor) != 1:
        raise SystemExit("FEHLER: Filterstatus-Anker nicht eindeutig.")
    block = block.replace(anchor, anchor + '        var expandedGroup: String? = null\n', 1)

    cards_start = block.find("                filtered.chunked(2).forEach { pair ->")
    cards_end = block.find("\n            }\n        }\n        filters.forEach { filter ->", cards_start)
    if cards_start < 0 or cards_end < 0:
        raise SystemExit("FEHLER: Karten-Renderbereich nicht gefunden.")
    grouped_render = r'''                val groupOrder = listOf("Grundakkorde · Dur", "Grundakkorde · Moll", "Septakkorde", "Sus-Akkorde", "Add-Akkorde", "Powerchords", "Weitere & verminderte")
                val grouped = filtered.groupBy { chord ->
                    when (chord.quality) {
                        "Dur" -> "Grundakkorde · Dur"
                        "Moll" -> "Grundakkorde · Moll"
                        "Septakkord" -> "Septakkorde"
                        "Sus-Akkord" -> "Sus-Akkorde"
                        "Add-Akkord" -> "Add-Akkorde"
                        "Power-Akkord" -> "Powerchords"
                        else -> "Weitere & verminderte"
                    }
                }
                grouped.toSortedMap(compareBy { groupOrder.indexOf(it).let { index -> if (index < 0) Int.MAX_VALUE else index } })
                    .forEach { (groupName, groupChords) ->
                        val expanded = expandedGroup == groupName || query.isNotBlank()
                        val groupHeader = LinearLayout(a).apply {
                            orientation = LinearLayout.HORIZONTAL
                            gravity = Gravity.CENTER_VERTICAL
                            setPadding(a.dp(14), a.dp(4), a.dp(13), a.dp(4))
                            background = android.graphics.drawable.GradientDrawable().apply {
                                cornerRadius = a.dp(14).toFloat()
                                setColor(a.getColor(R.color.sw_color_surface_elevated))
                                setStroke(a.dp(1), a.getColor(R.color.sw_color_outline))
                            }
                            isClickable = true
                            isFocusable = true
                        }
                        groupHeader.addView(TextView(a).apply {
                            text = groupName
                            textSize = 14f
                            typeface = SaitenwerkTypography.semiBold(a)
                            setTextColor(a.getColor(R.color.sw_color_text_primary))
                        }, LinearLayout.LayoutParams(0, -2, 1f))
                        groupHeader.addView(TextView(a).apply {
                            text = groupChords.size.toString() + " Akkorde   " + if (expanded) "−" else "+"
                            textSize = 12f
                            typeface = SaitenwerkTypography.medium(a)
                            setTextColor(a.getColor(R.color.sw_color_accent_bright))
                        })
                        groupHeader.setOnClickListener {
                            expandedGroup = if (expandedGroup == groupName) null else groupName
                            render()
                        }
                        grid.addView(groupHeader, LinearLayout.LayoutParams(-1, a.dp(50)).apply { bottomMargin = a.dp(6) })
                        if (expanded) {
                            groupChords.chunked(2).forEach { pair ->
                                val row = LinearLayout(a).apply { orientation = LinearLayout.HORIZONTAL; gravity = Gravity.TOP }
                                pair.forEach { chord ->
                                    val card = a.card().apply {
                                        radius = a.dp(15).toFloat()
                                        strokeColor = a.getColor(R.color.sw_color_outline)
                                        strokeWidth = a.dp(1)
                                        isClickable = true
                                        isFocusable = true
                                        setOnClickListener { showDetail(chord) }
                                    }
                                    val body = LinearLayout(a).apply {
                                        orientation = LinearLayout.VERTICAL
                                        setPadding(a.dp(10), a.dp(9), a.dp(9), a.dp(9))
                                    }
                                    val topLine = LinearLayout(a).apply { orientation = LinearLayout.HORIZONTAL; gravity = Gravity.CENTER_VERTICAL }
                                    topLine.addView(TextView(a).apply {
                                        text = chord.name
                                        textSize = 19f
                                        typeface = SaitenwerkTypography.semiBold(a)
                                        setTextColor(a.getColor(R.color.sw_color_accent_bright))
                                    }, LinearLayout.LayoutParams(0, -2, 1f))
                                    if (chord.name in favorites) topLine.addView(TextView(a).apply {
                                        text = "★"; textSize = 13f; setTextColor(a.getColor(R.color.sw_copper))
                                    })
                                    body.addView(topLine)
                                    body.addView(TextView(a).apply {
                                        text = chord.quality
                                        textSize = 11f
                                        typeface = SaitenwerkTypography.regular(a)
                                        setTextColor(a.getColor(R.color.sw_color_text_secondary))
                                        setPadding(0, a.dp(2), 0, a.dp(5))
                                    })
                                    body.addView(TextView(a).apply {
                                        text = "Griff ansehen  ›"
                                        textSize = 11f
                                        typeface = SaitenwerkTypography.medium(a)
                                        setTextColor(a.getColor(R.color.sw_color_text_primary))
                                    })
                                    card.addView(body)
                                    row.addView(card, LinearLayout.LayoutParams(0, -2, 1f).apply {
                                        rightMargin = a.dp(if (pair.indexOf(chord) == 0) 5 else 0)
                                        leftMargin = a.dp(if (pair.indexOf(chord) == 1) 5 else 0)
                                        bottomMargin = a.dp(6)
                                    })
                                }
                                if (pair.size == 1) row.addView(View(a), LinearLayout.LayoutParams(0, 1, 1f))
                                grid.addView(row)
                            }
                        }
                    }'''
    block = block[:cards_start] + grouped_render + block[cards_end:]

if "var expandedGroup: String? = null" not in block or "Weitere & verminderte" not in block:
    raise SystemExit("FEHLER: Gruppenansicht nicht vollständig integriert.")

checks = {
    "alle Akkorde bleiben enthalten": "ChordLibrary.all.distinctBy { it.name }" in block,
    "Suche bleibt erhalten": "search.addTextChangedListener" in block,
    "Filter bleiben erhalten": 'listOf("Alle", "Favoriten", "Dur", "Moll", "Septakkorde", "Sus", "Add", "Power")' in block,
    "Favoriten bleiben erhalten": 'putStringSet(favKey, now)' in block,
    "Griffdiagramm und Audio bleiben erhalten": "ChordDiagramView(a, ch)" in block and "ChordPreviewPlayer.play(ch, a)" in block,
    "Blitztrainer entfernt": "Akkord-Blitztrainer" not in block and "launchChordQuiz = true" not in block,
    "Gruppenansicht": "SAITENWERK_CHORDS_PREMIUM_V4" in block and "var expandedGroup: String? = null" in block,
}
missing = [k for k,v in checks.items() if not v]
if missing:
    raise SystemExit("FEHLER: Validierung fehlgeschlagen: " + ", ".join(missing))
source = source[:start] + block + source[end:]
target.write_text(source, encoding="utf-8")
print("CHORDS PREMIUM V4: PASS – Akkorde gruppiert und zunächst eingeklappt; Suche, Filter, Favoriten, Griffdiagramm und Audio erhalten; Blitztrainer entfernt.")
