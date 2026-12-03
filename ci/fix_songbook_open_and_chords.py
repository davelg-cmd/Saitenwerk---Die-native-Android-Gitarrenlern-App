#!/usr/bin/env python3
"""Make imported song cards reliably tappable and size them to their content."""
from pathlib import Path
import os

target = Path(os.environ["PROJECT_DIR"]) / "app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
source = target.read_text(encoding="utf-8")

if "card.setOnClickListener { showSong(song) }" not in source:
    old = """                val open = button("Song öffnen  ›").apply { tag = "saitenwerk-primary"; setOnClickListener { showSong(song) } }
                card.addView(open, LinearLayout.LayoutParams(-1, dp(44).toInt().toInt().toInt()).apply { topMargin = dp(12).toInt() })
                content.addView(card, LinearLayout.LayoutParams(-1, dp(150).toInt().toInt().toInt()).apply { bottomMargin = dp(9).toInt() })"""
    new = """                val open = button("Song öffnen  ›").apply { tag = "saitenwerk-primary"; setOnClickListener { showSong(song) } }
                card.addView(open, LinearLayout.LayoutParams(-1, dp(44).toInt().toInt().toInt()).apply { topMargin = dp(12).toInt() })
                card.isClickable = true
                card.isFocusable = true
                card.setOnClickListener { showSong(song) }
                content.addView(card, LinearLayout.LayoutParams(-1, ViewGroup.LayoutParams.WRAP_CONTENT).apply { bottomMargin = dp(9).toInt() })"""
    if old not in source:
        raise SystemExit("FEHLER: Songkarten-Code nicht gefunden.")
    source = source.replace(old, new, 1)

if "card.setOnClickListener { showSong(song) }" not in source:
    raise SystemExit("FEHLER: Songkarten sind nicht anklickbar.")
target.write_text(source, encoding="utf-8")
print("SONGBOOK SONGKARTEN: PASS – Karten sind vollständig anklickbar und nicht mehr abgeschnitten.")
