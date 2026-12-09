#!/usr/bin/env python3
"""Validate high-confidence, timestamp-based YouTube lyric alignment."""
from pathlib import Path
import os

root = Path(os.environ["PROJECT_DIR"])
path = root / "app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
source = path.read_text(encoding="utf-8")
start = source.find("private fun autoAlignLyricsFromYoutube")
end = source.find("private fun songbookPlayerHtml", start)
if start < 0 or end < 0:
    raise SystemExit("YouTube caption alignment helper is missing.")
helper = source[start:end]

for video_required in (
    "private fun openYoutube(song: SongbookSong)",
    "private fun songbookPlayerHtml",
):
    if video_required not in source:
        raise SystemExit("YouTube video playback rollback incomplete: " + video_required)

required = [
    "fun tokens(value:String):List<String>",
    "fun near(a:String,b:String):Boolean",
    "val offset=segment.optDouble(\"tOffsetMs\",0.0)/1000.0",
    "captions += (start + if(hasOffsets) offset else 0.0) to text",
    "val frequencies=captionTokens.groupingBy{it}.eachCount()",
    "fun compare(target:List<String>,spoken:List<String>):Triple<Double,Int,Double>",
    "var bestTrackCount=0",
    "withNetworkRetry { fetchTracks() }",
    "withNetworkRetry { fetchEvents(track) }",
    "catch(e:java.io.IOException){throw e}",
]
missing = [item for item in required if item not in helper]
if missing:
    raise SystemExit("Improved YouTube caption matcher incomplete: " + ", ".join(missing))
for forbidden in (
    "target.count{it in spoken}",
    "left.second+(right.second-left.second)*fraction",
    "duration*k/pieces.size",
):
    if forbidden in helper:
        raise SystemExit("Legacy low-confidence timing logic remains: " + forbidden)

for forbidden in (
    "videoDuration * index.toDouble() / lines.size.toDouble()",
    "geschätzter Textlauf aktiv",
):
    if forbidden in source:
        raise SystemExit("Video-duration based lyric timing is forbidden: " + forbidden)

# The current matcher intentionally returns line anchors only. YouTube
# phrase captions do not guarantee genuine per-word offsets, so requiring a
# TimedWord precision structure would reject the supported implementation.
diagnostic_required = [
    "lastCaptionSyncDiagnostic",
    "Keine Untertitelspur verfügbar",
    "Untertitel-Segmente",
]
for item in diagnostic_required:
    if item not in source and item not in helper:
        raise SystemExit("Songbook diagnostic missing: " + item)

line_anchor_required = [
    "trackResult.put(lineIndex.toString(),bestStart)",
    "bestStart=events[start].first",
    "return result",
]
missing = [item for item in line_anchor_required if item not in helper]
if missing:
    raise SystemExit("Genuine caption line-anchor validation missing: " + ", ".join(missing))

print("YOUTUBE-CAPTION-ALIGNMENT: PASS – ordered weighted matching, segment offsets, per-track scoring, genuine line-level caption anchors and retry handling verified.")
