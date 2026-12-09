#!/usr/bin/env python3
from pathlib import Path
import os,re

root=Path(os.environ["PROJECT_DIR"])
songbook=root/"app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
generator=root/"app/src/main/java/de/saitenwerk/app/SongbookMelodyGenerator.kt"
s=songbook.read_text(encoding="utf-8")

kotlin = r'''package de.saitenwerk.app

import kotlin.math.abs

data class SongbookMelodyNote(val stringIndex:Int,val fret:Int,val startBeat:Double,val durationBeats:Double,val midi:Int)

object SongbookMelodyGenerator {
    private val openMidi=intArrayOf(40,45,50,55,59,64)
    private fun root(chord:String):Int? {
        val m=Regex("^([A-H])([#b]?)(.*)$").find(chord.trim()) ?: return null
        val base=when(m.groupValues[1].uppercase()) {
            "C"->0;"D"->2;"E"->4;"F"->5;"G"->7;"A"->9;"B","H"->11;else->return null
        }
        return (base+(if(m.groupValues[2]=="#") 1 else if(m.groupValues[2]=="b") -1 else 0)+12)%12
    }
    private fun tones(chord:String):IntArray {
        val suffix=chord.dropWhile { it.uppercaseChar() in "ABCDEFGH#b" }.lowercase()
        return when {
            suffix.startsWith("dim")->intArrayOf(0,3,6)
            suffix.startsWith("sus4")->intArrayOf(0,5,7)
            suffix.startsWith("sus2")->intArrayOf(0,2,7)
            suffix.startsWith("m")->intArrayOf(0,3,7)
            else->intArrayOf(0,4,7)
        }
    }
    private fun position(midi:Int):Pair<Int,Int> {
        var result=0 to 0;var cost=Int.MAX_VALUE
        openMidi.forEachIndexed { string,open ->
            val fret=midi-open
            if(fret in 0..15) {
                val c=abs(fret-5)*2+abs(string-3)
                if(c<cost){cost=c;result=string to fret}
            }
        }
        return result
    }
    fun generate(chords:List<String>,lyrics:String,seed:Long):List<SongbookMelodyNote> {
        val progression=chords.mapNotNull { c->root(c)?.let { Triple(c,it,tones(c)) } }
        if(progression.isEmpty()) return emptyList()
        val random=java.util.Random(seed xor lyrics.hashCode().toLong())
        val result=mutableListOf<SongbookMelodyNote>()
        val lines=lyrics.lines().count{it.isNotBlank()}.coerceIn(8,32)
        repeat(lines) { bar ->
            val chord=progression[bar%progression.size]
            val scale=if(chord.first.contains("m",true)) intArrayOf(0,2,3,5,7,8,10) else intArrayOf(0,2,4,5,7,9,11)
            repeat(4) { beat ->
                val interval=if(beat%2==0) chord.third[(bar+beat)%chord.third.size] else scale[(bar+beat+random.nextInt(2))%scale.size]
                val midi=(60+chord.second+interval+(if(beat==3 && bar%2==1) 12 else 0)).coerceIn(55,79)
                val pos=position(midi)
                result+=SongbookMelodyNote(pos.first,pos.second,bar*4.0+beat,0.82,midi)
            }
        }
        return result
    }
    fun tab(notes:List<SongbookMelodyNote>):String {
        if(notes.isEmpty()) return "Keine Akkorde für eine Melodie erkannt."
        return (5 downTo 0).joinToString("\n") { string ->
            val label=listOf("e","B","G","D","A","E")[5-string]
            label+"|"+notes.joinToString("|") { n->if(n.stringIndex==string) n.fret.toString().padStart(2,'-') else "--" }+"|"
        }
    }
}
'''
generator.write_text(kotlin,encoding="utf-8")

if "import android.os.Handler" not in s:
    s=s.replace("import android.os.Bundle","import android.os.Bundle\nimport android.os.Handler\nimport android.os.Looper",1)
cls="class SongbookFragment : Fragment()"
if cls not in s: raise SystemExit("SongbookFragment fehlt.")
if "private val melodyHandler" not in s:
    opening=s.find("{",s.find(cls))
    if opening<0: raise SystemExit("SongbookFragment-Klassenöffnung fehlt.")
    s=s[:opening+1]+"""
    private val melodyHandler=Handler(Looper.getMainLooper())
    private var melodyToken=0
"""+s[opening+1:]

