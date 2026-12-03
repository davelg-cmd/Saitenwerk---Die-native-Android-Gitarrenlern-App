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
end = s.find("\n    private fun autoLinkYoutubeSongs()", start)
if start < 0 or end < 0:
    raise SystemExit("FEHLER: buildHome-Bereich nicht gefunden.")
home = s[start:end]

# V4 already renders the PDF removal control in the PDF collection card.
# V5 appended a second management card, which produced the duplicate button
# visible in the current UI. Remove only the V5 marker block.
home, removed = re.subn(
    r'\n\s*// SAITENWERK_PDF_REMOVE_PANEL_V1.*?\n\s*root\.addView\(pdfManagementCard\)\n\s*}',
    "",
    home,
    flags=re.S,
)
if removed != 1:
    raise SystemExit(f"FEHLER: Doppelte V5-PDF-Verwaltung nicht eindeutig gefunden (Treffer: {removed}).")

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
print("SONGBOOK UI FIX: PASS – doppelte PDF-Entfernung entfernt; Song-Liste auf 360dp erweitert.")
