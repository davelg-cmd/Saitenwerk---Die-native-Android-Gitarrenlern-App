#!/usr/bin/env python3
from pathlib import Path
import os, re

main = Path(os.environ["PROJECT_DIR"]) / "app/src/main/java/de/saitenwerk/app/MainActivity.kt"
s = main.read_text(encoding="utf-8")

# Historische Ausschlüsse entfernen – auch bei bereits integrierten Stufen.
# Bb bleibt Bestandteil der vollständigen Akkordbibliothek.
removed_bflat_filters = s.count('.filterNot { it.name == "Bb" }')
if removed_bflat_filters:
    s = s.replace('.filterNot { it.name == "Bb" }', '')
    main.write_text(s, encoding="utf-8")
    print(f"AKKORDBIBLIOTHEK: {removed_bflat_filters} Bb-Ausschluss/Ausschlüsse entfernt.")

def replace_function(text, signature, replacement):
    start = text.find(signature)
    if start < 0:
        return text, False
    brace = text.find("{", start)
    depth = 0
    end = -1
    for pos in range(brace, len(text)):
        if text[pos] == "{":
            depth += 1
        elif text[pos] == "}":
            depth -= 1
            if depth == 0:
                end = pos + 1
                break
    if end < 0:
        raise SystemExit("FEHLER: difficultyFor-Funktionsende nicht gefunden.")
    return text[:start] + replacement + text[end:], True

classifier = """    fun difficultyFor(shape: ChordShape): String {
        val name = shape.name
        val quality = shape.quality
        val basicOpen = setOf("C", "G", "D", "A", "E", "Am", "Em", "Dm")
        if (name in basicOpen) return "Anfänger"

        // Erweiterte Harmonien und Sonderklänge gehören in die Expertenstufe.
        val expertPattern = Regex("(?i)(maj7|m7b5|m7|add9|add11|add13|[a-h]9|[a-h]11|[a-h]13|[a-h]6|dim|aug)")
        val expertQuality = quality in setOf("Add-Akkord", "Vermindert", "Weitere Akkorde")
        if (expertPattern.containsMatchIn(name) || expertQuality) return "Experte"

        val barre = shape.fingers.count { it == 1 } >= 3
        val movable = shape.baseFret > 1
        if (quality == "Power-Akkord" || barre || movable) return "Fortgeschritten"
        return "Fortgeschrittene Anfänger"
    }"""
s, found = replace_function(s, "fun difficultyFor(shape: ChordShape): String", classifier)
if not found:
    lib_end = s.find('\n    )\n}', s.find("object ChordLibrary {"))
    if lib_end < 0:
        raise SystemExit("FEHLER: ChordLibrary-Ende nicht gefunden.")
    s = s[:lib_end + len("\n    )")] + "\n" + classifier + s[lib_end + len("\n    )"):]
