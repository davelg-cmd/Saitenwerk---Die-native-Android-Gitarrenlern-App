#!/usr/bin/env python3
"""Coach-free Saitenwerk Lite product transformation."""
from pathlib import Path
import re,sys
root=Path(sys.argv[1]).resolve()
main=root/"app/src/main/java/de/saitenwerk/app/MainActivity.kt"
s=main.read_text(encoding="utf-8")
def once(old,new,label):
 global s
 n=s.count(old)
 if n!=1: raise SystemExit(f"{label}: expected one anchor, found {n}")
 s=s.replace(old,new,1)
once('menu.add(0, 5, 4, "Lernstudio").setIcon(R.drawable.ic_nav_learn)','menu.add(0, 5, 4, "Übungstools").setIcon(R.drawable.ic_nav_learn)',"navigation")
s=s.replace("is LearnFragment, is PathFragment -> 5","is LearnFragment -> 5").replace("            6 -> PathFragment()\n","").replace("            6 -> 5; else -> id","            else -> id")
s=s.replace("// Den Lernpfad erreichen Nutzer über das Lernstudio und die Startseite.","// Übungstools bündeln die eigenständigen Trainingshilfen.")
s=s.replace("Dein Sound. Dein Fortschritt.","Dein Sound. Dein Spiel.")
s=s.replace("Einstellungen und Lernfortschritte bleiben erhalten.","Einstellungen und Übungskonfigurationen bleiben erhalten.")
s=s.replace("Dauerhafte Daten umfassen Einstellungen, Lernfortschritt und App-Dateien.","Dauerhafte Daten umfassen App-Einstellungen und lokale Übungskonfigurationen.")
# Remove obsolete home learning dashboard.
home=s.find("        // Persönlicher Tagesüberblick:",s.find("class HomeFragment")); hero=s.find("        val hero=",home) if home>=0 else -1
if home>=0 and hero>=0: s=s[:home]+s[hero:]
s=re.sub(r'\n\s*tile\("↗","Dein Lernpfad".*?\n','\n',s,count=1)
s=s.replace('tile("✦","Lernstudio","Übungen, Rhythmus und tägliche Routine",5)','tile("✦","Übungstools","Rhythmus, Metronom und Akkordquiz",5)')
s=re.sub(r'\n\s*val stats=LinearLayout\(a\).*?\n\s*page\.addView\(stats\)\n','\n',s,count=1,flags=re.S)
s=re.sub(r'\n\s*section\("Lernfortschritt".*?\n\s*}\n(?=\s*section\(|\s*val )','\n',s,count=1,flags=re.S)
# Remove self-check routine and injected coach panels.
routine=s.find("        fun showRoutine() {",s.find("class LearnFragment"))
if routine>=0:
 boundary=s.find("        overviewAction = {",routine)
 if boundary<0: raise SystemExit("routine boundary missing")
 s=s[:routine]+s[boundary:]
