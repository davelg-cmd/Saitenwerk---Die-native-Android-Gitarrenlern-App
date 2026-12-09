#!/usr/bin/env python3
from pathlib import Path
import os

p = Path(os.environ["PROJECT_DIR"]) / "app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
s = p.read_text(encoding="utf-8")
start = s.find("fun seedPublicDomainSongsIfEmpty()")
if start < 0: raise SystemExit("Seed-Methode für gemeinfreie Lieder fehlt.")
brace=s.find("{",start); depth=0; end=-1
for i in range(brace,len(s)):
    if s[i]=="{": depth+=1
    elif s[i]=="}":
        depth-=1
        if depth==0: end=i+1; break
if end<0: raise SystemExit("Seed-Methode konnte nicht abgegrenzt werden.")
method = r"""fun seedPublicDomainSongsIfEmpty() {
            PublicDomainSongCatalog.songs.forEach { song ->
                val exists = db.rawQuery(
                    "SELECT 1 FROM songs WHERE lower(title)=lower(?) AND lower(artist)=lower(?) LIMIT 1",
                    arrayOf(song.title, song.artist)
                ).use { it.moveToFirst() }
                if (!exists) upsert(SongbookSong(title=song.title, artist=song.artist,
                    lyrics=song.lyrics, chords=song.chords, source="builtin:public-domain",
                    youtubeId=song.youtubeId, youtubeConfidence=song.confidence))
            }
        }"""
s=s[:start]+method+s[end:]
# The invocation already follows the method in the original catalog script.
p.write_text(s,encoding="utf-8")
print("PUBLIC-DOMAIN-MERGE: PASS – fehlende Klassiker werden einzeln ergänzt; bestehende Einträge bleiben unangetastet.")