else:
    s = s.replace('a.button("Akkordfilter · $category")', 'a.button("Stufe · $category")')
    s = s.replace('"Akkordfilter · Alle"', '"Stufe · Alle"')
    s = s.replace('"Akkordfilter · $category"', '"Stufe · $category"')
    s = s.replace('setTitle("Akkordauswahl")', 'setTitle("Schwierigkeitsstufe wählen")')
    main.write_text(s, encoding="utf-8")
    print("SCHWIERIGKEITSSTUFEN: vorhandene Einstufung und Quiz-Beschriftung aktualisiert.")
    required = ['val difficultyStages = listOf("Anfänger", "Fortgeschrittene Anfänger", "Fortgeschritten", "Experte")',
                'ChordLibrary.difficultyFor(it) == category',
                'val stageOptions = listOf("Alle") + ChordLibrary.difficultyStages',
                'setTitle("Schwierigkeitsstufe wählen")',
                'val usable = if (mistakeMode && byMistakes.size >= 4) byMistakes else byCategory']
    missing = [x for x in required if x not in s]
    if missing:
        raise SystemExit("FEHLER: Vorhandene Stufen unvollständig: " + ", ".join(missing))
    # Die bestehende Quiz-Oberfläche nutzt die Kategorien bereits; nur ihre Klassifikation wird ersetzt.
    s = main.read_text(encoding="utf-8")
    shapes_text = s[s.find("object ChordLibrary {"):s.find("\n}\n", s.find("object ChordLibrary {"))]
    shapes = re.findall(r'ChordShape\("([^"]+)",\s*"([^"]+)",\s*intArrayOf\(([^)]*)\)(?:,\s*(\d+))?[^\n]*?fingers=intArrayOf\(([^)]*)\)', shapes_text)
    unique = {}
    for name, quality, fret_text, base, finger_text in shapes:
        frets = [int(x.strip()) for x in fret_text.split(",")]
        fingers = [int(x.strip()) for x in finger_text.split(",")]
        if name in {"C","G","D","A","E","Am","Em","Dm"}:
            stage = "Anfänger"
        elif re.search(r"(maj7|m7b5|m7|add9|add11|add13|[a-h]9|[a-h]11|[a-h]13|[a-h]6|dim|aug)", name, re.I) or quality in {"Add-Akkord","Vermindert","Weitere Akkorde"}:
            stage = "Experte"
        elif quality == "Power-Akkord" or fingers.count(1) >= 3 or int(base or 1) > 1:
            stage = "Fortgeschritten"
        else:
            stage = "Fortgeschrittene Anfänger"
        unique[name] = stage
    counts = {stage: sum(v == stage for v in unique.values()) for stage in ["Anfänger","Fortgeschrittene Anfänger","Fortgeschritten","Experte"]}
    if len(unique) != 95 or counts["Experte"] <= 13 or min(counts.values()) < 8:
        raise SystemExit(f"FEHLER: Schwierigkeitsverteilung unplausibel: {len(unique)} Akkorde, {counts}")
    print(f"SCHWIERIGKEITSSTUFEN PASS: {len(unique)} Akkorde, neue Verteilung {counts}")
    raise SystemExit(0)

lib_end = s.find('\n    )\n}', s.find("object ChordLibrary {"))
if lib_end < 0:
    raise SystemExit("FEHLER: ChordLibrary-Ende nicht gefunden.")
classifier = '''
    val difficultyStages = listOf("Anfänger", "Fortgeschrittene Anfänger", "Fortgeschritten", "Experte")
    private val beginnerOpenChords = setOf("C", "G", "D", "A", "E", "Am", "Em", "Dm")
    private val expertNamePattern = Regex("(?i)(maj7|m7b5|dim|aug|add9|add11|add13|sus2|sus4|6|9|11|13|#5|b5)")
    fun difficultyFor(shape: ChordShape): String {
        val name = shape.name.replace(" ", "")
        val quality = shape.quality.lowercase()
        val fretted = shape.frets.filter { it > 0 }
        val barre = shape.fingers.count { it == 1 } >= 3
        val movable = shape.baseFret > 1 || (fretted.isNotEmpty() && fretted.minOrNull()!! > 0 && barre)
        val complexExtension = expertNamePattern.containsMatchIn(name) ||
            listOf("vermindert", "übermäßig", "erweitert", "alteriert", "major-sept", "moll-sept").any { quality.contains(it) }
        val complexShape = (barre && shape.fingers.count { it > 0 } >= 4) ||
            (shape.fingers.filter { it > 0 }.distinct().size >= 4 && shape.baseFret > 1)
        if (complexExtension || complexShape || quality.contains("vermindert") || quality.contains("übermäßig")) return "Experte"
        if (name in beginnerOpenChords) return "Anfänger"
        if (quality.contains("power") || movable || barre) return "Fortgeschritten"
        return "Fortgeschrittene Anfänger"
    }
'''
s = s[:lib_end + len("\n    )")] + classifier + s[lib_end + len("\n    )"):]

old = '            var category = prefs.getString("learn_chord_quiz_category", "Alle") ?: "Alle"'
new = '''            val validStages = listOf("Alle") + ChordLibrary.difficultyStages
            var category = (prefs.getString("learn_chord_quiz_category", "Alle") ?: "Alle")
                .takeIf { it in validStages } ?: "Alle"
            if (prefs.getString("learn_chord_quiz_category", "Alle") !in validStages) {
                prefs.edit().putString("learn_chord_quiz_category", "Alle").apply()
            }'''