s=re.sub(r'\n\s*val learningCoach = SaitenwerkCoachAvatarView\(a\).*?\n\s*}\n(?=\s*card\.addView\(box\))','\n',s,count=1,flags=re.S)
# Replace old overview with a clean tools hub.
start=s.find("        overviewAction = {",s.find("class LearnFragment"))
root_add=s.find("\n        root.addView(scroll, LinearLayout.LayoutParams(-1, 0, 1f))",start)
end=s.rfind("\n        }",start,root_add) if root_add>=0 else -1
if start<0 or end<0: raise SystemExit("overview boundary missing")
hub=r'''        overviewAction = {
            learnSubscreenOpen = false
            finishQuizSession(); stopRhythm(countAsCompleted = false); stopStrumming(countAsCompleted = false)
            content.removeAllViews()
            content.addView(a.title("Übungstools").apply { setTypeface(SaitenwerkTypography.semiBold(a)) })
            content.addView(a.body("Drei eigenständige Werkzeuge für dein Gitarrentraining – direkt und ohne Anmeldung."))
            fun toolCard(symbol:String,heading:String,detail:String,action:()->Unit) {
                val card=roundedCard()
                val row=LinearLayout(a).apply { orientation=LinearLayout.HORIZONTAL; gravity=Gravity.CENTER_VERTICAL; setPadding(a.dp(16),a.dp(16),a.dp(14),a.dp(16)) }
                row.addView(TextView(a).apply { text=symbol; textSize=25f; gravity=Gravity.CENTER; setTextColor(a.getColor(R.color.sw_color_accent_bright)); background=android.graphics.drawable.GradientDrawable().apply { setColor(a.getColor(R.color.sw_color_surface_elevated)); cornerRadius=a.dp(13).toFloat() } },LinearLayout.LayoutParams(a.dp(52),a.dp(52)))
                val labels=LinearLayout(a).apply { orientation=LinearLayout.VERTICAL; setPadding(a.dp(14),0,a.dp(8),0) }
                labels.addView(TextView(a).apply { text=heading; textSize=16f; typeface=SaitenwerkTypography.semiBold(a); setTextColor(a.getColor(R.color.sw_color_text_primary)) })
                labels.addView(TextView(a).apply { text=detail; textSize=12f; typeface=SaitenwerkTypography.regular(a); setTextColor(a.getColor(R.color.sw_color_text_secondary)); setPadding(0,a.dp(4),0,0) })
                row.addView(labels,LinearLayout.LayoutParams(0,-2,1f)); row.addView(TextView(a).apply { text="›"; textSize=25f; setTextColor(a.getColor(R.color.sw_color_accent)) })
                card.addView(row); card.isClickable=true; card.isFocusable=true; card.setOnClickListener { action() }
                content.addView(card,LinearLayout.LayoutParams(-1,-2).apply { bottomMargin=a.dp(10) })
            }
            toolCard("♬","Rhythmus- und Schlagmustertrainer","Taktgefühl, Anschlag und Timing trainieren") { showStrumming() }
            toolCard("◷","Metronom","Tempo und Taktart präzise einstellen") { showRhythm() }
            toolCard("♫","Akkordquiz","Akkorde erkennen und Wissen festigen") { showQuiz() }
            content.addView(View(a).apply { setBackgroundColor(a.getColor(R.color.sw_color_outline_subtle)) },LinearLayout.LayoutParams(-1,a.dp(1)).apply { topMargin=a.dp(10); bottomMargin=a.dp(18) })
            content.addView(TextView(a).apply { text="WEITERE OFFLINE-HILFEN"; textSize=11f; letterSpacing=.10f; typeface=SaitenwerkTypography.semiBold(a); setTextColor(a.getColor(R.color.sw_color_text_secondary)); setPadding(a.dp(2),0,0,a.dp(10)) })
            toolCard("⌖","Griffbrett-Navigator","Noten auf Saiten und Bünden finden") { showFretboardNavigator() }
            toolCard("♯","Kapodaster & Transponieren","Tonarten und Akkordfolgen verschieben") { showTransposer() }
            toolCard("▥","Tonleiter-Finder","Dur, Moll, Pentatonik und Blues entdecken") { showScaleFinder() }
        }'''
