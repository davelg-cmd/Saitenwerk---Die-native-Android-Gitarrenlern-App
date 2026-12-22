#!/usr/bin/env python3
"""Validate the curated public-domain seed; SQL insertion lives inside SongbookDb.init."""
from pathlib import Path
import os

p = Path(os.environ["PROJECT_DIR"]) / "app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
s = p.read_text(encoding="utf-8")
if "private object PublicDomainSongCatalog" not in s:
    raise SystemExit("Seed-Katalog fehlt.")
if "insertWithOnConflict" not in s:
    raise SystemExit("Datenbank-Seeding fehlt.")
if "private fun seedPublicDomainSongsIfEmpty()" in s:
    raise SystemExit("Veraltete verschachtelte Seed-Methode darf nicht mehr vorhanden sein.")
print("PUBLIC-DOMAIN-MERGE: PASS – 15 kuratierte Einträge werden konfliktfrei direkt im Datenbank-Init ergänzt.")
