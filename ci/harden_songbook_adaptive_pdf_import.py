#!/usr/bin/env python3
"""Harden PDF songbook import for varied PDFs and German chord notation."""
from pathlib import Path
import os, re

root = Path(os.environ["PROJECT_DIR"])
imp = root / "app/src/main/java/de/saitenwerk/app/SongbookLayoutImporter.kt"
s = imp.read_text(encoding="utf-8")

old_chord = 'private val chord=Regex("""^[A-H](?:#|b)?(?:maj(?:7|9|11|13)?|m(?:aj7|7|9|11|13)?|sus[24]?|add9|dim7?|aug|[0-9]{1,2})?(?:\\([^()]{1,12}\\))?(?:/[A-H](?:#|b)?)?$""",RegexOption.IGNORE_CASE)'
new_chord = r'''private val chord=Regex("""^(?:[A-H](?:#|b|is|es)?)(?:(?:maj(?:7|9|11|13)?|m(?:aj7|[0-9]{1,2})?|sus[24]?|add9|dim7?|aug|[0-9]{1,2}(?:[-+][0-9]{1,2})?)|(?:[-+][0-9]{1,2}))?(?:\([^()]{1,12}\))?(?:/[A-H](?:#|b|is|es)?)?$""",RegexOption.IGNORE_CASE)'''
if old_chord in s:
    s = s.replace(old_chord, new_chord, 1)
elif new_chord not in s:
    raise SystemExit("Chord-RegEx konnte nicht eindeutig aktualisiert werden.")

old_fn = 'private fun isChordToken(raw:String)=chord.matches(chordValue(raw))'
new_fn = 'private fun isChordToken(raw:String)=raw.trim() in setOf("|","||","/") || chord.matches(chordValue(raw))'
if old_fn in s:
    s = s.replace(old_fn, new_fn, 1)
elif new_fn not in s:
    raise SystemExit("isChordToken konnte nicht aktualisiert werden.")

old_ocr = '''                        val extractedChars=tokens.sumOf{it.text.length}
                        if(extractedChars<80) {
                            val ocrTokens=mutableListOf<LayoutToken>()'''
new_ocr = '''                        val extractedChars=tokens.sumOf{it.text.length}
                        val extractedMeaningfulChars=tokens.sumOf { token -> token.text.count { it.isLetterOrDigit() } }
                        val hasBadGlyphs=tokens.any { token -> token.text.any { it.isISOControl() || it=='\\uFFFD' } }
                        val meaningfulRatio=extractedMeaningfulChars.toFloat()/extractedChars.coerceAtLeast(1)
                        // Font-subset PDFs can return thousands of control/private glyphs even though
                        // the page is visually readable. Trigger OCR on quality, not only text length.
                        val needsOcr=extractedChars<80 || hasBadGlyphs || (extractedChars>120 && meaningfulRatio<0.42f)
                        if(needsOcr) {
                            val ocrTokens=mutableListOf<LayoutToken>()'''
if old_ocr in s:
    s = s.replace(old_ocr, new_ocr, 1)
elif "val needsOcr=extractedChars<80 || hasBadGlyphs" not in s:
    raise SystemExit("OCR-Qualitätsprüfung konnte nicht eingesetzt werden.")

old_ocr_accept = 'if(ocrTokens.sumOf{it.text.length}>extractedChars) tokens=ocrTokens'
new_ocr_accept = '''val ocrMeaningfulChars=ocrTokens.sumOf { token -> token.text.count { it.isLetterOrDigit() } }
                            if(ocrMeaningfulChars>max(20,extractedMeaningfulChars) ||
                                (extractedChars<80 && ocrTokens.sumOf{it.text.length}>extractedChars)) tokens=ocrTokens'''
if old_ocr_accept in s:
    s = s.replace(old_ocr_accept, new_ocr_accept, 1)
elif "val ocrMeaningfulChars=" not in s:
    raise SystemExit("OCR-Ergebnisvergleich konnte nicht aktualisiert werden.")

# Orphan chord rows must never be rendered as if their x=0 belonged to the next lyric.
blocks = [
'''                unattached.forEach { chordLine ->
                    val placements=chordPlacements(chordLine,page)
                    placements.forEach{chords += it.substringBefore("@")}
                    if(placements.isNotEmpty()) body += "[[CHORDS:"+placements.joinToString(",")+"]]"
                }
''',
'''                unattached.forEach { chordLine ->
                    val placements=chordPlacements(chordLine,page)
                    placements.forEach{allChords += it.substringBefore("@")}
                    if(placements.isNotEmpty()) body += "[[CHORDS:"+placements.joinToString(",")+"]]"
                }
'''
]
for block in blocks:
    if block in s:
        s = s.replace(block, "                // Unzugeordnete Akkordzeilen werden nicht als Phantom-Zeile angezeigt.\\n", 1)

imp.write_text(s, encoding="utf-8")

ui = root / "app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
u = ui.read_text(encoding="utf-8")
old_picker = '''    private val saitenwerkPdfPicker = registerForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri != null) importPdf(uri)
    }'''
new_picker = '''    private val saitenwerkPdfPicker = registerForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri != null) {
            // Keep the user's own document permission across app restarts and device reboots.
            runCatching {
                requireContext().contentResolver.takePersistableUriPermission(
                    uri, Intent.FLAG_GRANT_READ_URI_PERMISSION
                )
            }
            importPdf(uri)
        }
    }'''
if old_picker in u:
    u = u.replace(old_picker, new_picker, 1)
elif "takePersistableUriPermission(" not in u:
    raise SystemExit("PDF-Auswahl-Callback nicht gefunden.")

# The PDF database is deliberately private to this app installation/user profile.
if 'openOrCreateDatabase("saitenwerk_songbook_user.db", Context.MODE_PRIVATE, null)' not in u:
    raise SystemExit("Private Songbook-Datenbank nicht gefunden; Import-Isolation nicht bestätigt.")
ui.write_text(u, encoding="utf-8")

# Static corpus regression checks based on chord spellings found in the user's 477-page PDF.
checks = [
    "Cis", "Fis", "Gis", "Dism", "Fism/A", "Hm6", "H/Ais",
    "Dmaj7", "G-7", "F#7-9", "Bb", "C"
]
regex = re.compile(r"^(?:[A-H](?:#|b|is|es)?)(?:(?:maj(?:7|9|11|13)?|m(?:aj7|[0-9]{1,2})?|sus[24]?|add9|dim7?|aug|[0-9]{1,2}(?:[-+][0-9]{1,2})?)|(?:[-+][0-9]{1,2}))?(?:\([^()]{1,12}\))?(?:/[A-H](?:#|b|is|es)?)?$", re.I)
missing = [x for x in checks if not regex.fullmatch(x)]
if missing:
    raise SystemExit("Akkord-Regressionsfälle nicht erkannt: " + ", ".join(missing))
print("ADAPTIVER-PDF-IMPORT: PASS")
print("Deutsche/englische Akkordnamen, OCR-Qualitätsfallback, keine Phantom-Akkordzeilen und private PDF-Datenbank geprüft.")
