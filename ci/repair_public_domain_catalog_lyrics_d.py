from pathlib import Path
import os,re
app=Path(os.environ["PROJECT_DIR"])/"app/src/main/java/de/saitenwerk/app"
up=app/"IntelligentSongbook.kt"; cp=app/"PublicDomainSongChordProgressions.kt"; ui=up.read_text(encoding="utf-8")
data={
"Das Wandern ist des Müllers Lust":("Das Wandern ist des Müllers Lust,|Das Wandern ist des Müllers Lust,|Das Wandern.|Das muss ein schlechter Müller sein,|Dem niemals fiel das Wandern ein,|Dem niemals fiel das Wandern ein,|Das Wandern.~Vom Wasser haben wir's gelernt,|Vom Wasser haben wir's gelernt,|Vom Wasser:|Das hat nicht Rast bei Tag und Nacht,|Ist stets auf Wanderschaft bedacht,|Ist stets auf Wanderschaft bedacht,|Das Wasser.~Das sehn wir auch den Rädern ab,|Das sehn wir auch den Rädern ab,|Den Rädern:|Die gar nicht gerne stille stehn,|Die sich bei Tage weiter drehn,|Die sich bei Tage weiter drehn,|Die Räder.~Die Steine selbst, so schwer sie sind,|Die Steine selbst, so schwer sie sind,|Die Steine:|Sie tanzen mit den muntern Reihn|Und wollen gar noch schneller sein,|Und wollen gar noch schneller sein,|Die Steine.~O Wandern, Wandern, meine Lust,|O Wandern, Wandern, meine Lust,|O Wandern!|Herr Meister und Frau Meisterin,|Lasst mich in Frieden weiterziehn,|Lasst mich in Frieden weiterziehn|Und wandern!",["B","Es","B","F","B","F","B"]),
"Muss i denn zum Städtele hinaus":("Muss i denn zum Städtele naus,|Städtele naus, und du, mein Schatz, bleibst hier?|Wenn i wiedrum komm, kehr i ein bei dir,|Kann i glei net allweil bei dir sein,|Han i doch mein Freud an dir,|Mein Schatz, ich bleib dir treu.~Wie du weinst, dass i wandere muss,|Wandere muss, wie wenn d'Lieb wär vorbei;|Sind auch draußen der Mädele viel,|Lieber Schatz, i bleib dir treu,|Denk du net, wenn i 'ne Andre seh,|Mein Herz bleibt stets bei dir.~Übers Jahr, wenn me Träubele schneid't,|Stell i hier mi wiedrum ein;|Bin i dann dein Schätzele noch,|So soll die Hochzeit sein,|Über's Jahr ist die Zeit vorbei,|Dann gehören wir uns zwei.",["E","A","E","H7","E","A"])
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
print("PUBLIC DOMAIN LYRICS 4/4: PASS – letzte zwei Katalogfassungen vervollständigt.")
