from pathlib import Path
import os,re
root=Path(os.environ["PROJECT_DIR"]); app=root/"app/src/main/java/de/saitenwerk/app"
ui_path=app/"IntelligentSongbook.kt"; cp=app/"PublicDomainSongChordProgressions.kt"
ui=ui_path.read_text(encoding="utf-8")
data={
"Am Brunnen vor dem Tore":("Am Brunnen vor dem Tore,|Da steht ein Lindenbaum:|Ich träumt' in seinem Schatten|So manchen süßen Traum.|Ich schnitt in seine Rinde|So manches liebe Wort;|Es zog in Freud und Leide|Zu ihm mich immer fort,|Zu ihm mich immer fort.~Ich musst' auch heute wandern|Vorbei in tiefer Nacht,|Da hab ich noch im Dunkel|Die Augen zugemacht.|Und seine Zweige rauschten,|Als riefen sie mir zu:|Komm her zu mir, Geselle,|Hier findst Du Deine Ruh,|Hier findst Du Deine Ruh!~Die kalten Winde bliesen|Mir grad ins Angesicht;|Der Hut flog mir vom Kopfe,|Ich wendete mich nicht.|Nun bin ich manche Stunde|Entfernt von jenem Ort,|Und immer hör ich's rauschen:|Du fändest Ruhe dort,|Du fändest Ruhe dort!",["D","A7","D","G","D","A7","D","A7","D"]),
"Die Gedanken sind frei":("Die Gedanken sind frei,|Wer kann sie erraten?|Sie fliegen vorbei|Wie nächtliche Schatten.|Kein Mensch kann sie wissen,|Kein Jäger sie schießen.|Es bleibet dabei:|Die Gedanken sind frei.~Ich denke was ich will|Und was mich beglücket,|Doch alles in der Still|Und wie es sich schicket.|Mein Wunsch und Begehren|Kann niemand verwehren.|Es bleibet dabei:|Die Gedanken sind frei.~Sperrt man mich gleich ein|Im finsteren Kerker,|So sind es doch nur|Vergebliche Werke;|Denn meine Gedanken|Zerreißen die Schranken|Und Mauern entzwei:|Die Gedanken sind frei.~Jetzt will ich auf immer|Der Liebe entsagen|Und will mich nicht mehr|Mit Grillen so plagen.|Man kann ja im Herzen|Stets lachen und scherzen|Und denken dabei:|Die Gedanken sind frei.~Ich liebe den Wein,|Mein Mädchen vor allen,|Die tut mir allein|Am besten gefallen.|Ich bin nicht alleine|Bei meinem Glas Weine,|Mein Mädchen dabei:|Die Gedanken sind frei!",["C","G7","C","G7","C","G7","F","C"]),
"Der Mond ist aufgegangen":("Der Mond ist aufgegangen,|Die goldnen Sternlein prangen|Am Himmel hell und klar.|Der Wald steht schwarz und schweiget,|Und aus den Wiesen steiget|Der weiße Nebel wunderbar.~Wie ist die Welt so stille|Und in der Dämmrung Hülle|So traulich und so hold!|Als eine stille Kammer,|Wo ihr des Tages Jammer|Verschlafen und vergessen sollt.~Seht ihr den Mond dort stehen?|Er ist nur halb zu sehen|Und ist doch rund und schön.|So sind wohl manche Sachen,|Die wir getrost belachen,|Weil unsre Augen sie nicht sehn.~Wir stolzen Menschenkinder|Sind eitel arme Sünder|Und wissen gar nicht viel.|Wir spinnen Luftgespinste|Und suchen viele Künste|Und kommen weiter von dem Ziel.~Gott, lass dein Heil uns schauen,|Auf nichts Vergänglichs trauen,|Nicht Eitelkeit uns freun;|Lass uns einfältig werden|Und vor dir hier auf Erden|Wie Kinder fromm und fröhlich sein.~Wollst endlich sonder Grämen|Aus dieser Welt uns nehmen|Durch einen sanften Tod;|Und wenn du uns genommen,|Lass uns in'n Himmel kommen,|Du unser Herr und unser Gott.~So legt euch denn, ihr Brüder,|In Gottes Namen nieder;|Kalt ist der Abendhauch.|Verschon uns, Gott, mit Strafen|Und lass uns ruhig schlafen.|Und unsern kranken Nachbarn auch!",["F","B","F","C","B","F"]),
"Bunt sind schon die Wälder":("Bunt sind schon die Wälder,|Gelb die Stoppelfelder|Und der Herbst beginnt.|Rote Blätter fallen,|Graue Nebel wallen,|Kühler weht der Wind.~Wie die volle Traube|Aus dem Rebenlaube|Purpurfarbig strahlt!|Am Geländer reifen|Pfirsiche mit Streifen,|Rot und weiß bemalt.~Flinke Träger springen|Und die Mädchen singen,|Alles jubelt froh!|Bunte Bänder schweben|Zwischen hohen Reben|Auf dem Hut von Stroh.~Geige tönt und Flöte|Bei der Abendröte|Und im Mondesglanz;|Junge Winzerinnen|Winken und beginnen|Frohen Erntetanz.",["G","D","G","C","G","D"]),
"Heidenröslein":("Sah ein Knab ein Röslein stehn,|Röslein auf der Heiden,|War so jung und morgenschön,|Lief er schnell, es nah zu sehn,|Sah's mit vielen Freuden.|Röslein, Röslein, Röslein rot,|Röslein auf der Heiden.~Knabe sprach: Ich breche dich,|Röslein auf der Heiden!|Röslein sprach: Ich steche dich,|Dass du ewig denkst an mich,|Und ich will's nicht leiden.|Röslein, Röslein, Röslein rot,|Röslein auf der Heiden.~Und der wilde Knabe brach|'s Röslein auf der Heiden;|Röslein wehrte sich und stach,|Half ihm doch kein Weh und Ach,|Musst es eben leiden.|Röslein, Röslein, Röslein rot,|Röslein auf der Heiden.",["G","D7","G","C","G","D7","G"])
}
for title,(encoded,pattern) in data.items():
 lyrics="\n\n".join("\n".join(stanza.split("|")) for stanza in encoded.split("~"))
 rx=re.compile(r'(Seed\("'+re.escape(title)+r'".*?""")(.*?)(""",listOf\([^)]*\))',re.S)
 ui,n=rx.subn(lambda m:m.group(1)+lyrics+m.group(3),ui,count=1)
 if n!=1: raise SystemExit("Seed nicht eindeutig: "+title)
