from pathlib import Path
import os,re
app=Path(os.environ["PROJECT_DIR"])/"app/src/main/java/de/saitenwerk/app"
ui=(app/"IntelligentSongbook.kt").read_text(encoding="utf-8")
cp=(app/"PublicDomainSongChordProgressions.kt").read_text(encoding="utf-8")
expected={
"Am Brunnen vor dem Tore":3,"Die Gedanken sind frei":5,"Der Mond ist aufgegangen":7,
"Das Wandern ist des Müllers Lust":5,"Kein schöner Land in dieser Zeit":4,
"Muss i denn zum Städtele hinaus":3,"Heidenröslein":3,"Der Mai ist gekommen":6,
"Bunt sind schon die Wälder":4,"Ein Jäger aus Kurpfalz":3,"Im schönsten Wiesengrunde":3,
"Wem Gott will rechte Gunst erweisen":4,"Guter Mond, du gehst so stille":3,
"Horch, was kommt von draußen rein":4,"Ännchen von Tharau":4
}
def key(s):
 s=s.lower().replace("ä","a").replace("ö","o").replace("ü","u").replace("ß","s")
 return " ".join(re.sub(r"[^a-z0-9 ]"," ",s).split())
for title,stanzas in expected.items():
 m=re.search(r'Seed\("'+re.escape(title)+r'".*?"""(.*?)"""',ui,re.S)
 if not m: raise SystemExit("Liedtext fehlt: "+title)
 lyrics=m.group(1).strip()
 blocks=[b for b in re.split(r"\n\s*\n",lyrics) if b.strip()]
 lines=[x.strip() for x in lyrics.splitlines() if x.strip()]
 if len(blocks)!=stanzas: raise SystemExit(f"{title}: {len(blocks)} statt {stanzas} Strophen")
 if len(lines)<stanzas*4: raise SystemExit("Zu wenige Liedzeilen: "+title)
 if any(len(x)<3 for x in lines): raise SystemExit("Leere/fehlerhafte Liedzeile: "+title)
 k=key(title)
 p=re.search(r'"'+re.escape(k)+r'" to listOf\((.*?)\n        \)',cp,re.S)
 if not p: raise SystemExit("Akkordzeilen fehlen: "+title)
 rows=len(re.findall(r"listOf\(",p.group(1)))
 if rows!=len(lines): raise SystemExit(f"{title}: {rows} Akkordzeilen für {len(lines)} Textzeilen")
 if len(set(re.findall(r'"([^"]+)"',p.group(1))))<2: raise SystemExit("Keine Akkordwechsel: "+title)
print("PUBLIC-DOMAIN CATALOG: PASS – 15/15 Titel, Strophenumfang und Akkordzeilen vollständig und deckungsgleich.")

# Every built-in public-domain song has a curated, unique YouTube target.
expected_youtube = {
    "Am Brunnen vor dem Tore": "JdbS6tqtpPo",
    "Die Gedanken sind frei": "MKSJ56odw5E",
    "Der Mond ist aufgegangen": "oFdOhCPnep0",
    "Das Wandern ist des Müllers Lust": "g8lWPTmvvbQ",
    "Kein schöner Land in dieser Zeit": "Z2odv_OrqYc",
    "Muss i denn zum Städtele hinaus": "BQMOpiNXjBk",
    "Heidenröslein": "B3QuRqE7QzQ",
    "Der Mai ist gekommen": "n55AOPHT8gY",
    "Bunt sind schon die Wälder": "KmNpam5_mAo",
    "Ein Jäger aus Kurpfalz": "5FnFUvpMuuc",
    "Im schönsten Wiesengrunde": "eqcVs8m4N-U",
    "Wem Gott will rechte Gunst erweisen": "IVHctD6XwFY",
    "Guter Mond, du gehst so stille": "Lc1g3EFmIro",
    "Horch, was kommt von draußen rein": "XI5JzgvTwzk",
    "Ännchen von Tharau": "MV1gFTzwU4M",
}
found_ids = []
for title, expected_id in expected_youtube.items():
    seed_start = ui.find('Seed("' + title + '"')
    if seed_start < 0:
        raise SystemExit("YouTube seed missing: " + title)
    seed_end = ui.find("\\n        Seed(", seed_start + 1)
    if seed_end < 0:
        seed_end = ui.find("\\n    )", seed_start + 1)
    if seed_end < 0:
        raise SystemExit("YouTube seed boundary missing: " + title)
    seed = ui[seed_start:seed_end]
    video = re.search(r'listOf\\([^)]*\\),"([A-Za-z0-9_-]{11})",(\\d+)\\)', seed)
    if not video:
        raise SystemExit("YouTube video ID/confidence missing or malformed: " + title)
    if video.group(1) != expected_id:
        raise SystemExit("Wrong YouTube target for " + title + ": " + video.group(1))
    if int(video.group(2)) < 90:
        raise SystemExit("YouTube target confidence too low: " + title)
    found_ids.append(video.group(1))
if len(found_ids) != len(expected_youtube) or len(set(found_ids)) != len(found_ids):
    raise SystemExit("YouTube catalog contains missing or duplicate video IDs.")
print("YOUTUBE LINK AUDIT: PASS – 15/15 gemeinfreie Songbook-Titel besitzen eindeutige, kuratierte Video-IDs.")
