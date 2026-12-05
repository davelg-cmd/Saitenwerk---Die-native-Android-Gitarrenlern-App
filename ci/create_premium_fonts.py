#!/usr/bin/env python3
"""Bindet die lokal gebündelte Inter-Schriftfamilie samt OFL-Lizenz ein."""
from pathlib import Path
from urllib.request import Request, urlopen
from zipfile import ZipFile
from io import BytesIO
import os

project = Path(os.environ["PROJECT_DIR"])
font_dir = project / "app/src/main/res/font"
license_dir = project / "app/src/main/assets/licenses"
kotlin_dir = project / "app/src/main/java/de/saitenwerk/app"
font_dir.mkdir(parents=True, exist_ok=True)
license_dir.mkdir(parents=True, exist_ok=True)
kotlin_dir.mkdir(parents=True, exist_ok=True)

url = "https://github.com/rsms/inter/releases/download/v4.1/Inter-4.1.zip"
request = Request(url, headers={"User-Agent": "Saitenwerk-Android-Build/1.0"})
try:
    with urlopen(request, timeout=60) as response:
        payload = response.read()
except Exception as exc:
    raise SystemExit(f"FEHLER: Offizielles Inter-4.1-Archiv konnte nicht geladen werden: {exc}")

if len(payload) < 100_000:
    raise SystemExit("FEHLER: Das geladene Inter-Archiv ist unerwartet klein.")

wanted = {
    "Inter-Regular.otf": "inter_regular.otf",
    "Inter-Medium.otf": "inter_medium.otf",
    "Inter-SemiBold.otf": "inter_semibold.otf",
}
license_data = None
found = {}
try:
    with ZipFile(BytesIO(payload)) as archive:
        for name in archive.namelist():
            base = Path(name).name
            if base in wanted and base not in found:
                found[base] = archive.read(name)
            if base.lower() == "license.txt" and license_data is None:
                license_data = archive.read(name)
except Exception as exc:
    raise SystemExit(f"FEHLER: Inter-Archiv ist ungültig: {exc}")

missing = sorted(set(wanted) - set(found))
if missing:
    raise SystemExit("FEHLER: Inter-Archiv enthält nicht alle benötigten statischen Schnitte: " + ", ".join(missing))
if not license_data or b"SIL OPEN FONT LICENSE" not in license_data.upper():
    raise SystemExit("FEHLER: Die originale SIL-OFL-Lizenz fehlt im Inter-Archiv.")

for original, target_name in wanted.items():
    data = found[original]
    if len(data) < 10_000 or data[:4] not in (b"OTTO", b"\x00\x01\x00\x00"):
        raise SystemExit(f"FEHLER: Font-Datei {original} ist leer oder kein gültiger OpenType-Font.")
    (font_dir / target_name).write_bytes(data)

(license_dir / "Inter-OFL-1.1.txt").write_bytes(license_data)

typography = r'''package de.saitenwerk.app

import android.content.Context
import android.graphics.Typeface
import androidx.core.content.res.ResourcesCompat

/** Zentraler Zugriff auf die lokal eingebetteten Inter-Schnitte. */
object SaitenwerkTypography {
    fun regular(context: Context): Typeface =
        ResourcesCompat.getFont(context, R.font.inter_regular) ?: Typeface.DEFAULT

    fun medium(context: Context): Typeface =
        ResourcesCompat.getFont(context, R.font.inter_medium) ?: regular(context)

    fun semiBold(context: Context): Typeface =
        ResourcesCompat.getFont(context, R.font.inter_semibold) ?: medium(context)
}
'''
(kotlin_dir / "SaitenwerkTypography.kt").write_text(typography, encoding="utf-8")

for filename in wanted.values():
    if not (font_dir / filename).is_file():
        raise SystemExit(f"FEHLER: Schriftdatei fehlt nach dem Schreiben: {filename}")
if not (license_dir / "Inter-OFL-1.1.txt").is_file():
    raise SystemExit("FEHLER: Lizenzdatei wurde nicht abgelegt.")

print("SAITENWERK INTER-FONTS: PASS – Regular, Medium, SemiBold und originale OFL-1.1-Lizenz lokal eingebunden.")