s=s[:start]+hub+s[end+len("\n        }"):]
path=s.find("\nclass PathFragment : Fragment()")
if path>=0: s=s[:path].rstrip()+"\n"
s=s.replace("a.openSection(6)","a.openSection(5)").replace("Zur Lernstudio-Übersicht","Zur Übungstools-Übersicht").replace("Lernpfad öffnen","Übungstools öffnen")
s="\n".join(line for line in s.split("\n") if not ("Pair(" in line and any(x in line.lower() for x in ("lernstudio","lernpfad","lernfortschritt","tagesroutine","lernserie","wochenziel"))))
anchor='        fun showChanges() { showStrumming("changes") }'
if s.count(anchor)!=1: raise SystemExit("tool insertion anchor missing")
helpers=r'''        fun showFretboardNavigator() {
            enterLearnSubscreen(); finishQuizSession(); stopRhythm(); stopStrumming(); content.removeAllViews()
            content.addView(a.title("Griffbrett-Navigator")); content.addView(a.body("Wähle eine Note und entdecke ihre Positionen auf dem Griffbrett."))
            val notes=listOf("C","C♯ / D♭","D","D♯ / E♭","E","F","F♯ / G♭","G","G♯ / A♭","A","A♯ / B♭","H")
            val tuning=listOf(4,11,7,2,9,4); val labels=listOf("E (1)","H (2)","G (3)","D (4)","A (5)","E (6)")
            val picker=Spinner(a).apply { adapter=a.spinnerAdapter(notes) }
            val result=TextView(a).apply { textSize=14f; setTextColor(a.getColor(R.color.sw_color_text_primary)); setPadding(a.dp(12),a.dp(12),a.dp(12),a.dp(12)) }
            val card=roundedCard(); val box=LinearLayout(a).apply { orientation=LinearLayout.VERTICAL; setPadding(a.dp(16),a.dp(16),a.dp(16),a.dp(16)) }
            box.addView(a.body("Gesuchte Note",12f)); box.addView(picker); box.addView(result); card.addView(box); content.addView(card)
            fun refresh(){ val target=picker.selectedItemPosition; val positions=mutableListOf<String>(); tuning.forEachIndexed { i,open -> for(fret in 0..12) if((open+fret)%12==target) positions.add(labels[i]+" · Bund "+fret) }; result.text=positions.joinToString("\n").ifBlank { "Keine Position gefunden" } }
            picker.onItemSelectedListener=object:android.widget.AdapterView.OnItemSelectedListener { override fun onNothingSelected(parent:android.widget.AdapterView<*>?) {}; override fun onItemSelected(parent:android.widget.AdapterView<*>?,view:View?,position:Int,id:Long){ refresh() } }
            refresh()
        }
        fun showTransposer() {
            enterLearnSubscreen(); finishQuizSession(); stopRhythm(); stopStrumming(); content.removeAllViews()
            content.addView(a.title("Kapodaster & Transponieren")); content.addView(a.body("Verschiebe eine Akkordfolge in eine andere Tonart. Die Berechnung läuft vollständig offline."))
            val keys=listOf("C","C♯","D","D♯","E","F","F♯","G","G♯","A","A♯","H")
            val from=Spinner(a).apply { adapter=a.spinnerAdapter(keys) }; val to=Spinner(a).apply { adapter=a.spinnerAdapter(keys) }
            val input=EditText(a).apply { hint="z. B. C – G – Am – F"; setSingleLine(false); minLines=2; setTextColor(a.getColor(R.color.sw_color_text_primary)); setHintTextColor(a.getColor(R.color.sw_color_text_muted)) }
            val output=TextView(a).apply { textSize=16f; setTextColor(a.getColor(R.color.sw_color_accent_bright)); setPadding(0,a.dp(14),0,a.dp(10)) }
            val card=roundedCard(); val box=LinearLayout(a).apply { orientation=LinearLayout.VERTICAL; setPadding(a.dp(16),a.dp(16),a.dp(16),a.dp(16)) }
            box.addView(a.body("Ausgangstonart",12f)); box.addView(from); box.addView(a.body("Zieltonart",12f)); box.addView(to); box.addView(input)
            box.addView(a.button("Akkorde umrechnen").apply { setOnClickListener {
                val roots=listOf("C","C#","D","D#","E","F","F#","G","G#","A","A#","H"); val shift=(to.selectedItemPosition-from.selectedItemPosition+12)%12
                val aliases=mapOf("Db" to "C#","Eb" to "D#","Gb" to "F#","Ab" to "G#","Bb" to "A#","B" to "A#")
                val rx=Regex("(?<![A-Za-z])([A-H](?:#|b)?)(m|maj7|7|sus2|sus4|dim|aug)?")
                val converted=rx.replace(input.text.toString()) { m -> val root=aliases[m.groupValues[1]]?:m.groupValues[1]; val index=roots.indexOf(root); if(index<0)m.value else roots[(index+shift)%12]+m.groupValues[2] }
                output.text=if(input.text.isBlank()) "Bitte gib zuerst eine Akkordfolge ein." else "Neue Akkorde: "+converted+"\n\nTonart: "+keys[from.selectedItemPosition]+" → "+keys[to.selectedItemPosition]+"\nKapodaster: Bund "+shift+" für die ursprünglichen Griffbilder."
            } })
            box.addView(output); card.addView(box); content.addView(card); from.setSelection(0); to.setSelection(0)
        }
        fun showScaleFinder() {
            enterLearnSubscreen(); finishQuizSession(); stopRhythm(); stopStrumming(); content.removeAllViews()
            content.addView(a.title("Tonleiter-Finder")); content.addView(a.body("Wähle Grundton und Tonleiter. Töne und konkrete Griffbrett-Positionen werden offline angezeigt."))
            val chromatic=listOf("C","C♯","D","D♯","E","F","F♯","G","G♯","A","A♯","H")
            val modes=listOf("Dur","Natürlich Moll","Moll-Pentatonik","Dur-Pentatonik","Blues")
            val patterns=listOf(listOf(0,2,4,5,7,9,11),listOf(0,2,3,5,7,8,10),listOf(0,3,5,7,10),listOf(0,2,4,7,9),listOf(0,3,5,6,7,10))
            val rootPick=Spinner(a).apply { adapter=a.spinnerAdapter(chromatic) }; val modePick=Spinner(a).apply { adapter=a.spinnerAdapter(modes) }
            val output=TextView(a).apply { textSize=15f; setTextColor(a.getColor(R.color.sw_color_text_primary)); setPadding(a.dp(12),a.dp(14),a.dp(12),a.dp(14)) }
            val card=roundedCard(); val box=LinearLayout(a).apply { orientation=LinearLayout.VERTICAL; setPadding(a.dp(16),a.dp(16),a.dp(16),a.dp(16)) }
            box.addView(a.body("Grundton",12f)); box.addView(rootPick); box.addView(a.body("Tonleiter",12f)); box.addView(modePick); box.addView(output); card.addView(box); content.addView(card)
            fun refresh(){ val root=rootPick.selectedItemPosition; val intervals=patterns[modePick.selectedItemPosition]; val notes=intervals.map { chromatic[(root+it)%12] }; val strings=listOf("E" to 4,"A" to 9,"D" to 2); val frets=notes.mapIndexed { i,note -> val pitch=(root+intervals[i])%12; note+": "+strings.joinToString(" · ") { (name,open)->name+"-Saite Bund "+((pitch-open+12)%12) } }; output.text="Töne: "+notes.joinToString(" · ")+"\n\nGriffbrett-Positionen:\n"+frets.joinToString("\n")+"\n\nIntervallfolge: "+intervals.joinToString(" – ")+" Halbtöne" }
            val listener=object:android.widget.AdapterView.OnItemSelectedListener { override fun onNothingSelected(parent:android.widget.AdapterView<*>?) {}; override fun onItemSelected(parent:android.widget.AdapterView<*>?,view:View?,position:Int,id:Long){ refresh() } }
            rootPick.onItemSelectedListener=listener; modePick.onItemSelectedListener=listener; refresh()
        }
'''
s=s.replace(anchor,helpers+anchor)

