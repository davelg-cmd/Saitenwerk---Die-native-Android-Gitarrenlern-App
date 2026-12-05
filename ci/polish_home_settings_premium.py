#!/usr/bin/env python3
"""Veredelt Startseite und Einstellungen mit dem zentralen Saitenwerk-Designsystem."""
from pathlib import Path
import os

target = Path(os.environ["PROJECT_DIR"]) / "app/src/main/java/de/saitenwerk/app/MainActivity.kt"
source = target.read_text(encoding="utf-8")
marker = "SAITENWERK_HOME_SETTINGS_PREMIUM_V1"
if marker in source:
    print("HOME/SETTINGS PREMIUM: PASS – bereits integriert.")
    raise SystemExit(0)

home_start = source.find("class HomeFragment : Fragment() {")
settings_start = source.find("class SettingsFragment : Fragment() {", home_start)
tuner_start = source.find("class TunerFragment : Fragment() {", settings_start)
if min(home_start, settings_start, tuner_start) < 0:
    raise SystemExit("FEHLER: Fragmentgrenzen nicht eindeutig gefunden.")
home = source[home_start:settings_start]
settings = source[settings_start:tuner_start]

def apply(block, replacements, label):
    for old, new in replacements:
        if old not in block:
            raise SystemExit(f"FEHLER: {label}-Anker fehlt: {old[:90]!r}")
        block = block.replace(old, new, 1)
    return block

home = apply(home, [
("""        val page=LinearLayout(a).apply { orientation=LinearLayout.VERTICAL; setPadding(a.dp(20),a.dp(14),a.dp(20),a.dp(28)) }""",
 """        // SAITENWERK_HOME_SETTINGS_PREMIUM_V1: konsistenter Außenabstand im 4-dp-Raster.
        val page=LinearLayout(a).apply { orientation=LinearLayout.VERTICAL; setPadding(a.dp(20),a.dp(16),a.dp(20),a.dp(32)) }"""),
("""brand.addView(TextView(a).apply { text="SAITENWERK"; textSize=12f; letterSpacing=0.18f; setTypeface(typeface,1); setTextColor(a.getColor(R.color.sw_copper)) })""",
 """brand.addView(TextView(a).apply { text="SAITENWERK"; textSize=13f; letterSpacing=0.16f; typeface=SaitenwerkTypography.semiBold(a); setTextColor(a.getColor(R.color.sw_color_accent_bright)) })"""),
("""text="⚙"; textSize=22f; gravity=Gravity.CENTER; setTextColor(a.getColor(R.color.sw_text))""",
 """text="⚙"; textSize=22f; gravity=Gravity.CENTER; typeface=SaitenwerkTypography.medium(a); setTextColor(a.getColor(R.color.sw_color_text_primary))"""),
("""setPadding(a.dp(17), a.dp(16), a.dp(17), a.dp(16))""",
 """setPadding(a.dp(20), a.dp(20), a.dp(20), a.dp(20))"""),
("""textSize = 11f
            letterSpacing = 0.12f
            setTypeface(typeface, android.graphics.Typeface.BOLD)""",
 """textSize = 12f
            letterSpacing = 0.12f
            typeface = SaitenwerkTypography.semiBold(a)"""),
("""textSize = 14f
            setTextColor(a.getColor(R.color.sw_text))""",
 """textSize = 15f
            typeface = SaitenwerkTypography.regular(a)
            setTextColor(a.getColor(R.color.sw_color_text_primary))"""),
("""textSize = 17f
                setTypeface(typeface, android.graphics.Typeface.BOLD)""",
 """textSize = 18f
                typeface = SaitenwerkTypography.semiBold(a)"""),
("""textSize = 10f
                setTextColor(a.getColor(R.color.sw_muted))""",
 """textSize = 11f
                typeface = SaitenwerkTypography.regular(a)
                setTextColor(a.getColor(R.color.sw_color_text_secondary))"""),
("""LinearLayout.LayoutParams(0, a.dp(50), 1f).apply { rightMargin = a.dp(6) }""",
 """LinearLayout.LayoutParams(0, a.dp(52), 1f).apply { rightMargin = a.dp(6) }"""),
("""LinearLayout.LayoutParams(0, a.dp(50), 1f).apply { leftMargin = a.dp(6) }""",
 """LinearLayout.LayoutParams(0, a.dp(52), 1f).apply { leftMargin = a.dp(6) }"""),
("""text="DEIN MUSIKALISCHER BEGLEITER"; textSize=10f; letterSpacing=0.16f; setTypeface(typeface,1); setTextColor(a.getColor(R.color.sw_copper))""",
 """text="DEIN MUSIKALISCHER BEGLEITER"; textSize=11f; letterSpacing=0.14f; typeface=SaitenwerkTypography.semiBold(a); setTextColor(a.getColor(R.color.sw_color_accent_bright))"""),
("""text="Spiel. Lerne. Kling besser."; textSize=25f; setTypeface(typeface,1); setTextColor(a.getColor(R.color.sw_text)); setPadding(0,a.dp(7),0,a.dp(5))""",
 """text="Spiel. Lerne. Kling besser."; textSize=27f; typeface=SaitenwerkTypography.semiBold(a); setTextColor(a.getColor(R.color.sw_color_text_primary)); setPadding(0,a.dp(8),0,a.dp(6))"""),
("""page.addView(TextView(a).apply { text="DEIN WORKSPACE"; textSize=11f; letterSpacing=0.14f; setTypeface(typeface,1); setTextColor(a.getColor(R.color.sw_muted)); setPadding(a.dp(2),a.dp(24),0,a.dp(10)) })""",
 """page.addView(TextView(a).apply { text="DEIN WORKSPACE"; textSize=12f; letterSpacing=0.14f; typeface=SaitenwerkTypography.semiBold(a); setTextColor(a.getColor(R.color.sw_color_text_secondary)); setPadding(a.dp(2),a.dp(24),0,a.dp(12)) })"""),
("""setPadding(a.dp(15),a.dp(15),a.dp(14),a.dp(15))""",
 """setPadding(a.dp(16),a.dp(16),a.dp(16),a.dp(16))"""),
("""LinearLayout.LayoutParams(a.dp(48),a.dp(48)))""",
 """LinearLayout.LayoutParams(a.dp(52),a.dp(52)))"""),
("""text=title; textSize=16f; setTypeface(typeface,1); setTextColor(a.getColor(R.color.sw_text))""",
 """text=title; textSize=17f; typeface=SaitenwerkTypography.semiBold(a); setTextColor(a.getColor(R.color.sw_color_text_primary))"""),
("""text=detail; textSize=12f; setTextColor(a.getColor(R.color.sw_muted)); setPadding(0,a.dp(3),0,0)""",
 """text=detail; textSize=13f; typeface=SaitenwerkTypography.regular(a); setTextColor(a.getColor(R.color.sw_color_text_secondary)); setPadding(0,a.dp(4),0,0)"""),
], "Startseite")