if old not in s: raise SystemExit("Kategorie-Einstellung nicht gefunden")
s = s.replace(old, new, 1)

old = '''            val modeButton = a.button("Modus · " + (modeNames[mode] ?: modeNames["recognize"]))
            val categoryButton = a.button("Kategorie · $category")
            header.addView(modeButton, LinearLayout.LayoutParams(0, a.dp(44), 1f))
            header.addView(categoryButton, LinearLayout.LayoutParams(0, a.dp(44), 1f).apply { leftMargin = a.dp(6) })
            box.addView(header)'''
new = '''            val modeButton = a.button("Modus · " + (modeNames[mode] ?: modeNames["recognize"]))
            val categoryButton = a.button("Stufe · $category")
            header.addView(modeButton, LinearLayout.LayoutParams(0, a.dp(44), 1f))
            header.addView(categoryButton, LinearLayout.LayoutParams(0, a.dp(44), 1f).apply { leftMargin = a.dp(6) })
            box.addView(header)
            val stageHint = TextView(a).apply {
                textSize = 12f
                setTextColor(a.getColor(R.color.sw_muted))
                setPadding(a.dp(2), a.dp(5), a.dp(2), a.dp(4))
            }
            box.addView(stageHint, LinearLayout.LayoutParams(-1, -2))
            val stageDescriptions = mapOf(
                "Alle" to "Alle Griffbilder · gemischtes Training",
                "Anfänger" to "Offene Grundakkorde · sichere erste Wechsel",
                "Fortgeschrittene Anfänger" to "Offene Sus-, Sept- und Add9-Griffe",
                "Fortgeschritten" to "Barré-Griffe und Powerchords",
                "Experte" to "Erweiterte Voicings, Jazz- und Sonderakkorde"
            )
            fun updateStageHeader() {
                val count = ChordLibrary.all.distinctBy { it.name }
                    .count { category == "Alle" || ChordLibrary.difficultyFor(it) == category }
                categoryButton.text = if (category == "Alle") "Stufe · Alle" else "Stufe · $category"
                stageHint.text = (stageDescriptions[category] ?: "") + " · $count Akkorde"
            }
            updateStageHeader()'''
if old not in s: raise SystemExit("Quiz-Kopfzeile nicht gefunden")
s = s.replace(old, new, 1)

old = '                val byCategory = if (category == "Alle") all else all.filter { it.quality == category }'
new = '                val byCategory = if (category == "Alle") all else all.filter { ChordLibrary.difficultyFor(it) == category }'
if old not in s: raise SystemExit("Bisheriger Qualitätsfilter nicht gefunden")
s = s.replace(old, new, 1)

old = '''                val usable = when {
                    mode == "mistakes" && byMistakes.size >= 4 -> byMistakes
                    mode == "mistakes" -> all
                    byCategory.size >= 4 -> byCategory
                    else -> all
                }'''
new = '''                // Fehlertraining bleibt innerhalb der gewählten Stufe.
                val usable = if (mode == "mistakes" && byMistakes.size >= 4) byMistakes else byCategory'''
if old not in s: raise SystemExit("Fehlertraining-Pool nicht gefunden")
s = s.replace(old, new, 1)

old = '''            val categories = listOf("Alle") + ChordLibrary.all.groupBy { it.quality }
                .filterValues { shapes -> shapes.map { it.name }.distinct().size >= 4 }.keys.sorted()
            categoryButton.setOnClickListener {
                androidx.appcompat.app.AlertDialog.Builder(a, R.style.ThemeOverlay_Saitenwerk_Dialog).setTitle("Akkordfamilie")
                    .setSingleChoiceItems(categories.toTypedArray(), categories.indexOf(category).coerceAtLeast(0)) { dialog, which ->
                        category = categories[which]; prefs.edit().putString("learn_chord_quiz_category", category).apply()
                        categoryButton.text = "Kategorie · $category"
                        roundFinished = false; answered = 0; localCorrect = 0; localStreak = 0
                        newQuestion(); dialog.dismiss()
                    }.setNegativeButton("Abbrechen", null).show()
            }'''