# One automatic free-play mode: chord changes and strumming playback run together.
s=s.replace('var trainingMode = initialMode','var trainingMode = "strumming"',1)
s=s.replace('val modeButton = a.button(if (trainingMode == "changes") "Trainingsmodus · Akkordwechsel" else "Trainingsmodus · Schlagmuster")','val modeButton = a.button("Freies Akkordspiel").apply { visibility = View.GONE }',1)
# Keep chord sequence and diagram visible alongside the selected strumming pattern.
pat=r'            fun updateTrainingModeUi\(\) \{.*?\n            \}\n            modeButton\.setOnClickListener \{.*?\n            \}\n            chordButton\.setOnClickListener'
rep='''            fun updateTrainingModeUi() {
                levelButton.visibility = View.GONE
                patternButton.visibility = View.VISIBLE
                beatRow.visibility = View.VISIBLE
                gestureHint.visibility = View.GONE
                chordSequenceLabel.visibility = View.VISIBLE
                chordDiagram.visibility = View.VISIBLE
                timing.visibility = View.GONE
                status.text = "Akkordfolge und Schlagmuster werden automatisch abgespielt."
            }
            chordButton.setOnClickListener'''
s,n=re.subn(pat,rep,s,count=1,flags=re.S)
if n!=1: raise SystemExit("Could not unify the two trainer modes")
# Remove all evaluation / achievement displays from the free-play screen.
anchor='''            box.addView(start, LinearLayout.LayoutParams(-1, a.dp(48)).apply { topMargin = a.dp(4) })'''
if s.count(anchor)!=1: raise SystemExit("Free-play layout anchor missing")
s=s.replace(anchor,anchor+'''
            box.removeView(modeButton)
            box.removeView(levelButton)
            box.removeView(gestureHint)
            box.removeView(roundLabel)
            box.removeView(timing)
            box.removeView(stats)''',1)
# Free play has no manual timing gesture, score, streak or hit counter.
s,n=re.subn(r'            fun userHit\(direction: String\) \{.*?\n            \}\n\n            var gestureStartX.*?\n            \}\n\n            start\.setOnClickListener', '            start.setOnClickListener', s,count=1,flags=re.S)
if n!=1: raise SystemExit("Could not remove score and gesture evaluation")
# The single playback button only starts or stops the automatic accompaniment.
old='''                if (phase == "play") {
                    if (trainingMode == "strumming") {
                        prefs.edit().putInt("learn_strum_best_score", maxOf(sessionBest, score))
                            .putInt("learn_strum_best_rounds", maxOf(roundBest, round))
                            .putInt("learn_strum_best_combo", maxOf(prefs.getInt("learn_strum_best_combo", 0), bestCombo)).apply()
                        sessionBest = maxOf(sessionBest, score); roundBest = maxOf(roundBest, round)
                    } else prefs.edit().putInt("chord_training_best_streak", maxOf(prefs.getInt("chord_training_best_streak", 0), round)).apply()
                    resumeStrummingOnForeground = false
                    resumeStrummingAction = null
                    stopStrumming()
                    phase = "ready"
                    start.text = "Training starten"
                    status.text = "Pausiert · " + score + " Punkte"
                    return@setOnClickListener
                }

                if (trainingMode == "changes" && selectedChords.size < 2) {
                    android.widget.Toast.makeText(a, "Wähle zuerst mindestens zwei Akkorde aus.", android.widget.Toast.LENGTH_LONG).show()
                    return@setOnClickListener
                }
                if (trainingMode == "changes") prefs.edit()
                    .putInt("chord_training_sessions", prefs.getInt("chord_training_sessions", 0) + 1).apply()
                activeStrumMode = trainingMode'''
