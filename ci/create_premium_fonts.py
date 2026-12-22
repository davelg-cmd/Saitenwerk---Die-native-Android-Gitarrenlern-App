#!/usr/bin/env python3
"""Bindet Inter 4.1 als lokale variable Android-Schrift samt OFL-Lizenz ein."""
from pathlib import Path
from urllib.request import Request, urlopen
import os

project = Path(os.environ["PROJECT_DIR"])
font_dir = project / "app/src/main/res/font"
license_dir = project / "app/src/main/assets/licenses"
kotlin_dir = project / "app/src/main/java/de/saitenwerk/app"
font_dir.mkdir(parents=True, exist_ok=True)
# Remove legacy static Inter files from the starter project. They collide with
# the XML font-family resources generated below (Android resource names ignore
# file extensions).
for legacy_name in ("inter_regular.otf", "inter_medium.otf", "inter_semibold.otf"):
    legacy_file = font_dir / legacy_name
    if legacy_file.exists():
        legacy_file.unlink()
license_dir.mkdir(parents=True, exist_ok=True)
kotlin_dir.mkdir(parents=True, exist_ok=True)

headers = {"User-Agent": "Saitenwerk-Android-Build/1.0"}
sources = {
    "font": "https://raw.githubusercontent.com/rsms/inter/master/docs/font-files/InterVariable.ttf",
    "license": "https://raw.githubusercontent.com/rsms/inter/master/LICENSE.txt",
}
def download(url: str) -> bytes:
    request = Request(url, headers=headers)
    with urlopen(request, timeout=60) as response:
        return response.read()

try:
    font_data = download(sources["font"])
    license_data = download(sources["license"])
except Exception as exc:
    raise SystemExit(f"FEHLER: Offizielle Inter-Dateien konnten nicht geladen werden: {exc}")

if len(font_data) < 100_000 or font_data[:4] not in (b"\x00\x01\x00\x00", b"OTTO"):
    raise SystemExit("FEHLER: InterVariable.ttf ist leer oder kein gültiger OpenType-Font.")
if not license_data or b"SIL OPEN FONT LICENSE" not in license_data.upper():
    raise SystemExit("FEHLER: Die originale SIL-OFL-Lizenz fehlt.")

(font_dir / "inter_variable.ttf").write_bytes(font_data)
(license_dir / "Inter-OFL-1.1.txt").write_bytes(license_data)

# Android 8+ unterstützt variable Schriftachsen. Jede XML-Ressource definiert
# einen expliziten Gewichtspunkt, alle drei verweisen auf dieselbe geprüfte Datei.
for name, weight in (("inter_regular", 400), ("inter_medium", 500), ("inter_semibold", 600)):
    xml = f'''<?xml version="1.0" encoding="utf-8"?>
<font-family xmlns:android="http://schemas.android.com/apk/res/android">
    <font
        android:font="@font/inter_variable"
        android:fontStyle="normal"
        android:fontWeight="{weight}" />
</font-family>
'''
    (font_dir / f"{name}.xml").write_text(xml, encoding="utf-8")

typography = r'''package de.saitenwerk.app

import android.content.Context
import android.graphics.Typeface
import android.os.Build
import androidx.core.content.res.ResourcesCompat

/** Zentraler Zugriff auf die lokal eingebettete variable Inter-Schriftfamilie. */
object SaitenwerkTypography {
    private fun variable(context: Context): Typeface =
        ResourcesCompat.getFont(context, R.font.inter_regular) ?: Typeface.DEFAULT

    fun regular(context: Context): Typeface =
        if (Build.VERSION.SDK_INT >= 28) Typeface.create(variable(context), 400, false)
        else variable(context)

    fun medium(context: Context): Typeface =
        if (Build.VERSION.SDK_INT >= 28) Typeface.create(variable(context), 500, false)
        else Typeface.create(variable(context), Typeface.BOLD)

    fun semiBold(context: Context): Typeface =
        if (Build.VERSION.SDK_INT >= 28) Typeface.create(variable(context), 600, false)
        else Typeface.create(variable(context), Typeface.BOLD)
}
'''
(kotlin_dir / "SaitenwerkTypography.kt").write_text(typography, encoding="utf-8")

required = [
    font_dir / "inter_variable.ttf",
    font_dir / "inter_regular.xml",
    font_dir / "inter_medium.xml",
    font_dir / "inter_semibold.xml",
    license_dir / "Inter-OFL-1.1.txt",
]
missing = [str(path) for path in required if not path.is_file() or path.stat().st_size == 0]
if missing:
    raise SystemExit("FEHLER: Inter-Ressourcen fehlen: " + ", ".join(missing))

print("SAITENWERK INTER-FONTS: PASS – variable Inter 4.1, Gewichtspunkte 400/500/600 und originale OFL-1.1-Lizenz lokal eingebunden.")
