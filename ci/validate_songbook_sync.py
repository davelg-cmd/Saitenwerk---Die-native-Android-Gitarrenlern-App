#!/usr/bin/env python3
"""Validate the generated Songbook import and per-song YouTube sync contract."""
from pathlib import Path
import os
import sys

root = Path(os.environ["PROJECT_DIR"])
songbook = root / "app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
if not songbook.is_file():
    raise SystemExit("FEHLER: IntelligentSongbook.kt fehlt.")
source = songbook.read_text(encoding="utf-8")

def require(section: str, tokens: list[str], label: str) -> None:
    missing = [token for token in tokens if token not in section]
    if missing:
        raise SystemExit(f"FEHLER: {label}: " + ", ".join(missing))

def function_body(name: str, next_name: str) -> str:
    start = source.find(name)
    end = source.find(next_name, start + len(name)) if start >= 0 else -1
    if start < 0 or end < 0:
        raise SystemExit(f"FEHLER: Kotlin-Funktion nicht eindeutig gefunden: {name}")
    return source[start:end]

import_body = function_body(
    "private fun importPdf(uri:Uri)",
    "private fun queryPdfDisplayName"
)
require(import_body, [
    '.setPositiveButton("Songbook öffnen")',
    "buildHome()",
    "startYoutubeAutoLinking(uri.toString())",
], "PDF-Import und Start der Synchronisierung")
button_start = import_body.find('.setPositiveButton("Songbook öffnen")')
button_end = import_body.find(".show()", button_start)
button = import_body[button_start:button_end]
if button.find("buildHome()") < 0 or button.find("startYoutubeAutoLinking(uri.toString())") < button.find("buildHome()"):
    raise SystemExit("FEHLER: Synchronisierung muss nach dem Neuaufbau der Songbook-Oberfläche gestartet werden.")
if import_body.count("startYoutubeAutoLinking(uri.toString())") != 1:
    raise SystemExit("FEHLER: Automatischer YouTube-Abgleich wird mehrfach oder außerhalb des Öffnen-Buttons gestartet.")

sync_body = function_body(
    "private fun startYoutubeAutoLinking(source: String)",
    "private data class YoutubeMatch"
)
require(sync_body, [
    "val syncProgressCard = card()",
    "val syncProgressStatus = label(",
    "val syncProgressBar = ProgressBar(",
    "root.addView(syncProgressCard, 0)",
    "for (song in batch)",
    "val current = processed + 1",
    "syncProgressBar.progress = completed.coerceIn(0, syncProgressBar.max)",
    "autoAlignLyricsFromYoutube(match.videoId, songLines)",
    'putString("times_${song.id}", aligned.toString())',
    "synced++",
    "syncWithoutCaptions++",
    "Synchronisierung beendet:",
    "$synced mit Textmarken",
], "Per-Song-Fortschritt und Untertitel-Zeitmarken")

require(sync_body, [
    "val cached = cachedYoutubeMatch(song)",
    "if (cached == null && apiRequests >= 10)",
    "val match = cached ?: findBestYoutubeMatch(token, song)",
    "batchLimitReached",
], "YouTube-Kontingentschutz")
if sync_body.find("val cached = cachedYoutubeMatch(song)") > sync_body.find("val match = cached ?: findBestYoutubeMatch(token, song)"):
    raise SystemExit("FEHLER: Cache muss vor einer neuen YouTube-Suche geprüft werden.")

layout = root / "app/src/main/java/de/saitenwerk/app/SongbookLayoutImporter.kt"
if not layout.is_file():
    raise SystemExit("FEHLER: SongbookLayoutImporter.kt fehlt.")
layout_source = layout.read_text(encoding="utf-8")
require(layout_source, [
    "parsedSongs.mapIndexed",
    "SONG-CHECK",
    "Formatierung, Text und Akkorde werden geprüft",
], "Individuelle PDF-Songprüfung")

print("SONGBOOK-SYNC-VALIDATION: PASS")
print("Import startet den Abgleich erst nach dem Neuaufbau der sichtbaren Songbook-Oberfläche.")
print("Songzähler, Fortschrittsbalken, individuelle Textmarken, fehlende Untertitel und 10er-API-Limit geprüft.")
print("PDF-Erkennung wird pro erkanntem Song diagnostiziert.")
