#!/usr/bin/env python3
"""Veredelt ausschließlich die sichtbare Stimmgerät-Oberfläche; Audio-/Tunerlogik bleibt unangetastet."""
from pathlib import Path
import os

project = Path(os.environ["PROJECT_DIR"])
target = project / "app/src/main/java/de/saitenwerk/app/MainActivity.kt"
source = target.read_text(encoding="utf-8")
marker = "SAITENWERK_TUNER_PREMIUM_V1"
if marker in source:
    print("TUNER PREMIUM: PASS – bereits integriert.")
    raise SystemExit(0)

start = source.find("class TunerFragment : Fragment() {")
end = source.find("\nclass TunerGaugeView", start)
if start < 0 or end < 0:
    raise SystemExit("FEHLER: TunerFragment-Grenzen nicht eindeutig gefunden.")
tuner = source[start:end]

needle = '        instrumentSpinner?.contentDescription = "Instrument auswählen"\n'
count = tuner.count(needle)
if count < 1:
    raise SystemExit("FEHLER: Accessibility-Anker für Instrumentenauswahl fehlt.")
tuner = tuner.replace(needle, "", count)
insert_after = "        }\n        selector.addView(instrumentSpinner, LinearLayout.LayoutParams(-1, a.dp(52)))"
if insert_after not in tuner:
    raise SystemExit("FEHLER: Spinner-Einfügepunkt fehlt.")
tuner = tuner.replace(insert_after,
    "        }\n        instrumentSpinner?.contentDescription = \"Instrument auswählen\"\n        selector.addView(instrumentSpinner, LinearLayout.LayoutParams(-1, a.dp(52)))", 1)

