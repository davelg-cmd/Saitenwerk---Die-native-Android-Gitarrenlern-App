from pathlib import Path
import os,re
app=Path(os.environ["PROJECT_DIR"])/"app/src/main/java/de/saitenwerk/app"
up=app/"IntelligentSongbook.kt"; cp=app/"PublicDomainSongChordProgressions.kt"; ui=up.read_text(encoding="utf-8")
data={
"Ein Jäger aus Kurpfalz":("Ein Jäger aus Kurpfalz,|Der reitet durch den grünen Wald,|Er schießt das Wild daher,|Gleich wie es ihm gefällt,|Juja, juja, gar lustig ist die Jägerei,|Allhier auf grüner Heid,|Allhier auf grüner Heid!~Auf, sattelt mir mein Pferd,|Und legt darauf den Mantelsack,|So reit ich hin und her,|Als Jäger aus Kurpfalz,|Juja, juja, gar lustig ist die Jägerei,|Allhier auf grüner Heid,|Allhier auf grüner Heid!~Jetzt reit ich nicht mehr heim,|Bis dass der Kuckuck Kuckuck schreit,|Er schreit die ganze Nacht,|Allhier auf grüner Heid,|Juja, juja, gar lustig ist die Jägerei,|Allhier auf grüner Heid,|Allhier auf grüner Heid!",["F","B","F","C7","F","B","F"]),
"Guter Mond, du gehst so stille":("Guter Mond, du gehst so stille|Durch die Abendwolken hin;|Deines Schöpfers weiser Wille|Hieß auf jene Bahn dich ziehn.|Leuchte freundlich jedem Müden|In das stille Kämmerlein,|Und dein Schimmer gieße Frieden|Ins bedrängte Herz hinein.~Guter Mond, du wandelst leise|An dem blauen Himmelszelt,|Wo dich Gott zu seinem Preise|Hat als Leuchte hingestellt.|Blicke traulich zu uns nieder|Durch die Nacht aufs Erdenrund,|Als ein treuer Menschenhüter|Tust du Gottes Liebe kund.~Guter Mond, so sanft und milde|Glänzest du im Sternenmeer,|Wallest in dem Lichtgefilde|Hehr und feierlich einher.|Menschentröster, Gottesbote,|Der auf Friedenswolken thront,|Zu der schönsten Morgenröte|Führst du uns, o guter Mond!",["F","C7","F","C7","F","B","F","C7"]),
"Horch, was kommt von draußen rein":("Horch, was kommt von draußen rein?|Hollahi, hollaho!|Wird wohl mein Feinsliebchen sein.|Hollahiaho!|Geht vorbei und schaut nicht rein,|Hollahi, hollaho,|Wird's wohl nicht gewesen sein.|Hollahiaho!~Leute haben's oft gesagt,|Hollahi, hollaho,|Was ich für ein Feinsliebchen hab.|Hollahiaho!|Lass sie reden, schweig fein still,|Hollahi, hollaho,|Kann ja lieben, wen ich will.|Hollahiaho!~Wenn mein Liebchen Hochzeit hat,|Hollahi, hollaho,|Ist für mich ein Trauertag.|Hollahiaho!|Geh ich in mein Kämmerlein,|Hollahi, hollaho,|Trage meinen Schmerz allein.|Hollahiaho!~Wenn ich dann gestorben bin,|Hollahi, hollaho,|Trägt man mich zum Grabe hin.|Hollahiaho!|Setzt mir keinen Leichenstein,|Hollahi, hollaho,|Pflanzt mir drauf Vergissnichtmein.|Hollahiaho!",["C","G7","C","G7","F","C","G7","C"])
}
for title,(encoded,pattern) in data.items():
 lyrics="\n\n".join("\n".join(st.split("|")) for st in encoded.split("~"))
 rx=re.compile(r'(Seed\("'+re.escape(title)+r'".*?""")(.*?)(""",listOf\([^)]*\))',re.S)
 ui,n=rx.subn(lambda m:m.group(1)+lyrics+m.group(3),ui,count=1)
 if n!=1: raise SystemExit("Seed nicht eindeutig: "+title)
 key=re.sub(r"[^a-z0-9 ]"," ",title.lower().replace("ä","a").replace("ö","o").replace("ü","u").replace("ß","s")); key=" ".join(key.split())
 count=sum(len(st.split("|")) for st in encoded.split("~"))
 if any(len(st.split("|"))!=len(pattern) for st in encoded.split("~")): raise SystemExit("Strophenform inkonsistent: "+title)
 cs=cp.read_text(encoding="utf-8")
 block='"'+key+'" to listOf(\n'+",\n".join("            listOf("+", ".join('"'+c+'"' for c in pattern)+")" for _ in range(count//len(pattern)))+"\n        )"
 rx2=re.compile(r'("'+re.escape(key)+r'" to listOf\()(.*?)(\n        \))',re.S)
 cs,n=rx2.subn(lambda m:block,cs,count=1)
 if n!=1: raise SystemExit("Akkordfolge nicht gefunden: "+title)
 cp.write_text(cs,encoding="utf-8")
up.write_text(ui,encoding="utf-8")
print("PUBLIC DOMAIN LYRICS 3/3: PASS – 3 weitere historische Fassungen und Akkordzeilen.")