ui_path.write_text(ui,encoding="utf-8")
cs=cp.read_text(encoding="utf-8")
for title,(_,pattern) in data.items():
 key=re.sub(r"[^a-z0-9 ]"," ",title.lower().replace("ä","a").replace("ö","o").replace("ü","u").replace("ß","s"))
 key=" ".join(key.split())
 rows=re.findall(r'"([A-G](?:#|b)?(?:m|maj7|7|sus4|dim)?|H7|Es|B)"', " ".join(pattern))
 # Every stanza repeats the same source-based chord line pattern.
 lyr=next(v[0] for k,v in data.items() if k==title)
 count=sum(1 for line in lyr.split("|") if line.strip()) # stanza separators are not lines
 block='"'+key+'" to listOf(\n'+",\n".join("            listOf("+", ".join('"'+c+'"' for c in pattern)+")" for _ in range(count//len(pattern)))+"\n        )"
 entry=re.compile(r'("'+re.escape(key)+r'" to listOf\()(.*?)(\n        \))',re.S)
 cs,n=entry.subn(lambda m:block,cs,count=1)
 if n!=1 or count%len(pattern): raise SystemExit("Akkordzeilen passen nicht: "+title)
cp.write_text(cs,encoding="utf-8")
for title,(encoded,pattern) in data.items():
 stanza_lines=[len([x for x in stanza.split("|") if x.strip()]) for stanza in encoded.split("~")]
 if len(set(stanza_lines))!=1 or stanza_lines[0]!=len(pattern): raise SystemExit("Strophen-/Akkordlayout fehlerhaft: "+title)
print("PUBLIC DOMAIN LYRICS 1/3: PASS – 5 Fassungen vervollständigt, Strophen- und Akkordzeilen geprüft.")