replacements = [
("""        val root = LinearLayout(a).apply { orientation = LinearLayout.VERTICAL }
        root.addView(a.title("Stimmgerät"))""",
 """        // SAITENWERK_TUNER_PREMIUM_V1: einheitliche Abstände und klare Studio-Hierarchie.
        val root = LinearLayout(a).apply { orientation = LinearLayout.VERTICAL; setPadding(a.dp(16), a.dp(4), a.dp(16), a.dp(20)) }
        root.addView(a.title("Stimmgerät"))"""),
("""            setPadding(a.dp(16), a.dp(14), a.dp(16), a.dp(14))""",
 """            setPadding(a.dp(18), a.dp(16), a.dp(18), a.dp(16))"""),
("""            text = "INSTRUMENT"
            textSize = 13f
            setTextColor(a.getColor(R.color.sw_muted))
            setPadding(0, 0, 0, a.dp(6))""",
 """            text = "INSTRUMENT"
            textSize = 12f
            letterSpacing = 0.12f
            typeface = SaitenwerkTypography.semiBold(a)
            setTextColor(a.getColor(R.color.sw_color_text_secondary))
            setPadding(0, 0, 0, a.dp(8))"""),
("""                    setTextColor(a.getColor(R.color.sw_text))
                    textSize = if (dropdown) 14f else 15f
                    setTypeface(typeface, android.graphics.Typeface.BOLD)""",
 """                    setTextColor(a.getColor(R.color.sw_color_text_primary))
                    textSize = if (dropdown) 14f else 15f
                    typeface = SaitenwerkTypography.medium(a)"""),
("""                            setColor(a.getColor(R.color.sw_surface2))
                            cornerRadius = a.dp(14).toFloat()
                            setStroke(a.dp(1), a.getColor(R.color.sw_outline))""",
 """                            setColor(a.getColor(R.color.sw_color_surface_elevated))
                            cornerRadius = a.dp(14).toFloat()
                            setStroke(a.dp(1), a.getColor(R.color.sw_color_outline))"""),
("""            text = "STIMMUNG"
            textSize = 13f
            setTextColor(a.getColor(R.color.sw_muted))
            setPadding(0, a.dp(10), 0, a.dp(4))""",
 """            text = "STIMMUNG"
            textSize = 12f
            letterSpacing = 0.12f
            typeface = SaitenwerkTypography.semiBold(a)
            setTextColor(a.getColor(R.color.sw_color_text_secondary))
            setPadding(0, a.dp(14), 0, a.dp(6))"""),
("""            textSize = 15f
            setTypeface(typeface, android.graphics.Typeface.BOLD)
            setTextColor(a.getColor(R.color.sw_text))
            gravity = Gravity.CENTER_VERTICAL
            setPadding(a.dp(14), a.dp(10), a.dp(48), a.dp(10))""",
 """            textSize = 15f
            typeface = SaitenwerkTypography.medium(a)
            setTextColor(a.getColor(R.color.sw_color_text_primary))
            gravity = Gravity.CENTER_VERTICAL
            setPadding(a.dp(16), a.dp(10), a.dp(48), a.dp(10))"""),
("""                setColor(a.getColor(R.color.sw_surface2))
                cornerRadius = a.dp(12).toFloat()
                setStroke(a.dp(1), a.getColor(R.color.sw_copper))""",
 """                setColor(a.getColor(R.color.sw_color_surface_elevated))
                cornerRadius = a.dp(14).toFloat()
                setStroke(a.dp(1), a.getColor(R.color.sw_color_accent))"""),
("""            setPadding(a.dp(14), a.dp(10), a.dp(14), a.dp(16))""",
 """            setPadding(a.dp(16), a.dp(12), a.dp(16), a.dp(18))"""),
("""            textSize = 14f
            gravity = Gravity.CENTER
            setTextColor(a.getColor(R.color.sw_muted))""",
 """            textSize = 15f
            typeface = SaitenwerkTypography.regular(a)
            gravity = Gravity.CENTER
            setTextColor(a.getColor(R.color.sw_color_text_secondary))"""),
("""            textSize = 68f
            gravity = Gravity.CENTER
            setTextColor(a.getColor(R.color.sw_text))
            setTypeface(typeface, android.graphics.Typeface.BOLD)""",
 """            textSize = 68f
            typeface = SaitenwerkTypography.semiBold(a)
            gravity = Gravity.CENTER
            setTextColor(a.getColor(R.color.sw_color_text_primary))"""),
("""            textSize = 18f
            gravity = Gravity.CENTER
            setTextColor(a.getColor(R.color.sw_muted))""",
 """            textSize = 17f
            typeface = SaitenwerkTypography.medium(a)
            gravity = Gravity.CENTER
            setTextColor(a.getColor(R.color.sw_color_text_secondary))"""),
("""            textSize = 15f
            gravity = Gravity.CENTER
            setTextColor(a.getColor(R.color.sw_muted))""",
 """            textSize = 14f
            typeface = SaitenwerkTypography.regular(a)
            gravity = Gravity.CENTER
            setTextColor(a.getColor(R.color.sw_color_text_muted))"""),
("""            textSize = 15f
            gravity = Gravity.CENTER
            setTypeface(typeface, android.graphics.Typeface.BOLD)
            setTextColor(a.getColor(R.color.sw_copper))""",
 """            textSize = 14f
            letterSpacing = 0.04f
            typeface = SaitenwerkTypography.semiBold(a)
            gravity = Gravity.CENTER
            setTextColor(a.getColor(R.color.sw_color_accent_bright))"""),
]
for old, new in replacements:
    if old not in tuner:
        raise SystemExit(f"FEHLER: Tuner-UI-Anker fehlt: {old[:100]!r}")
    tuner = tuner.replace(old, new, 1)

checks = {
    "Inter für Instrument- und Stimmungslabels": tuner.count("SaitenwerkTypography.semiBold(a)") >= 3,
    "Inter für erkannte Note": "typeface = SaitenwerkTypography.semiBold(a)" in tuner,
    "Semantische Premium-Farben": "R.color.sw_color_text_primary" in tuner and "R.color.sw_color_accent_bright" in tuner,
    "Einmalige Accessibility-Beschreibung": tuner.count(needle) == 1,
    "Tuner-Startlogik erhalten": "if (active) stopTuner() else a.askMic { startTuner() }" in tuner,
    "Audio-Analyse erhalten": "AudioRecord" in tuner and "startTuner()" in tuner and "stopTuner()" in tuner,
    "Instrumente und alternative Stimmungen erhalten": "TuningMode.CHROMATIC" in tuner and "tuningsFor(mode: TuningMode)" in tuner,
}
missing = [name for name, ok in checks.items() if not ok]
if missing:
    raise SystemExit("FEHLER: Tuner-Validierung fehlgeschlagen: " + ", ".join(missing))

source = source[:start] + tuner + source[end:]
target.write_text(source, encoding="utf-8")
print(f"TUNER PREMIUM: PASS – Oberfläche vereinheitlicht, {count} redundante Accessibility-Zuweisungen bereinigt; Instrumentwahl, Stimmungen und Audio-Lebenszyklus unverändert.")
