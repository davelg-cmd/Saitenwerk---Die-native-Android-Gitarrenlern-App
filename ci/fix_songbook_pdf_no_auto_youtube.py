#!/usr/bin/env python3
"""Keep PDF import local; YouTube linking is explicitly per song only."""
from pathlib import Path
import os

root = Path(os.environ["PROJECT_DIR"])
target = root / "app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
if not target.is_file():
    raise SystemExit("FEHLER: IntelligentSongbook.kt fehlt.")
source = target.read_text(encoding="utf-8")
start = source.find("private fun importPdf(uri:Uri)")
end = source.find("\n    private fun ", start + 1) if start >= 0 else -1
if start < 0 or end < 0:
    raise SystemExit("FEHLER: PDF-Importmethode nicht eindeutig gefunden.")
method = source[start:end]
call = "startYoutubeAutoLinking(uri.toString())"
if call in method:
    method = method.replace(call, "")
    source = source[:start] + method + source[end:]
    target.write_text(source, encoding="utf-8")
method_start = source.find("private fun importPdf(uri:Uri)")
method_end = source.find("\n    private fun ", method_start + 1)
method = source[method_start:method_end]
if call in method or "findBestYoutubeMatch(token, song)" in method:
    raise SystemExit("FEHLER: Automatische YouTube-Suche ist im PDF-Import weiterhin aktiv.")
print("PDF-IMPORT-LOCAL-ONLY: PASS – YouTube wird beim Import nicht automatisch gesucht.")