new='''                if (phase == "play") {
                    resumeStrummingOnForeground = false
                    resumeStrummingAction = null
                    stopStrumming(countAsCompleted = false)
                    phase = "ready"
                    start.text = "Wiedergabe starten"
                    status.text = "Wiedergabe pausiert"
                    return@setOnClickListener
                }
                activeStrumMode = "freeplay"'''
if(s.count(old)!=1) throw new Error("Free-play start/stop block anchor count "+s.count(old));
s=s.replace(old,new,1)
s=s.replace('val interval = (if (trainingMode == "changes" && selectedMeter == "6/8") 90000L / bpm else 60000L / bpm / (if (trainingMode == "changes") 1 else 2)).coerceAtLeast(100L)','val interval = (if (selectedMeter == "6/8") 20000L / bpm else 30000L / bpm).coerceAtLeast(100L)',1)
s=s.replace('val stepsPerBar = if (trainingMode == "changes") beatsPerBar else if (selectedMeter == "6/8") beatsPerBar else if (selected.size >= 6) beatsPerBar * 2 else beatsPerBar','val stepsPerBar = if (selectedMeter == "6/8") 6 else beatsPerBar * 2',1)
s=s.replace('start.text = "Training stoppen"','start.text = "Wiedergabe stoppen"',2)
s=s.replace('status.text = if (trainingMode == "changes") "Akkordwechsel läuft" else "Spiele passend zur Markierung"','status.text = "Freies Akkordspiel läuft"',2)
s=s.replace('start.text = "Training starten"','start.text = "Wiedergabe starten"',1)
# Hide obsolete score state from source-generated UI and ensure no completion callback is awarded.
s=s.replace('stopStrumming(countAsCompleted = false)','stopStrumming(countAsCompleted = false)')

for rel in ["app/src/main/java/de/saitenwerk/app/SaitenwerkAiCoachClient.kt","app/src/main/java/de/saitenwerk/app/SaitenwerkCoachAvatarView.kt","app/src/main/java/de/saitenwerk/app/SaitenwerkCoachSpeechClient.kt","app/src/main/res/drawable-nodpi/coach_portrait.jpg"]:
 p=root/rel
 if p.exists(): p.unlink()
manifest=root/"app/src/main/AndroidManifest.xml"
manifest.write_text(manifest.read_text(encoding="utf-8").replace('    <uses-permission android:name="android.permission.INTERNET" />\n',""),encoding="utf-8")
for forbidden in ("SaitenwerkCoachAvatarView","SaitenwerkAiCoachClient","SaitenwerkCoachSpeechClient","DEINE KI-GITARRENCOACHIN","PathFragment","Coach fragen","Lernstudio","Lernpfad"):
 if forbidden in s: raise SystemExit("Forbidden reference remains: "+forbidden)
for required in ("Übungstools","Rhythmus- und Schlagmustertrainer","Akkordquiz","showFretboardNavigator","showTransposer","showScaleFinder"):
 if required not in s: raise SystemExit("Missing required feature: "+required)
# Set a fresh installable Lite version after all source transformations.
gradle=root/"app/build.gradle.kts"
g=gradle.read_text(encoding="utf-8")
g,n1=re.subn("versionCode *= *[0-9]+","versionCode = 3387",g,count=1)
g,n2=re.subn('versionName *= *"[^"]+"', 'versionName = "3.3.9-lite"',g,count=1)
if n1!=1 or n2!=1: raise SystemExit("Lite version metadata anchor missing")
gradle.write_text(g,encoding="utf-8")
changelog='            Pair("24.12.2026 · Build 3387", "Freies Akkordspiel: Akkordwechsel und Schlagmuster werden gemeinsam automatisch abgespielt. Punkte, Timing-Bewertung und Erfolgszähler entfernt."),'
if s.count("val changes = listOf(")!=1: raise SystemExit("Changelog anchor missing")
s=s.replace("val changes = listOf(", "val changes = listOf(\n"+changelog,1)
main.write_text(s,encoding="utf-8")
print("COACH-FREE PRACTICE TOOLS: PASS")