show=s.find("private fun showSong(song: SongbookSong)")
if show<0: raise SystemExit("showSong fehlt.")
if "showGeneratedMelody(song)" not in s[show:]:
    m=re.search(r'(?m)^\s*addText\(song\.artist[^\n]*\)',s[show:])
    if not m: raise SystemExit("Song-Kopfzeile nicht gefunden.")
    at=show+m.end()
    s=s[:at]+"\n        showGeneratedMelody(song)"+s[at:]

if "private fun showGeneratedMelody(song: SongbookSong)" not in s:
    method=r'''
    private fun showGeneratedMelody(song:SongbookSong) {
        val prefs=requireContext().getSharedPreferences("songbook_melodies_v1",Context.MODE_PRIVATE)
        val key="melody_"+song.id
        fun read():List<SongbookMelodyNote> = runCatching {
            val a=org.json.JSONArray(prefs.getString(key,"[]")?:"[]")
            (0 until a.length()).map { i->val o=a.getJSONObject(i);SongbookMelodyNote(o.getInt("s"),o.getInt("f"),o.getDouble("b"),o.getDouble("d"),o.getInt("m")) }
        }.getOrDefault(emptyList())
        fun save(items:List<SongbookMelodyNote>) {
            val a=org.json.JSONArray()
            items.forEach { n->a.put(org.json.JSONObject().put("s",n.stringIndex).put("f",n.fret).put("b",n.startBeat).put("d",n.durationBeats).put("m",n.midi)) }
            prefs.edit().putString(key,a.toString()).apply()
        }
        var notes=read().ifEmpty { SongbookMelodyGenerator.generate(song.chords,song.lyrics,song.id).also(::save) }
        val panel=card()
        panel.addView(label("GENERIERTE GITARRENMELODIE",13f,Color.rgb(224,157,91)))
        panel.addView(label("Neu komponiert aus den Akkorden – nicht die Originalmelodie.",12f,Color.LTGRAY))
        val tab=TextView(requireContext()).apply { text=SongbookMelodyGenerator.tab(notes);textSize=12f;typeface=android.graphics.Typeface.MONOSPACE;setTextColor(Color.WHITE);setPadding(dp(8),dp(8),dp(8),dp(8)) }
        panel.addView(tab)
        val row=LinearLayout(requireContext()).apply { orientation=LinearLayout.HORIZONTAL }
        val play=button("▶ Anhören");val stop=button("■ Stopp");val again=button("↻ Neu erzeugen")
        row.addView(play,LinearLayout.LayoutParams(0,dp(46),1f));row.addView(stop,LinearLayout.LayoutParams(0,dp(46),1f));row.addView(again,LinearLayout.LayoutParams(0,dp(46),1f))
        panel.addView(row)
        fun stopPlayback(){melodyToken++;melodyHandler.removeCallbacksAndMessages(null)}
        play.setOnClickListener {
            stopPlayback();val token=melodyToken;val bpm=92.0
            notes.forEach { n->melodyHandler.postDelayed({
                if(token==melodyToken && isAdded) GuitarAudioEngine.playString(requireContext(),n.stringIndex,n.fret,0.62f,35L)
            },(n.startBeat*60000.0/bpm).toLong()) }
        }
        stop.setOnClickListener { stopPlayback() }
        again.setOnClickListener {
            stopPlayback();notes=SongbookMelodyGenerator.generate(song.chords,song.lyrics,song.id+System.currentTimeMillis())
            save(notes);tab.text=SongbookMelodyGenerator.tab(notes)
        }
        root.addView(panel)
    }
'''
    anchor="    private fun openYoutube(song: SongbookSong)"
    pos=s.find(anchor)
    if pos<0: anchor="    private fun showManualYoutubeLink(song: SongbookSong)";pos=s.find(anchor)
    if pos<0: raise SystemExit("Einfügepunkt für Melodiepanel fehlt.")
    s=s[:pos]+method+"\n"+s[pos:]

songbook.write_text(s,encoding="utf-8")
print("GUITAR-MELODY-GENERATOR: PASS – Offline-Komposition, TAB, Song-Speicherung und Gitarrensample-Wiedergabe integriert.")
