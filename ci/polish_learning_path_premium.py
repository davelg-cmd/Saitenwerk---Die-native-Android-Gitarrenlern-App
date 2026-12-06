#!/usr/bin/env python3
"""Premium visual pass for PathFragment; keep learning-path logic unchanged."""
from pathlib import Path
import os
main = Path(os.environ["PROJECT_DIR"]) / "app/src/main/java/de/saitenwerk/app/MainActivity.kt"
source = main.read_text(encoding="utf-8")
start = source.find("class PathFragment : Fragment() {")
end = source.find("\n}\n", start)
if start < 0 or end < 0: raise SystemExit("FEHLER: PathFragment-Grenzen nicht gefunden.")
end += 2
before, block, after = source[:start], source[start:end], source[end:]
if "PATH_PREMIUM_VISUAL_V1" in block:
    print("LERNPFAD: Premium-Design bereits angewendet."); raise SystemExit(0)
def once(old, new, label):
    global block
    count = block.count(old)
    if count != 1: raise SystemExit(f"FEHLER: {label}: erwartete Fundstelle 1, gefunden {count}.")
    block = block.replace(old, new, 1)
once('''        val root = LinearLayout(a).apply { orientation = LinearLayout.VERTICAL }
        root.addView(a.title("Dein Lernpfad")); root.addView(a.body("Vom ersten Griff bis zum selbstständigen Spielen ganzer Songs. Du bestimmst dein Tempo – dein Fortschritt bleibt auf diesem Gerät gespeichert."))''',
'''        val root = LinearLayout(a).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(a.dp(20), a.dp(12), a.dp(20), a.dp(28))
        }
        root.addView(a.title("Dein Lernpfad").apply { setTypeface(SaitenwerkTypography.semiBold(a)) })
        root.addView(a.body("Vom ersten Griff bis zum selbstständigen Spielen ganzer Songs. Du bestimmst dein Tempo – dein Fortschritt bleibt auf diesem Gerät gespeichert.", 14f).apply {
            setTextColor(a.getColor(R.color.sw_color_text_secondary))
            setPadding(0, a.dp(2), 0, a.dp(14))
        })''', "Seitenkopf")
once('''        val progressLabel = TextView(a).apply { setTextColor(a.getColor(R.color.sw_copper)); textSize = 17f; setPadding(a.dp(20), a.dp(8), a.dp(20), a.dp(8)) }
        val progress = ProgressBar(a, null, android.R.attr.progressBarStyleHorizontal).apply { max = stages.size }
        root.addView(progressLabel); root.addView(progress, LinearLayout.LayoutParams(-1, a.dp(10)).apply { setMargins(a.dp(20), 0, a.dp(20), a.dp(14)) })''',
'''        val progressLabel = TextView(a).apply {
            setTextColor(a.getColor(R.color.sw_color_accent_bright))
            textSize = 14f
            setTypeface(SaitenwerkTypography.semiBold(a))
            setPadding(a.dp(2), a.dp(10), a.dp(2), a.dp(8))
            contentDescription = "Fortschritt im Lernpfad"
        }
        val progress = ProgressBar(a, null, android.R.attr.progressBarStyleHorizontal).apply {
            max = stages.size
            progressTintList = android.content.res.ColorStateList.valueOf(a.getColor(R.color.sw_color_accent))
            progressBackgroundTintList = android.content.res.ColorStateList.valueOf(a.getColor(R.color.sw_color_surface_high))
        }
        root.addView(progressLabel)
        root.addView(progress, LinearLayout.LayoutParams(-1, a.dp(8)).apply { setMargins(0, 0, 0, a.dp(18)) })''', "Fortschrittsanzeige")
