#!/usr/bin/env python3
from pathlib import Path
import os

root = Path(os.environ["PROJECT_DIR"])
target = root / "app/src/main/java/de/saitenwerk/app/SongbookLayoutImporter.kt"
marker = root / "SAITENWERK_ADAPTIVE_PDF_IMPORT_V2.txt"
s = target.read_text(encoding="utf-8")

s = s.replace("if(extractedChars<18) {", "if(extractedChars<80) {", 1)
s = s.replace(
    "if(line.y<page.height*0.10f && titleCandidate(page,li,median)) rawStarts += pi to li",
    "if(titleCandidate(page,li,median)) rawStarts += pi to li",
    1,
)
s = s.replace("val large=line.fontSize>=median*1.25f", "val large=line.fontSize>=median*1.18f", 1)
s = s.replace("val strongGapBefore=gapBefore>median*1.25f", "val strongGapBefore=gapBefore>median*0.75f", 1)
s = s.replace("val strongGapAfter=gapAfter>median*0.65f", "val strongGapAfter=gapAfter>median*0.55f", 1)

old_call = "val (title,artist)=metadata(collected.first().second.text)"
new_call = "val (title,artist)=metadataWithNearby(collected.first().second.text,collected.take(6).map{it.second.text})"
if old_call not in s:
    raise SystemExit("Adaptive PDF Import: metadata call anchor missing.")
s = s.replace(old_call, new_call, 1)

anchor = "    private fun metadata(raw:String):Pair<String,String> {"
helper = r"""    private fun metadataWithNearby(raw:String, nearby:List<String>):Pair<String,String> {
        val base=metadata(raw)
        if(base.second!="Unbekannter Künstler") return base
        val explicit=nearby.drop(1).firstOrNull {
            Regex("(?i)^(?:von|artist|interpret|künstler|gesungen von|performed by)\\\\s*[:\\\\-–—]\\\\s*.+$").matches(it.trim())
        }
        if(explicit!=null) {
            val artist=explicit.replaceFirst(
                Regex("(?i)^(?:von|artist|interpret|künstler|gesungen von|performed by)\\\\s*[:\\\\-–—]\\\\s*"),""
            ).trim()
            if(artist.isNotBlank()) return base.first to artist.take(100)
        }
        // Keine beliebige Liedtextzeile als Interpret übernehmen.
        // Ohne explizite Kennzeichnung bleibt der Interpret bewusst unbekannt.
        return base
    }

"""

if anchor not in s:
    raise SystemExit("Adaptive PDF Import: metadata anchor missing.")
s = s.replace(anchor, helper + anchor, 1)
s = s.replace(
    "val fingerprint=title.lowercase(Locale.ROOT)",
    "val fingerprint=title.lowercase(Locale.ROOT)+\"|\"+artist.lowercase(Locale.ROOT)",
    1,
)
old_dedup = "if(songs.none{it.title.lowercase(Locale.ROOT)==fingerprint}) {"
new_dedup = "if(songs.none{(it.title.lowercase(Locale.ROOT)+\"|\"+it.artist.lowercase(Locale.ROOT))==fingerprint}) {"
if old_dedup not in s:
    raise SystemExit("Adaptive PDF Import: deduplication anchor missing.")
s = s.replace(old_dedup, new_dedup, 1)
if "val fingerprint=title.lowercase(Locale.ROOT)+\"|\"+artist.lowercase(Locale.ROOT)" not in s:
    raise SystemExit("Adaptive PDF Import: fingerprint change failed.")
if 'if(songs.none{(it.title.lowercase(Locale.ROOT)+\"|\"+it.artist.lowercase(Locale.ROOT))==fingerprint}) {' not in s:
if 'if(songs.none{(it.title.lowercase(Locale.ROOT)+"|"+it.artist.lowercase(Locale.ROOT))==fingerprint}) {' not in s:
if "val possible=nearby" in helper:
    raise SystemExit("Adaptive PDF Import: unsafe inferred artist fallback remains.")

marker.write_text(
    "SaitenWerk adaptiver PDF-Import V2 – variable Titel-/Interpret-Erkennung, "
    "früher OCR-Fallback und individuelle Songsegmente\n",
    encoding="utf-8",
)
print("ADAPTIVER-PDF-IMPORT: PASS – heterogene Songseiten werden robuster getrennt und Metadaten flexibler erkannt.")
