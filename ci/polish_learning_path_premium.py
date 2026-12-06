#!/usr/bin/env python3
"""Premium visual pass for LearnFragment; training logic and stored progress stay unchanged."""
from pathlib import Path
import os

main = Path(os.environ["PROJECT_DIR"]) / "app/src/main/java/de/saitenwerk/app/MainActivity.kt"
source = main.read_text(encoding="utf-8")
start = source.find("class LearnFragment : Fragment(), SaitenWerkBackHandler {")
end = source.find("\nclass PathFragment", start)
if start < 0 or end < 0:
    raise SystemExit("FEHLER: LearnFragment-Grenzen nicht gefunden.")
before, block, after = source[:start], source[start:end], source[end:]
if "LEARN_PREMIUM_VISUAL_V1" in block:
    print("LERNSTUDIO: Premium-Design bereits angewendet.")
    raise SystemExit(0)

def once(old, new, label):
    global block
    count = block.count(old)
    if count != 1:
        raise SystemExit(f"FEHLER: {label}: erwartete Fundstelle 1, gefunden {count}.")
    block = block.replace(old, new, 1)

once("""        val root = LinearLayout(a).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(a.dp(16), a.dp(8), a.dp(16), a.dp(24))
        }
        val scroll = ScrollView(a).apply { clipToPadding = false; isFillViewport = true }
        val content = LinearLayout(a).apply { orientation = LinearLayout.VERTICAL; setPadding(0, 0, 0, a.dp(20)) }""",
"""        val root = LinearLayout(a).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(a.dp(20), a.dp(12), a.dp(20), a.dp(28))
        }
        val scroll = ScrollView(a).apply {
            clipToPadding = false
            isFillViewport = true
            isVerticalScrollBarEnabled = false
            overScrollMode = View.OVER_SCROLL_IF_CONTENT_SCROLLS
        }
        val content = LinearLayout(a).apply { orientation = LinearLayout.VERTICAL; setPadding(0, 0, 0, a.dp(24)) }""", "Seitenrahmen")
once("""        fun roundedCard(): MaterialCardView = a.card().apply {
            radius = a.dp(20).toFloat()
            strokeColor = a.getColor(R.color.sw_outline)
            strokeWidth = a.dp(1)
            cardElevation = a.dp(2).toFloat()
        }""",
"""        fun roundedCard(): MaterialCardView = a.card().apply {
            radius = a.dp(20).toFloat()
            setCardBackgroundColor(a.getColor(R.color.sw_color_surface))
            strokeColor = a.getColor(R.color.sw_color_outline_subtle)
            strokeWidth = a.dp(1)
            cardElevation = a.dp(3).toFloat()
            useCompatPadding = false
        }""", "Karten")
once("""            box.addView(TextView(a).apply { text = heading; textSize = 19f; setTypeface(typeface, 1); setTextColor(a.getColor(R.color.sw_copper)) })
            box.addView(a.body(description, 13f))""",
"""            box.addView(TextView(a).apply {
                text = heading
                textSize = 18f
                setTypeface(SaitenwerkTypography.semiBold(a))
                setTextColor(a.getColor(R.color.sw_color_accent_bright))
            })
            box.addView(a.body(description, 13f))""", "Trainingspanel")
once("""            val quickBox = LinearLayout(a).apply { orientation = LinearLayout.VERTICAL; setPadding(a.dp(14), a.dp(14), a.dp(14), a.dp(14)) }
            quickBox.addView(TextView(a).apply { text = "Schnellstart"; textSize = 18f; setTypeface(typeface, 1); setTextColor(a.getColor(R.color.sw_text)) })
            quickBox.addView(TextView(a).apply { text = "Wähle nach deinem aktuellen Ziel."; textSize = 12f; setTextColor(a.getColor(R.color.sw_muted)); setPadding(0, a.dp(3), 0, a.dp(8)) })""",
"""            val quickBox = LinearLayout(a).apply { orientation = LinearLayout.VERTICAL; setPadding(a.dp(18), a.dp(18), a.dp(18), a.dp(18)) }
            quickBox.addView(TextView(a).apply {
                text = "Schnellstart"
                textSize = 19f
                setTypeface(SaitenwerkTypography.semiBold(a))
                setTextColor(a.getColor(R.color.sw_color_text_primary))
            })
            quickBox.addView(TextView(a).apply {
                text = "Wähle nach deinem aktuellen Ziel."
                textSize = 13f
                setTextColor(a.getColor(R.color.sw_color_text_secondary))
                setPadding(0, a.dp(4), 0, a.dp(10))
            })""", "Schnellstart-Kopf")
once("""            fun quickButton(text: String, action: () -> Unit): Button = a.button(text).apply { textSize = 12f; minHeight = a.dp(48); setOnClickListener { action() } }""",
"""            fun quickButton(text: String, action: () -> Unit): Button = a.button(text).apply {
                textSize = 13f
                minHeight = a.dp(52)
                setTypeface(SaitenwerkTypography.medium(a))
                setOnClickListener { action() }
            }""", "Schnellstart-Buttons")
qs = block.find("            val row1 = LinearLayout(a).apply { orientation = LinearLayout.HORIZONTAL }")
qe = block.find("            val focusCard = roundedCard()", qs)
if qs < 0 or qe < 0:
    raise SystemExit("FEHLER: Schnellstart-Layout nicht gefunden.")