once('''        fun refresh() { val mask = prefs.getInt(key, 0); val count = Integer.bitCount(mask); progress.progress = count; progressLabel.text = "$count von \${stages.size} Lernstufen abgeschlossen · \${count * 100 / stages.size}%" }
        val goalCard = a.card(); val goalBox = LinearLayout(a).apply { orientation = LinearLayout.VERTICAL; setPadding(a.dp(16), a.dp(14), a.dp(16), a.dp(14)) }''',
'''        fun refresh() {
            val mask = prefs.getInt(key, 0)
            val count = Integer.bitCount(mask)
            progress.progress = count
            progressLabel.text = "$count von \${stages.size} Lernstufen abgeschlossen · \${count * 100 / stages.size}%"
        }
        fun premiumCard(): MaterialCardView = a.card().apply {
            radius = a.dp(20).toFloat()
            setCardBackgroundColor(a.getColor(R.color.sw_color_surface))
            strokeColor = a.getColor(R.color.sw_color_outline_subtle)
            strokeWidth = a.dp(1)
            cardElevation = a.dp(3).toFloat()
            useCompatPadding = false
        }
        val goalCard = premiumCard()
        val goalBox = LinearLayout(a).apply { orientation = LinearLayout.VERTICAL; setPadding(a.dp(18), a.dp(18), a.dp(18), a.dp(18)) }''', "Karten und Lernziel")
once('''        goalBox.addView(TextView(a).apply { text = "Mein persönliches Lernziel"; textSize = 19f; setTextColor(a.getColor(R.color.sw_copper)); setTypeface(typeface, 1) })''',
'''        goalBox.addView(TextView(a).apply {
            text = "Mein persönliches Lernziel"
            textSize = 18f
            setTextColor(a.getColor(R.color.sw_color_accent_bright))
            setTypeface(SaitenwerkTypography.semiBold(a))
        })''', "Lernziel-Titel")
once('''        goalBox.addView(save); goalCard.addView(goalBox); root.addView(goalCard, LinearLayout.LayoutParams(-1, -2).apply { setMargins(a.dp(16), 0, a.dp(16), a.dp(14)) })''',
'''        goalBox.addView(save)
        goalCard.addView(goalBox)
        root.addView(goalCard, LinearLayout.LayoutParams(-1, -2).apply { setMargins(0, 0, 0, a.dp(18)) })''', "Lernziel-Karte")
once('''        val next = a.body("").apply { textSize = 16f; setTextColor(a.getColor(R.color.sw_text)) }; root.addView(next)''',
'''        val nextCard = premiumCard()
        val next = a.body("").apply {
            textSize = 15f
            setTypeface(SaitenwerkTypography.medium(a))
            setTextColor(a.getColor(R.color.sw_color_text_primary))
            setPadding(a.dp(16), a.dp(14), a.dp(16), a.dp(14))
        }
        nextCard.addView(next)
        root.addView(nextCard, LinearLayout.LayoutParams(-1, -2).apply { setMargins(0, 0, 0, a.dp(14)) })''', "Nächster Schritt")
once('''            val card = a.card(); val box = LinearLayout(a).apply { orientation = LinearLayout.VERTICAL; setPadding(a.dp(14), a.dp(12), a.dp(14), a.dp(12)) }
            box.addView(TextView(a).apply { text = "\${index + 1}. \${stage.first}"; textSize = 18f; setTypeface(typeface, 1); setTextColor(a.getColor(R.color.sw_text)) })
            box.addView(a.body(stage.second, 14f))''',
'''            val card = premiumCard()
            val box = LinearLayout(a).apply { orientation = LinearLayout.VERTICAL; setPadding(a.dp(18), a.dp(17), a.dp(18), a.dp(17)) }
            box.addView(TextView(a).apply {
                text = "\${index + 1}. \${stage.first}"
                textSize = 18f
                setTypeface(SaitenwerkTypography.semiBold(a))
                setTextColor(a.getColor(R.color.sw_color_text_primary))
            })
            box.addView(a.body(stage.second, 14f).apply {
                setTextColor(a.getColor(R.color.sw_color_text_secondary))
                setPadding(0, a.dp(4), 0, a.dp(8))
            })''', "Lernstufen-Karten")