new = '''            val stageOptions = listOf("Alle") + ChordLibrary.difficultyStages
            val stageCounts = stageOptions.associateWith { stage ->
                ChordLibrary.all.distinctBy { it.name }
                    .count { stage == "Alle" || ChordLibrary.difficultyFor(it) == stage }
            }
            val categoryLabels = stageOptions.map { stage ->
                val count = stageCounts[stage] ?: 0
                if (stage == "Alle") "Alle Akkorde · $count" else "$stage · $count Akkorde"
            }
            categoryButton.setOnClickListener {
                androidx.appcompat.app.AlertDialog.Builder(a, R.style.ThemeOverlay_Saitenwerk_Dialog).setTitle("Schwierigkeitsstufe")
                    .setSingleChoiceItems(categoryLabels.toTypedArray(), stageOptions.indexOf(category).coerceAtLeast(0)) { dialog, which ->
                        category = stageOptions[which]
                        prefs.edit().putString("learn_chord_quiz_category", category).apply()
                        updateStageHeader()
                        roundFinished = false; answered = 0; localCorrect = 0; localStreak = 0
                        newQuestion(); dialog.dismiss()
                    }.setNegativeButton("Abbrechen", null).show()
            }'''
if old not in s: raise SystemExit("Alter Kategorien-Dialog nicht gefunden")
s = s.replace(old, new, 1)
s = s.replace('            categoryButton.text = "Kategorie · $category"', '            updateStageHeader()', 1)

required = ['val difficultyStages = listOf("Anfänger", "Fortgeschrittene Anfänger", "Fortgeschritten", "Experte")',
            'fun difficultyFor(shape: ChordShape): String', 'setTitle("Schwierigkeitsstufe")',
            'ChordLibrary.difficultyFor(it) == category', 'Fehlertraining bleibt innerhalb der gewählten Stufe']
missing = [x for x in required if x not in s]
if missing: raise SystemExit("FEHLER: Stufenintegration unvollständig: " + ", ".join(missing))

shapes = re.findall(r'ChordShape\("([^"]+)",\s*"([^"]+)",\s*intArrayOf\(([^)]*)\)(?:,\s*(\d+))?[^\n]*?fingers=intArrayOf\(([^)]*)\)', s[s.find("object ChordLibrary {"):s.find("\n}\n", s.find("object ChordLibrary {"))])
unique = {}
for name, quality, fret_text, base, finger_text in shapes:
    frets = [int(x.strip()) for x in fret_text.split(",")]
    fingers = [int(x.strip()) for x in finger_text.split(",")]
    lower_quality = quality.lower()
    barre = fingers.count(1) >= 3
    movable = int(base or 1) > 1 or (any(f > 0 for f in frets) and min(f for f in frets if f > 0) > 0 and barre)
    complex_extension = bool(re.search(r"(maj7|m7b5|dim|aug|add9|add11|add13|sus2|sus4|6|7|9|11|13|#5|b5)", name, re.I)) or any(
        term in lower_quality for term in ("vermindert", "übermäßig", "erweitert", "alteriert", "major-sept", "moll-sept")
    )
    complex_shape = (barre and len([f for f in fingers if f > 0]) >= 4) or (len(set(f for f in fingers if f > 0)) >= 4 and int(base or 1) > 1)
    if complex_extension or complex_shape or "vermindert" in lower_quality or "übermäßig" in lower_quality: stage = "Experte"
    elif name in {"C","G","D","A","E","Am","Em","Dm"}: stage = "Anfänger"
    elif "power" in lower_quality or movable or barre: stage = "Fortgeschritten"
    else: stage = "Fortgeschrittene Anfänger"
    unique[name] = stage
counts = {stage: sum(v == stage for v in unique.values()) for stage in ["Anfänger","Fortgeschrittene Anfänger","Fortgeschritten","Experte"]}
if len(unique) < 90 or any(v < 4 for v in counts.values()) or counts["Experte"] <= 13:
    raise SystemExit(f"FEHLER: Verteilung nicht ausgewogen genug: {len(unique)} Akkorde, {counts}")
main.write_text(s, encoding="utf-8")
print(f"SCHWIERIGKEITSSTUFEN PASS: vollständiger Bestand {len(unique)} Akkorde, Verteilung {counts}")
