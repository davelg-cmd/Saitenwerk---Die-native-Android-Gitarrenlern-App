#!/usr/bin/env python3
from pathlib import Path
import os
import re

root = Path(os.environ["PROJECT_DIR"])
target = root / "app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
if not target.is_file():
    raise SystemExit("FEHLER: IntelligentSongbook.kt fehlt.")

s = target.read_text(encoding="utf-8")
start = s.find("    private fun buildHome()")
if start < 0:
    raise SystemExit("FEHLER: buildHome-Bereich nicht gefunden.")

# Find the real end of buildHome() rather than the next named function. The
# Songbook file contains helper/dialog functions between buildHome and the
# YouTube helper, so a plain substring range would patch the wrong function.
def matching_brace(source, open_pos):
    depth = 0
    i = open_pos
    state = "normal"
    while i < len(source):
        c = source[i]
        n = source[i + 1] if i + 1 < len(source) else ""
        if state == "normal":
            if c == "/" and n == "/":
                state = "line_comment"; i += 2; continue
            if c == "/" and n == "*":
                state = "block_comment"; i += 2; continue
            if c == '"' and source[i:i+3] == '"""':
                state = "triple"; i += 3; continue
            if c == '"':
                state = "string"; i += 1; continue
            if c == "'":
                state = "char"; i += 1; continue
            if c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    return i + 1
            i += 1
            continue
        if state == "line_comment":
            if c == "\n":
                state = "normal"
            i += 1
            continue
        if state == "block_comment":
            if c == "*" and n == "/":
                state = "normal"; i += 2
            else:
                i += 1
            continue
        if state == "triple":
            if source[i:i+3] == '"""':
                state = "normal"; i += 3
            else:
                i += 1
            continue
        if state == "string":
            if c == "\\":
                i += 2
            elif c == '"':
                state = "normal"; i += 1
            else:
                i += 1
            continue
        if state == "char":
            if c == "\\":
                i += 2
            elif c == "'":
                state = "normal"; i += 1
            else:
                i += 1
    return -1

open_brace = s.find("{", start)
end = matching_brace(s, open_brace)
if open_brace < 0 or end < 0:
    raise SystemExit("FEHLER: Ende von buildHome() konnte nicht bestimmt werden.")
home = s[start:end]

# V4 already renders the single PDF removal control in the PDF collection card.
# Remove the additional V5 management card completely. It is the second
# "PDF-BUCH ENTFERNEN" control visible in the current screen.
marker = "SAITENWERK_PDF_REMOVE_PANEL_V1"
marker_pos = home.find(marker)
if marker_pos < 0:
    raise SystemExit("FEHLER: V5-PDF-Verwaltungsblock nicht gefunden.")
panel_start = home.rfind("        //", 0, marker_pos)
panel_end = home.find("            root.addView(pdfManagementCard)", marker_pos)
if panel_end < 0:
    raise SystemExit("FEHLER: Ende des V5-PDF-Verwaltungsblocks nicht gefunden.")
panel_end = home.find("\n        }", panel_end)
if panel_end < 0:
    raise SystemExit("FEHLER: Abschluss des V5-PDF-Verwaltungsblocks nicht gefunden.")
panel_end += len("\n        }")
home = home[:panel_start] + home[panel_end:]

# Give the imported-song browser enough vertical space for several cards.
# We deliberately target the ScrollView whose surrounding code contains the
# library tabs/search labels, rather than changing the whole Songbook screen.
scroll_decl = re.compile(r'val\s+(\w+)\s*=\s*ScrollView\(requireContext\(\)\)')
candidates = []
for m in scroll_decl.finditer(home):
    var = m.group(1)
    window = home[m.start():m.start()+2200]
    score = 0
    for marker in ("Meine Songs", "Favoriten", "Klassiker", "Song, Interpret", "DEINE MUSIK", "songList"):
        if marker.lower() in window.lower():
            score += 1
    if score:
        candidates.append((score, m.start(), var))

if not candidates:
    raise SystemExit("FEHLER: Scroll-Fenster der importierten Songs konnte nicht sicher identifiziert werden.")

_, pos, var = max(candidates, key=lambda x: (x[0], -x[1]))

# Remove an earlier marker if this patch is ever replayed on the same source.
home = home.replace("SAITENWERK_SONG_LIST_VIEW_V1", "")

insertion = (
    f'\n        // SAITENWERK_SONG_LIST_VIEW_V1\n'
    f'        {var}.layoutParams = LinearLayout.LayoutParams(-1, dp(360).toInt())\n'
)
home = home[:pos] + home[pos:]
# Re-find the declaration after the unchanged insertion point and inject once.
m = re.search(
    rf'val\s+{re.escape(var)}\s*=\s*ScrollView\(requireContext\(\)\)',
    home
)
if not m:
    raise SystemExit("FEHLER: ScrollView-Deklaration nach Ermittlung nicht mehr auffindbar.")
home = home[:m.end()] + insertion + home[m.end():]

s = s[:start] + home + s[end:]
target.write_text(s, encoding="utf-8")

# Hard validation: exactly one PDF removal action and the expanded song-list marker.
if s.count("PDF vollständig entfernen") != 1:
    raise SystemExit("FEHLER: Es existieren weiterhin mehrere 'PDF vollständig entfernen'-Aktionen.")
if s.count("SAITENWERK_SONG_LIST_VIEW_V1") != 1:
    raise SystemExit("FEHLER: Song-Liste wurde nicht genau einmal vergrößert.")
if "dp(360).toInt()" not in s:
    raise SystemExit("FEHLER: Die neue Höhe des Song-Scroll-Fensters fehlt.")
print("SONGBOOK UI FIX: PASS – doppelte PDF-Entfernung deaktiviert; Song-Liste auf 360dp erweitert.")
for no, line in enumerate(target.read_text(encoding="utf-8").splitlines(), 1):
    if 875 <= no <= 892:
        print(f"DIAGNOSTIK {no}: {line}")