settings = apply(settings, [
("""        val page=LinearLayout(a).apply { orientation=LinearLayout.VERTICAL; setPadding(a.dp(20),a.dp(12),a.dp(20),a.dp(28)) }
        page.addView(TextView(a).apply { text="Einstellungen"; textSize=27f; setTypeface(typeface,1); setTextColor(a.getColor(R.color.sw_text)); setPadding(0,a.dp(8),0,a.dp(4)) })
        page.addView(TextView(a).apply { text="Saitenwerk an deinen Alltag anpassen."; textSize=14f; setTextColor(a.getColor(R.color.sw_muted)); setPadding(0,0,0,a.dp(20)) })""",
 """        // Einstellungen verwenden dieselbe Typografie, Kartenhierarchie und Abstandslogik wie die Startseite.
        val page=LinearLayout(a).apply { orientation=LinearLayout.VERTICAL; setPadding(a.dp(20),a.dp(16),a.dp(20),a.dp(32)) }
        page.addView(TextView(a).apply { text="Einstellungen"; textSize=28f; typeface=SaitenwerkTypography.semiBold(a); setTextColor(a.getColor(R.color.sw_color_text_primary)); setPadding(0,a.dp(8),0,a.dp(6)) })
        page.addView(TextView(a).apply { text="Saitenwerk an deinen Alltag anpassen."; textSize=15f; typeface=SaitenwerkTypography.regular(a); setTextColor(a.getColor(R.color.sw_color_text_secondary)); setPadding(0,0,0,a.dp(22)) })"""),
("""            val card=a.card().apply { radius=a.dp(18).toFloat(); strokeColor=a.getColor(R.color.sw_outline); strokeWidth=a.dp(1) }
            val box=LinearLayout(a).apply { orientation=LinearLayout.VERTICAL; setPadding(a.dp(18),a.dp(17),a.dp(18),a.dp(17)) }
            box.addView(TextView(a).apply { text=title; textSize=17f; setTypeface(typeface,1); setTextColor(a.getColor(R.color.sw_text)) })
            box.addView(TextView(a).apply { text=description; textSize=13f; setLineSpacing(a.dp(2).toFloat(),1f); setTextColor(a.getColor(R.color.sw_muted)); setPadding(0,a.dp(5),0,a.dp(14)) })
            box.addView(a.button(actionLabel).apply { textSize=14f; minHeight=a.dp(48); background=android.graphics.drawable.GradientDrawable().apply { cornerRadius=a.dp(14).toFloat(); setColor(a.getColor(R.color.sw_surface2)); setStroke(a.dp(1),a.getColor(R.color.sw_copper)) }; setOnClickListener { action() } },LinearLayout.LayoutParams(-1,a.dp(48)))
            card.addView(box); page.addView(card,LinearLayout.LayoutParams(-1,-2).apply { bottomMargin=a.dp(13) })""",
 """            val card=a.card().apply { radius=a.dp(20).toFloat(); strokeColor=a.getColor(R.color.sw_color_outline); strokeWidth=a.dp(1) }
            val box=LinearLayout(a).apply { orientation=LinearLayout.VERTICAL; setPadding(a.dp(20),a.dp(20),a.dp(20),a.dp(20)) }
            box.addView(TextView(a).apply { text=title; textSize=18f; typeface=SaitenwerkTypography.semiBold(a); setTextColor(a.getColor(R.color.sw_color_text_primary)) })
            box.addView(TextView(a).apply { text=description; textSize=14f; typeface=SaitenwerkTypography.regular(a); setLineSpacing(a.dp(3).toFloat(),1f); setTextColor(a.getColor(R.color.sw_color_text_secondary)); setPadding(0,a.dp(7),0,a.dp(16)) })
            box.addView(a.button(actionLabel).apply { textSize=14f; minHeight=a.dp(52); background=android.graphics.drawable.GradientDrawable().apply { cornerRadius=a.dp(14).toFloat(); setColor(a.getColor(R.color.sw_color_surface_elevated)); setStroke(a.dp(1),a.getColor(R.color.sw_color_accent)) }; setOnClickListener { action() } },LinearLayout.LayoutParams(-1,a.dp(52)))
            card.addView(box); page.addView(card,LinearLayout.LayoutParams(-1,-2).apply { bottomMargin=a.dp(16) })"""),
("""val aboutCard = a.card().apply { radius = a.dp(18).toFloat(); strokeColor = a.getColor(R.color.sw_outline); strokeWidth = a.dp(1) }
        val aboutBox = LinearLayout(a).apply { orientation = LinearLayout.VERTICAL; setPadding(a.dp(18), a.dp(17), a.dp(18), a.dp(17)) }""",
 """val aboutCard = a.card().apply { radius = a.dp(20).toFloat(); strokeColor = a.getColor(R.color.sw_color_outline); strokeWidth = a.dp(1) }
        val aboutBox = LinearLayout(a).apply { orientation = LinearLayout.VERTICAL; setPadding(a.dp(20), a.dp(20), a.dp(20), a.dp(20)) }"""),
("""            textSize = 17f
            setTypeface(typeface, android.graphics.Typeface.BOLD)
            setTextColor(a.getColor(R.color.sw_copper))""",
 """            textSize = 18f
            typeface = SaitenwerkTypography.semiBold(a)
            setTextColor(a.getColor(R.color.sw_color_accent_bright))"""),
("""            textSize = 14f
            setLineSpacing(a.dp(2).toFloat(), 1f)
            setTextColor(a.getColor(R.color.sw_muted))""",
 """            textSize = 14f
            typeface = SaitenwerkTypography.regular(a)
            setLineSpacing(a.dp(3).toFloat(), 1f)
            setTextColor(a.getColor(R.color.sw_color_text_secondary))"""),
("""val appInfoCard = a.card().apply { radius = a.dp(18).toFloat(); strokeColor = a.getColor(R.color.sw_outline); strokeWidth = a.dp(1) }
        val appInfoBox = LinearLayout(a).apply { orientation = LinearLayout.VERTICAL; setPadding(a.dp(18), a.dp(17), a.dp(18), a.dp(17)) }""",
 """val appInfoCard = a.card().apply { radius = a.dp(20).toFloat(); strokeColor = a.getColor(R.color.sw_color_outline); strokeWidth = a.dp(1) }
        val appInfoBox = LinearLayout(a).apply { orientation = LinearLayout.VERTICAL; setPadding(a.dp(20), a.dp(20), a.dp(20), a.dp(20)) }"""),
], "Einstellungen")

checks = {
    "Startseite verwendet Inter": "typeface=SaitenwerkTypography.semiBold(a)" in home,
    "Startseiten-Aktionen mindestens 52 dp": home.count("a.dp(52)") >= 4,
    "Einstellungstitel vereinheitlicht": 'text="Einstellungen"; textSize=28f' in settings,
    "Einstellungsaktionen mindestens 52 dp": "LinearLayout.LayoutParams(-1,a.dp(52))" in settings,
    "Updatefunktion erhalten": "Nach Updates suchen" in settings,
    "Fortschrittsreset erhalten": "Alles zurücksetzen" in settings,
    "Über-Text erhalten": "Man muss nicht alles können, um etwas Eigenes zu erschaffen." in settings,
}
missing = [name for name, ok in checks.items() if not ok]
if missing:
    raise SystemExit("FEHLER: UI-Validierung fehlgeschlagen: " + ", ".join(missing))

source = source[:home_start] + home + settings + source[tuner_start:]
target.write_text(source, encoding="utf-8")
print("HOME/SETTINGS PREMIUM: PASS – Typografie, Kartenabstände, Kontraste und 52-dp-Touchflächen vereinheitlicht; Update-, Reset- und About-Logik unverändert.")
