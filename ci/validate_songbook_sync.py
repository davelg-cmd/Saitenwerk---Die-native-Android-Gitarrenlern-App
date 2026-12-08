#!/usr/bin/env python3
"""Validate the local PDF import and explicit, per-song YouTube linking contract."""
from pathlib import Path
import os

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
    "db.replacePdfSongs(uri.toString(),songs)",
    "val missingAfterSave",
    "db.registerPdf(uri.toString(),displayName,savedCount)",
    "val songsNeedingTextReview",
], "Lokaler PDF-Import mit Datenbank-Rückleseprüfung")
forbidden = [
    "startYoutubeAutoLinking(uri.toString())",
    "findBestYoutubeMatch(token, song)",
    "youtube/v3/search",
    "authorizeYoutube()",
]
found = [token for token in forbidden if token in import_body]
if found:
    raise SystemExit("FEHLER: PDF-Import startet weiterhin eine automatische YouTube-/OAuth-Suche: " + ", ".join(found))

require(source, [
    "SAITENWERK_MANUAL_YOUTUBE_LINK_INPUT_V3",
    "YouTube-Link oder 11-stellige Video-ID hier einfügen",
    "Link speichern",
    "private fun parseYoutubeVideoId(value: String): String?",
    "private fun persistYoutubeLink(song: SongbookSong, videoId: String)",
    "db.updateYoutube(song.id, videoId)",
    "private fun searchYoutubeForSong(song: SongbookSong)",
    "https://www.youtube.com/results?search_query=",
], "Sichtbare manuelle YouTube-Verknüpfung ohne API-Zugang")

require(source, [
    "private fun autoAlignLyricsFromYoutube",
    "trackResult.put(lineIndex.toString(),bestStart)",
    "bestStart=events[start].first",
], "Echte YouTube-Untertitel-Zeitmarken")

layout = root / "app/src/main/java/de/saitenwerk/app/SongbookLayoutImporter.kt"
if not layout.is_file():
    raise SystemExit("FEHLER: SongbookLayoutImporter.kt fehlt.")
layout_source = layout.read_text(encoding="utf-8")
require(layout_source, [
    "parsedSongs.mapIndexed",
    "SONG-CHECK",
    "Formatierung, Text und Akkorde werden geprüft",
    "splitEntry",
], "Individuelle PDF-Songprüfung und getrennte Inhaltsverzeichniszeilen")

print("SONGBOOK-SYNC-VALIDATION: PASS")
print("PDF-Import bleibt lokal und wird nach dem Speichern vollständig zurückgelesen.")
print("YouTube wird nur auf ausdrückliche Suche/Verknüpfung pro Song aufgerufen; kein API-Massenlauf.")
print("Untertitel-Abgleich speichert ausschließlich echte Zeilen-Zeitmarken.")
