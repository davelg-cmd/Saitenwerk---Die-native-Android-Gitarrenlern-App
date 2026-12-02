#!/usr/bin/env python3
"""SaitenWerk Songbook premium library V4 and safe complete PDF removal."""
from pathlib import Path
import os
import re

root = Path(os.environ["PROJECT_DIR"])
path = root / "app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
if not path.is_file():
    raise SystemExit("FEHLER: IntelligentSongbook.kt fehlt.")
s = path.read_text(encoding="utf-8")
marker = "SAITENWERK_SONGBOOK_PREMIUM_V4"
if marker in s:
    print("SONGBOOK PREMIUM V4: bereits angewendet")
    raise SystemExit(0)

pattern = re.compile(r"    fun removePdf\(uri: String\): Int \{.*?\n    \}\n    fun upsert\(song: SongbookSong\): Long \{", re.S)
replacement = '''    fun removePdf(uri: String): Int {
        db.beginTransaction()
        try {
            val affectedSongIds = mutableListOf<Long>()
            db.rawQuery("SELECT song_id FROM song_pdf_sources WHERE pdf_uri=?", arrayOf(uri)).use { cursor ->
                while (cursor.moveToNext()) affectedSongIds += cursor.getLong(0)
            }
            db.delete("song_pdf_sources", "pdf_uri=?", arrayOf(uri))
            var removed = 0
            affectedSongIds.distinct().forEach { songId ->
                removed += db.delete(
                    "songs",
                    "id=? AND NOT EXISTS (SELECT 1 FROM song_pdf_sources WHERE song_id=?)",
                    arrayOf(songId.toString(), songId.toString())
                )
            }
            db.delete("imported_pdfs", "uri=?", arrayOf(uri))
            db.setTransactionSuccessful()
            return removed
        } finally {
            db.endTransaction()
        }
    }
    fun upsert(song: SongbookSong): Long {'''
s2, count = pattern.subn(lambda _: replacement, s, count=1)
if count != 1:
    raise SystemExit("FEHLER: removePdf-Datenbankmethode nicht eindeutig gefunden.")
s = s2

s = s.replace(
    'heroText.addView(label("SONGBOOK",27f,Color.WHITE))',
    'heroText.addView(label("MEINE MUSIK",27f,Color.WHITE))',
    1
)
s = s.replace(
    'heroText.addView(label("Deine persönliche Musikbibliothek",13f,Color.LTGRAY))',
    'heroText.addView(label("Deine Songs. Deine PDFs. Dein Sound.",13f,Color.LTGRAY))',
    1
)
s = s.replace(
    'val musicMark=label("♫",34f,Color.rgb(255,184,92))',
    'val musicMark=label("♫",36f,Color.rgb(255,190,112))',
    1
)
s = s.replace(
    'val remove=button("PDF löschen")',
    '''val remove=button("PDF vollständig entfernen")
                remove.setTextColor(Color.rgb(255,164,145))
                remove.background=android.graphics.drawable.GradientDrawable().apply {
                    cornerRadius=dp(14).toFloat()
                    setColor(Color.rgb(48,31,31))
                    setStroke(dp(1),Color.rgb(133,75,65))
                }''',
    1
)
old_message = r'\" \${pdf.displayName} \" und die ausschließlich daraus importierten Songs werden aus SaitenWerk entfernt. Die Originaldatei auf deinem Gerät bleibt erhalten.'
old_message = old_message.replace(" ", "")
new_message = r'\"\${pdf.displayName}\" wird vollständig aus deiner Saitenwerk-Bibliothek entfernt: PDF-Eintrag, Importzuordnung und ausschließlich daraus stammende Songs. Songs aus anderen PDFs und manuell gespeicherte Songs bleiben erhalten. Die Originaldatei in deinem Gerätespeicher bleibt unverändert.'
if old_message not in s:
    raise SystemExit("FEHLER: Bestätigungsdialog für PDF-Entfernung nicht gefunden.")
s = s.replace(old_message, new_message, 1)

old_remove = '''                            db.removePdf(pdf.uri)
                            runCatching {
                                requireContext().contentResolver.releasePersistableUriPermission(
                                    Uri.parse(pdf.uri), Intent.FLAG_GRANT_READ_URI_PERMISSION
                                )
                            }
                            buildHome()
                            Toast.makeText(requireContext(), "PDF und zugehörige Songs entfernt.", Toast.LENGTH_LONG).show()'''
new_remove = '''                            val removedSongs = db.removePdf(pdf.uri)
                            if (youtubePrefs.getString("pending_pdf_uri", null) == pdf.uri) {
                                youtubePrefs.edit().remove("pending_pdf_uri").apply()
                            }
                            val remainingIds = db.all().map { it.id }.toSet()
                            val currentFavorites = prefs.getStringSet("favorites", emptySet()) ?: emptySet()
                            prefs.edit().putStringSet(
                                "favorites",
                                currentFavorites.filter { it.toLongOrNull() in remainingIds }.toSet()
                            ).apply()
                            runCatching {
                                requireContext().contentResolver.releasePersistableUriPermission(
                                    Uri.parse(pdf.uri), Intent.FLAG_GRANT_READ_URI_PERMISSION
                                )
                            }
                            buildHome()
                            Toast.makeText(
                                requireContext(),
                                "PDF vollständig aus Saitenwerk entfernt. $removedSongs ausschließlich zugehörige Songs gelöscht.",
                                Toast.LENGTH_LONG
                            ).show()'''
if old_remove not in s:
    raise SystemExit("FEHLER: PDF-Entfernungsaktion nicht gefunden.")
s = s.replace(old_remove, new_remove, 1)

s = s.replace(
    "private fun buildHome() { // SONGBOOK_VISUAL_V3",
    "private fun buildHome() { // SONGBOOK_VISUAL_V3 " + marker,
    1
)
if marker not in s:
    raise SystemExit("FEHLER: Songbook V4-Marker konnte nicht gesetzt werden.")
for required in [
    "MEINE MUSIK",
    "Deine Songs. Deine PDFs. Dein Sound.",
    "PDF vollständig entfernen",
    "affectedSongIds",
    "NOT EXISTS (SELECT 1 FROM song_pdf_sources WHERE song_id=?)",
    "currentFavorites.filter",
    "Originaldatei in deinem Gerätespeicher bleibt unverändert",
]:
    if required not in s:
        raise SystemExit("FEHLER: Songbook V4-Prüfpunkt fehlt: " + required)

path.write_text(s, encoding="utf-8")
(root / "SONGBOOK_PREMIUM_V4.txt").write_text(
    "SaitenWerk Songbook Premium V4\n"
    "Premium music-library identity, dedicated destructive PDF removal, transactional source-aware song cleanup, stale favorite cleanup and pending YouTube queue cleanup.\n",
    encoding="utf-8"
)
print("SONGBOOK PREMIUM V4: PASS")