once('''            val check = CheckBox(a).apply { text = "Lernstufe abgeschlossen"; setTextColor(a.getColor(R.color.sw_text)); isChecked = (prefs.getInt(key, 0) and (1 shl index)) != 0 }.also { SaitenwerkControlComponents.styleCheckBox(a, it) }; checks.add(check)''',
'''            val check = CheckBox(a).apply {
                text = "Lernstufe abgeschlossen"
                setTextColor(a.getColor(R.color.sw_color_text_primary))
                isChecked = (prefs.getInt(key, 0) and (1 shl index)) != 0
                minHeight = a.dp(48)
            }.also { SaitenwerkControlComponents.styleCheckBox(a, it) }
            checks.add(check)''', "Abschluss-Kontrollkästchen")
once('''            box.addView(check); val practice = a.button("Im Lernstudio üben"); practice.setOnClickListener { a.openSection(5) }; box.addView(practice)
            card.addView(box); root.addView(card, LinearLayout.LayoutParams(-1, -2).apply { setMargins(a.dp(16), a.dp(5), a.dp(16), a.dp(5)) })''',
'''            box.addView(check)
            val practice = a.button("Im Lernstudio üben").apply {
                minHeight = a.dp(52)
                setTypeface(SaitenwerkTypography.medium(a))
                setOnClickListener { a.openSection(5) }
            }
            box.addView(practice)
            card.addView(box)
            root.addView(card, LinearLayout.LayoutParams(-1, -2).apply { setMargins(0, a.dp(5), 0, a.dp(7)) })''', "Lernstufen-Aktion")
once('''        root.addView(reset, LinearLayout.LayoutParams(-1, a.dp(48)).apply { setMargins(a.dp(16), a.dp(12), a.dp(16), a.dp(24)) })
        refresh(); val mask = prefs.getInt(key, 0); val first = stages.indices.firstOrNull { (mask and (1 shl it)) == 0 }; next.text = if (first == null) "Geschafft! Alle Lernstufen sind abgeschlossen." else "Dein nächster Schritt: \${stages[first].first}"
        return ScrollView(a).apply { addView(root) }''',
'''        reset.minHeight = a.dp(52)
        reset.setTypeface(SaitenwerkTypography.medium(a))
        root.addView(reset, LinearLayout.LayoutParams(-1, a.dp(52)).apply { setMargins(0, a.dp(14), 0, a.dp(24)) })
        refresh()
        val mask = prefs.getInt(key, 0)
        val first = stages.indices.firstOrNull { (mask and (1 shl it)) == 0 }
        next.text = if (first == null) "Geschafft! Alle Lernstufen sind abgeschlossen." else "Dein nächster Schritt: \${stages[first].first}"
        // PATH_PREMIUM_VISUAL_V1: visuals only; stage order, completion mask, goal storage and routes stay unchanged.
        return ScrollView(a).apply {
            clipToPadding = false
            isFillViewport = true
            isVerticalScrollBarEnabled = false
            overScrollMode = View.OVER_SCROLL_IF_CONTENT_SCROLLS
            addView(root)
        }''', "Reset und Scrollbereich")
for old, new in {"R.color.sw_copper":"R.color.sw_color_accent","R.color.sw_text":"R.color.sw_color_text_primary"}.items():
    block = block.replace(old, new)
required = ['"learning_path_done"', '"learning_path_goal"', 'prefs.getInt(key, 0)',
'prefs.edit().putInt(key, mask).apply()', 'prefs.edit().putInt(key, 0).apply()',
'prefs.edit().putString("learning_path_goal", goal.text.toString().trim()).apply()',
'a.openSection(5)', 'stages.forEachIndexed', 'Lernstufe abgeschlossen']
missing = [x for x in required if x not in block]
if missing: raise SystemExit("FEHLER: Lernpfad-Funktionen fehlen: " + ", ".join(missing))
main.write_text(before + block + after, encoding="utf-8")
print("LERNPFAD: PASS – Oberfläche aktualisiert; Lernlogik erhalten.")