quick = block[qs:qe]
if quick.count("a.dp(48)") != 7:
    raise SystemExit("FEHLER: Schnellstart-Maße unerwartet; Patch abgebrochen.")
block = block[:qs] + quick.replace("a.dp(48)", "a.dp(52)") + block[qe:]

for old, new in {
    "R.color.sw_copper": "R.color.sw_color_accent",
    "R.color.sw_text": "R.color.sw_color_text_primary",
    "R.color.sw_muted": "R.color.sw_color_text_secondary",
    "R.color.sw_outline": "R.color.sw_color_outline",
    "R.color.sw_surface2": "R.color.sw_color_surface_elevated",
}.items():
    block = block.replace(old, new)

once("""            val focusBox = LinearLayout(a).apply {
                orientation = LinearLayout.VERTICAL
                setPadding(a.dp(14), a.dp(13), a.dp(14), a.dp(13))
            }""",
"""            val focusBox = LinearLayout(a).apply {
                orientation = LinearLayout.VERTICAL
                setPadding(a.dp(18), a.dp(17), a.dp(18), a.dp(17))
            }""", "Tagesfokus-Abstände")
once("""                textSize = 17f
                setTypeface(typeface, 1)
                setTextColor(a.getColor(R.color.sw_color_text_primary))
            }
            val focusText""",
"""                textSize = 18f
                setTypeface(SaitenwerkTypography.semiBold(a))
                setTextColor(a.getColor(R.color.sw_color_text_primary))
            }
            val focusText""", "Tagesfokus-Titel")
once("""            val levelBox = LinearLayout(a).apply { orientation = LinearLayout.VERTICAL; setPadding(a.dp(16), a.dp(15), a.dp(16), a.dp(15)) }""",
"""            val levelBox = LinearLayout(a).apply { orientation = LinearLayout.VERTICAL; setPadding(a.dp(18), a.dp(18), a.dp(18), a.dp(18)) }""", "Level-Abstände")
once("""            levelBox.addView(TextView(a).apply { text = "⭐ Level " + level; textSize = 22f; setTypeface(typeface, 1); setTextColor(a.getColor(R.color.sw_color_accent)) })""",
"""            levelBox.addView(TextView(a).apply {
                text = "⭐ Level " + level
                textSize = 23f
                setTypeface(SaitenwerkTypography.semiBold(a))
                setTextColor(a.getColor(R.color.sw_color_accent_bright))
            })""", "Level-Typografie")
for old, new, label in [
("""            val heroBox = LinearLayout(a).apply { orientation = LinearLayout.VERTICAL; setPadding(a.dp(16), a.dp(15), a.dp(16), a.dp(15)) }""",
 """            val heroBox = LinearLayout(a).apply { orientation = LinearLayout.VERTICAL; setPadding(a.dp(18), a.dp(18), a.dp(18), a.dp(18)) }""", "Lernserie"),
("""            val weekBox = LinearLayout(a).apply { orientation = LinearLayout.VERTICAL; setPadding(a.dp(14), a.dp(13), a.dp(14), a.dp(13)) }""",
 """            val weekBox = LinearLayout(a).apply { orientation = LinearLayout.VERTICAL; setPadding(a.dp(18), a.dp(17), a.dp(18), a.dp(17)) }""", "Wochenziel"),
("""            val skillBox = LinearLayout(a).apply { orientation = LinearLayout.VERTICAL; setPadding(a.dp(14), a.dp(13), a.dp(14), a.dp(13)) }""",
 """            val skillBox = LinearLayout(a).apply { orientation = LinearLayout.VERTICAL; setPadding(a.dp(18), a.dp(17), a.dp(18), a.dp(17)) }""", "Skills"),
("""            val achievementBox = LinearLayout(a).apply { orientation = LinearLayout.VERTICAL; setPadding(a.dp(14), a.dp(13), a.dp(14), a.dp(13)) }""",
 """            val achievementBox = LinearLayout(a).apply { orientation = LinearLayout.VERTICAL; setPadding(a.dp(18), a.dp(17), a.dp(18), a.dp(17)) }""", "Erfolge"),
]:
    once(old, new, label)

block = block.replace("""            content.addView(a.title("Lernstudio"))""",
"""            content.addView(a.title("Lernstudio").apply {
                setTypeface(SaitenwerkTypography.semiBold(a))
            })""", 1)
block = block.replace("""        backToOverview = { overviewAction?.invoke() }
        overviewAction?.invoke()""",
"""        backToOverview = { overviewAction?.invoke() }
        overviewAction?.invoke()
        // LEARN_PREMIUM_VISUAL_V1: visuals only; training, timers and persistence stay unchanged.""", 1)

required = [
    "fun showQuiz()", "fun showRhythm()", "fun showStrumming(", "fun showChanges()",
    "fun showSongPractice()", "fun showGuidedSession()", "fun showRoutine()",
    "recordSession(seconds)", "finishQuizSession()", "stopRhythm()", "stopStrumming()",
    "backToOverview = { overviewAction?.invoke() }", "a.openSection(6)",
    "learn_quiz_correct", "learn_daily_seconds", "learn_week_seconds",
]
missing = [item for item in required if item not in block]
if missing:
    raise SystemExit("FEHLER: Lernfunktionen fehlen: " + ", ".join(missing))
main.write_text(before + block + after, encoding="utf-8")
print("LERNSTUDIO: PASS – Karten, Schnellstart, Typografie, Abstände und semantische Farben aktualisiert; Lernlogik erhalten.")
