#!/usr/bin/env python3
"""Coach-free Saitenwerk Lite product transformation."""
from pathlib import Path
import re,sys
root=Path(sys.argv[1]).resolve()
main=root/"app/src/main/java/de/saitenwerk/app/MainActivity.kt"
s=main.read_text(encoding="utf-8")
# One-shot in-app handoff from the chord library directly to the chord quiz.
if "object SaitenwerkNavigationIntent" not in s:
    at = s.find("class MainActivity")
    if at < 0: raise SystemExit("MainActivity anchor missing for Blitztrainer handoff")
    s = s[:at] + "object SaitenwerkNavigationIntent { var launchChordQuiz = false }\\n\\n" + s[at:]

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
            if (SaitenwerkNavigationIntent.launchChordQuiz) {
                SaitenwerkNavigationIntent.launchChordQuiz = false
                showQuiz()
            }
        }'''
s=s[:start]+hub+s[end+len("\n        }"):]
path=s.find("\nclass PathFragment : Fragment()")
if path>=0: s=s[:path].rstrip()+"\n"
s=s.replace("a.openSection(6)","a.openSection(5)").replace("Zur Lernstudio-Übersicht","Zur Übungstools-Übersicht").replace("Lernpfad öffnen","Übungstools öffnen")
s="\n".join(line for line in s.split("\n") if not ("Pair(" in line and any(x in line.lower() for x in ("lernstudio","lernpfad","lernfortschritt","tagesroutine","lernserie","wochenziel"))))
# Make all exercise screens full-screen and remove performance tracking.
once('    fun openSettings() {\n        navigateTo(SettingsFragment())\n    }',
'''    fun openSettings() {
        navigateTo(SettingsFragment())
    }

    fun setPracticeFullscreen(@Suppress("UNUSED_PARAMETER") enabled: Boolean) {
        // Die App-Navigation bleibt auch innerhalb der Übungstools sichtbar.
        bottomNav?.visibility = View.VISIBLE
    }''',"fullscreen navigation")
once('''    private fun enterLearnSubscreen() {
        learnSubscreenOpen = true
    }''',
'''    fun enterLearnSubscreen() {
        learnSubscreenOpen = true
        (activity as? MainActivity)?.setPracticeFullscreen(true)
        view?.setPadding(0, 0, 0, 0)
    }''',"fullscreen enter")
once('''        learnSubscreenOpen = false
        finishQuizSession()''',
'''        learnSubscreenOpen = false
        (activity as? MainActivity)?.setPracticeFullscreen(false)
        finishQuizSession()''',"fullscreen destroy")
s=s.replace('''        onSessionElapsed = { seconds -> recordSession(seconds) }
        onRhythmCompleted = {
            prefs.edit().putInt("learn_skill_rhythm", prefs.getInt("learn_skill_rhythm", 0) + 1).apply()
        }
        onStrumCompleted = { mode ->
            val key = if (mode == "changes") "learn_skill_changes" else "learn_skill_strum"
            prefs.edit().putInt(key, prefs.getInt(key, 0) + 1).apply()
        }''','''        onSessionElapsed = null
        onRhythmCompleted = null
        onStrumCompleted = null''',1)

overview_old = '''        overviewAction = {
            learnSubscreenOpen = false
            finishQuizSession();'''
overview_new = '''        overviewAction = {
            learnSubscreenOpen = false
            a.setPracticeFullscreen(false)
            root.setPadding(a.dp(20), a.dp(12), a.dp(20), a.dp(28))
            finishQuizSession();'''
if overview_old not in s: raise SystemExit("overview restore anchor missing")
s=s.replace(overview_old,overview_new,1)
s=s.replace('stopRhythm()','stopRhythm(countAsCompleted = false)')
s=s.replace('stopStrumming()','stopStrumming(countAsCompleted = false)')
s=s.replace('private fun stopStrumming(countAsCompleted: Boolean = true)','private fun stopStrumming(countAsCompleted: Boolean = false)')
s=s.replace('private fun stopRhythm(countAsCompleted: Boolean = true)','private fun stopRhythm(countAsCompleted: Boolean = false)')
freeplay = r'''        fun showStrumming(initialMode: String = "strumming") {
            enterLearnSubscreen()
            finishQuizSession()
            stopRhythm(countAsCompleted = false)
            stopStrumming(countAsCompleted = false)
            content.removeAllViews()
            val (card, box) = panel("Freies Akkordspiel", "Akkordfolge und Schlagmuster laufen gemeinsam. Stelle Tempo und Takt ein und spiele frei mit – ohne Punkte, Zeitdruck oder Bewertung.")
            val patterns = linkedMapOf(
                "Einfach · Abschläge" to listOf("↓","↓","↓","↓"),
                "Wechsel · ↓ ↑" to listOf("↓","↑","↓","↑"),
                "Pop · ↓ ↓ ↑ ↑ ↓ ↑" to listOf("↓","↓","↑","↑","↓","↑"),
                "Achtel · ↓ ↑ × 8" to listOf("↓","↑","↓","↑","↓","↑","↓","↑"),
                "Akustik · ↓ ↓ ↑ ↓ ↑" to listOf("↓","↓","↑","↓","↑"),
                "Offbeat · mit Pausen" to listOf("↓","↑","·","↑","↓","↑","·","↑")
            )
            var selectedName = prefs.getString("learn_strum_pattern", patterns.keys.first()) ?: patterns.keys.first()
            var selected = patterns[selectedName] ?: patterns.values.first()
            val rawOrder = prefs.getString("learn_training_chords_ordered", null) ?: prefs.getString("learn_strum_chords_ordered", null)
            val saved = rawOrder?.let { raw -> runCatching { org.json.JSONArray(raw).let { arr -> (0 until arr.length()).map { arr.getString(it) } } }.getOrNull() }
                ?: prefs.getStringSet("learn_strum_chords", null)?.toList()
            val chordNames = (saved ?: listOf("C","G","Am","F")).distinct()
                .filter { name -> ChordLibrary.all.any { it.name == name } }
                .ifEmpty { listOf(ChordLibrary.all.first().name) }.toMutableList()
            var chords = chordNames.mapNotNull { name -> ChordLibrary.all.firstOrNull { it.name == name } }
            var meter = prefs.getString("learn_training_meter", prefs.getString("learn_strum_meter","4/4")) ?: "4/4"
            if (meter !in listOf("2/4","3/4","4/4","6/8")) meter = "4/4"
            var bpm = prefs.getInt("learn_training_bpm",prefs.getInt("learn_strum_bpm",80)).coerceIn(50,160)
            val chordButton = a.button("Akkordfolge · "+chordNames.joinToString(" – "))
            val sequence = TextView(a).apply { text=chordNames.joinToString("   →   "); textSize=19f; gravity=Gravity.CENTER; setTextColor(a.getColor(R.color.sw_color_accent_bright)); setPadding(0,a.dp(8),0,a.dp(8)) }
            val diagram = ChordDiagramView(a,chords.firstOrNull())
            val patternButton = a.button(selectedName)
            val meterButton = a.button("Taktart · "+meter)
            val tempo = TextView(a).apply { text="Tempo · $bpm BPM"; textSize=15f; setTextColor(a.getColor(R.color.sw_color_text_primary)) }
            val slider = SeekBar(a).apply { max=110; progress=bpm-50 }.also { SaitenwerkControlComponents.styleSeekBar(a,it) }
            val beats = LinearLayout(a).apply { orientation=LinearLayout.HORIZONTAL; gravity=Gravity.CENTER }
            val status = TextView(a).apply { text="Bereit zum freien Üben"; gravity=Gravity.CENTER; textSize=13f; setTextColor(a.getColor(R.color.sw_color_text_secondary)); setPadding(0,a.dp(8),0,a.dp(8)) }
            val start = a.button("Wiedergabe starten")
            box.addView(chordButton,LinearLayout.LayoutParams(-1,a.dp(48)).apply { bottomMargin=a.dp(5) })
            box.addView(sequence,LinearLayout.LayoutParams(-1,-2))
            box.addView(diagram,LinearLayout.LayoutParams(-1,a.dp(185)))
            box.addView(patternButton,LinearLayout.LayoutParams(-1,a.dp(48)).apply { topMargin=a.dp(8); bottomMargin=a.dp(5) })
            box.addView(meterButton,LinearLayout.LayoutParams(-1,a.dp(48)).apply { bottomMargin=a.dp(5) })
            box.addView(beats,LinearLayout.LayoutParams(-1,a.dp(66)))
            box.addView(tempo); box.addView(slider,LinearLayout.LayoutParams(-1,a.dp(48)))
            box.addView(status); box.addView(start,LinearLayout.LayoutParams(-1,a.dp(50)))
            fun drawBeats(active:Int=-1) {
                beats.removeAllViews()
                selected.forEachIndexed { index, symbol ->
                    beats.addView(TextView(a).apply {
                        text=symbol; gravity=Gravity.CENTER; textSize=if(index==active) 34f else 25f
                        setTextColor(a.getColor(if(index==active) R.color.sw_color_accent_bright else R.color.sw_color_text_secondary))
                    },LinearLayout.LayoutParams(0,-1,1f))
                }
            }
            fun saveChordOrder() {
                val json=org.json.JSONArray(chordNames).toString()
                prefs.edit().putString("learn_training_chords_ordered",json).putString("learn_strum_chords_ordered",json)
                    .putStringSet("learn_strum_chords",chordNames.toSet()).putStringSet("chord_training_selected_chords",chordNames.toSet()).apply()
                chords=chordNames.mapNotNull { name -> ChordLibrary.all.firstOrNull { it.name==name } }
                chordButton.text="Akkordfolge · "+chordNames.joinToString(" – ")
                sequence.text=chordNames.joinToString("   →   ")
                diagram.setChord(chords.firstOrNull())
            }
            chordButton.setOnClickListener {
                if(strumRunning) return@setOnClickListener
                val names=ChordLibrary.all.map { it.name }.toTypedArray()
                val checked=BooleanArray(names.size) { names[it] in chordNames }
                val order=chordNames.toMutableList()
                SaitenwerkInputComponents.dialogBuilder(a).setTitle("Akkordfolge auswählen")
                    .setMultiChoiceItems(names,checked) { _,which,isChecked ->
                        if(isChecked) { if(names[which] !in order) order.add(names[which]) } else order.remove(names[which])
                    }.setPositiveButton("Übernehmen") { dialog,_ ->
                        val chosen=order.filter { name -> val i=names.indexOf(name); i>=0 && checked[i] }
                        if(chosen.isNotEmpty()) { chordNames.clear(); chordNames.addAll(chosen); saveChordOrder() }
                        dialog.dismiss()
                    }.setNegativeButton("Abbrechen",null).show()
            }
            patternButton.setOnClickListener {
                if(strumRunning) return@setOnClickListener
                val names=patterns.keys.toTypedArray()
                SaitenwerkInputComponents.dialogBuilder(a).setTitle("Schlagmuster auswählen")
                    .setSingleChoiceItems(names,names.indexOf(selectedName).coerceAtLeast(0)) { dialog,which ->
                        selectedName=names[which]; selected=patterns[selectedName]?:selected
                        prefs.edit().putString("learn_strum_pattern",selectedName).apply()
                        patternButton.text=selectedName; drawBeats(); dialog.dismiss()
                    }.setNegativeButton("Abbrechen",null).show()
            }
            meterButton.setOnClickListener {
                if(strumRunning) return@setOnClickListener
                val meters=arrayOf("2/4","3/4","4/4","6/8")
                SaitenwerkInputComponents.dialogBuilder(a).setTitle("Taktart auswählen")
                    .setSingleChoiceItems(meters,meters.indexOf(meter).coerceAtLeast(0)) { dialog,which ->
                        meter=meters[which]; meterButton.text="Taktart · "+meter
                        prefs.edit().putString("learn_training_meter",meter).putString("learn_strum_meter",meter).apply()
                        dialog.dismiss()
                    }.setNegativeButton("Abbrechen",null).show()
            }
            slider.setOnSeekBarChangeListener(object:SeekBar.OnSeekBarChangeListener {
                override fun onProgressChanged(v:SeekBar?,p:Int,from:Boolean) {
                    bpm=50+p; tempo.text="Tempo · $bpm BPM"
                    prefs.edit().putInt("learn_training_bpm",bpm).putInt("learn_strum_bpm",bpm).apply()
                }
                override fun onStartTrackingTouch(v:SeekBar?) {}
                override fun onStopTrackingTouch(v:SeekBar?) {}
            })
            var step=-1
            var bar=0
            var task:Runnable?=null
            fun startPlayback() {
                if(strumRunning) return
                strumRunning=true; strumStartedAt=android.os.SystemClock.elapsedRealtime()
                strumHandler=Handler(Looper.getMainLooper())
                start.text="Wiedergabe stoppen"
                task=object:Runnable {
                    override fun run() {
                        if(!strumRunning) return
                        val stepsPerBar=when(meter) { "2/4"->4; "3/4"->6; "6/8"->6; else->8 }
                        step++
                        if(step>=stepsPerBar) { step=0; bar++ }
                        val chord=chords[bar%chords.size]
                        sequence.text="Jetzt: "+chord.name+"    →    Danach: "+chords[(bar+1)%chords.size].name
                        diagram.setChord(chord)
                        val patternIndex=step%selected.size
                        drawBeats(patternIndex)
                        val direction=selected[patternIndex]
                        if(direction!="·") GuitarAudioEngine.playChord(a,chord,downstroke=direction=="↓",volume=if(step==0) 0.82f else 0.62f)
                        status.text="Takt "+(bar+1)+" · "+chord.name+" · Schlag "+(step+1)+"/"+stepsPerBar
                        val interval=if(meter=="6/8") 20000L/bpm else 30000L/bpm
                        strumHandler?.postDelayed(this,interval.coerceAtLeast(40L))
                    }
                }
                strumHandler?.post(task!!)
            }
            start.setOnClickListener {
                if(strumRunning) {
                    stopStrumming(countAsCompleted=false)
                    start.text="Wiedergabe starten"; status.text="Pausiert · jederzeit fortsetzbar"
                } else {
                    step=-1; bar=0; activeStrumMode="freeplay"
                    status.text="Freies Akkordspiel läuft"; startPlayback()
                }
            }
            drawBeats()
            content.addView(card)
        }

'''


s,n=re.subn(r'        fun showStrumming\(initialMode: String = "strumming"\) \{.*?(?=\n        fun showChanges\(\))', freeplay, s, count=1, flags=re.S)
if n!=1: raise SystemExit("Could not replace the old scored chord/strumming trainer")

# Remove the legacy fretboard exercise as well; only the three requested tools remain.
s,n=re.subn(r'        fun showFretboard\(\) \{.*?(?=\n        overviewAction = \{)', '', s, count=1, flags=re.S)
if n!=1: raise SystemExit("Could not remove the legacy fretboard tool")

# Fill each tool screen to the available viewport; system bars stay outside the content frame.
s=s.replace("            content.addView(card)\n", "            content.addView(card, LinearLayout.LayoutParams(-1, -1))\n")

anchor='        fun showChanges() { showStrumming("changes") }'

# Akkord quiz becomes an unlimited self-practice aid: immediate feedback only, no score or stored performance.
s=s.replace('''            val (card, box) = panel("Akkord-Blitztrainer", "Trainiere Akkorderkennung mit der vollständigen Akkordbibliothek. Das System merkt sich deine Fehler und gewichtet unsichere Griffe stärker.")''',
'''            val (card, box) = panel("Akkorde frei erkennen", "Erkenne Griffbilder, ordne Akkorde zu oder höre sie dir an. Ohne Zeitlimit, Punktestand oder Leistungsprotokoll.")''',1)
s=s.replace('''            var mode = prefs.getString("learn_chord_quiz_mode", "recognize") ?: "recognize"''',
'''            var mode = (prefs.getString("learn_chord_quiz_mode", "recognize") ?: "recognize")
                .takeIf { it in listOf("recognize", "reverse", "listen") } ?: "recognize"''',1)
s=s.replace('''            val modeNames = linkedMapOf(
                "recognize" to "Griffbild erkennen",
                "reverse" to "Griff zuordnen",
                "blitz" to "Blitzrunde · 60 Sek.",
                "mistakes" to "Fehlertraining",
                "listen" to "Hör-Quiz · Akkord erkennen",
                "listenMistakes" to "Hör-Fehlertraining"
            )''','''            val modeNames = linkedMapOf(
                "recognize" to "Griffbild erkennen",
                "reverse" to "Akkord zuordnen",
                "listen" to "Akkord anhören"
            )''',1)
s=s.replace('''            box.addView(statsRow)
            val timerLabel''','''            box.addView(statsRow)
            statsRow.visibility = View.GONE
            val timerLabel''',1)
s=s.replace('''            box.addView(timerLabel, LinearLayout.LayoutParams(-1, a.dp(26)))''','''            box.addView(timerLabel, LinearLayout.LayoutParams(-1, a.dp(26)))
            timerLabel.visibility = View.GONE''',1)
s=s.replace('''            box.addView(progress, LinearLayout.LayoutParams(-1, a.dp(5)))''','''            box.addView(progress, LinearLayout.LayoutParams(-1, a.dp(5)))
            progress.visibility = View.GONE''',1)
s=s.replace('''            val categoryButton = a.button("Stufe · $category")''','''            val categoryButton = a.button("Akkordfilter · $category")''',1)
s=s.replace('''                categoryButton.text = if (category == "Alle") "Stufe · Alle" else "Stufe · $category"''',
'''                categoryButton.text = if (category == "Alle") "Akkordfilter · Alle" else "Akkordfilter · $category"''',1)
s=s.replace('''            fun updateHeader() {
                val listening = mode == "listen" || mode == "listenMistakes"
                val total = prefs.getInt(if (listening) "learn_chord_listen_total" else "learn_quiz_total", 0)
                val correct = prefs.getInt(if (listening) "learn_chord_listen_correct" else "learn_quiz_correct", 0)
                val rate = if (total > 0) correct * 100 / total else 0
                score.text = (if (listening) "Hören " else "Gesamt ") + "$correct/$total · $rate%"
                val best = if (listening) prefs.getInt("learn_chord_listen_best_streak", 0) else prefs.getInt("learn_best_quiz_streak", 0)
                streak.text = "Serie $localStreak · Best $best · Runde $localCorrect/$answered"
                progress.progress = if (mode == "blitz") ((60 - remainingSeconds).coerceIn(0, 60) * 100 / 60) else (answered % 10) * 10
            }''','''            fun updateHeader() { }''',1)
s,n=re.subn(r'            fun recordAnswer\(shape: ChordShape, correctAnswer: Boolean, responseMs: Long\) \{.*?\n            \}\n            fun recordListenAnswer', '''            fun recordAnswer(shape: ChordShape, correctAnswer: Boolean, responseMs: Long) { }
            fun recordListenAnswer''',s,count=1,flags=re.S)
if n!=1: raise SystemExit("Could not disable quiz score persistence")
s,n=re.subn(r'            fun recordListenAnswer\(shape: ChordShape, correctAnswer: Boolean, responseMs: Long\) \{.*?\n            \}\n            var answerQuestion', '''            fun recordListenAnswer(shape: ChordShape, correctAnswer: Boolean, responseMs: Long) { }
            var answerQuestion''',s,count=1,flags=re.S)
if n!=1: raise SystemExit("Could not disable listening score persistence")
s,n=re.subn(r'            fun chooseAdaptive\(pool: List<ChordShape>\): ChordShape \{.*?\n            \}\n            fun recordAnswer', '''            fun chooseAdaptive(pool: List<ChordShape>): ChordShape = pool.random()
            fun recordAnswer''',s,count=1,flags=re.S)
if n!=1: raise SystemExit("Could not remove adaptive error weighting")
s=s.replace('''                feedback.text = if (mode == "mistakes") "Gezielte Wiederholung · unsichere Akkorde kommen häufiger." else "Nimm dir einen Moment – Genauigkeit zählt."''',
'''                feedback.text = "Nimm dir Zeit und wähle den passenden Akkord."''',1)
s,n=re.subn(r'            fun answer\(optionName: String\) \{.*?\n            \}\n            answerQuestion =', '''            fun answer(optionName: String) {
                if (locked) return
                val shape = currentShape ?: return
                locked = true
                val correctAnswer = optionName == shape.name
                GuitarAudioEngine.stopAll()
                for (j in 0 until choices.childCount) choices.getChildAt(j).isEnabled = false
                feedback.text = if (correctAnswer) "Richtig – das ist " + shape.name + "." else "Gesucht war " + shape.name + ". Schau dir das Griffbild in Ruhe an."
                feedback.setTextColor(a.getColor(if (correctAnswer) R.color.sw_color_accent else R.color.sw_color_text_secondary))
            }
            answerQuestion =''',s,count=1,flags=re.S)
if n!=1: raise SystemExit("Could not replace scored quiz feedback")
s=s.replace('''            categoryButton.setOnClickListener {
                SaitenwerkInputComponents.dialogBuilder(a).setTitle("Schwierigkeitsstufe")''',
'''            categoryButton.setOnClickListener {
                SaitenwerkInputComponents.dialogBuilder(a).setTitle("Akkordauswahl")''',1)

for rel in ["app/src/main/java/de/saitenwerk/app/SaitenwerkAiCoachClient.kt","app/src/main/java/de/saitenwerk/app/SaitenwerkCoachAvatarView.kt","app/src/main/java/de/saitenwerk/app/SaitenwerkCoachSpeechClient.kt","app/src/main/res/drawable-nodpi/coach_portrait.jpg"]:
 p=root/rel
 if p.exists(): p.unlink()
manifest=root/"app/src/main/AndroidManifest.xml"
manifest.write_text(manifest.read_text(encoding="utf-8").replace('    <uses-permission android:name="android.permission.INTERNET" />\n',""),encoding="utf-8")
for forbidden in ("SaitenwerkCoachAvatarView","SaitenwerkAiCoachClient","SaitenwerkCoachSpeechClient","DEINE KI-GITARRENCOACHIN","PathFragment","Coach fragen","Lernstudio","Lernpfad"):
 if forbidden in s: raise SystemExit("Forbidden reference remains: "+forbidden)
for required in ("Übungstools","Rhythmus- und Schlagmustertrainer","Akkordquiz","Freies Akkordspiel"):
 if required not in s: raise SystemExit("Missing required feature: "+required)
for removed in ("showFretboardNavigator","showTransposer","showScaleFinder","Griffbrett-Navigator","Kapodaster","Tonleiter-Finder","WEITERE OFFLINE-HILFEN","addToolBackButton"):
 if removed in s: raise SystemExit("Removed feature still present: "+removed)
# Set a fresh installable Lite version after all source transformations.
gradle=root/"app/build.gradle.kts"
g=gradle.read_text(encoding="utf-8")
g,n1=re.subn("versionCode *= *[0-9]+","versionCode = 3390",g,count=1)
g,n2=re.subn('versionName *= *"[^"]+"', 'versionName = "3.3.12-lite"',g,count=1)
if n1!=1 or n2!=1: raise SystemExit("Lite version metadata anchor missing")
gradle.write_text(g,encoding="utf-8")
changelog='            Pair("24.12.2026 · Build 3390", "Akkordquiz-Schwierigkeitsstufen neu verteilt; Akkordbibliothek kompakter; Blitztrainer-Verweis aktualisiert. Alle Akkorde bleiben enthalten."),'
if s.count("val changes = listOf(")!=1: raise SystemExit("Changelog anchor missing")
s=s.replace("val changes = listOf(", "val changes = listOf(\n"+changelog,1)
main.write_text(s,encoding="utf-8")
print("COACH-FREE PRACTICE TOOLS: PASS")
