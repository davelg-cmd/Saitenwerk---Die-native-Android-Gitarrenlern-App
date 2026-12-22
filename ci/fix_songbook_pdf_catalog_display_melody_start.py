#!/usr/bin/env python3
from pathlib import Path
import os
p=Path(os.environ["PROJECT_DIR"])/"app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
s=p.read_text(encoding="utf-8")
# Keep the seed as a real SongbookDb class method; never insert a local
# function into init. Existing rows are preserved by CONFLICT_IGNORE.
if "private fun seedPublicDomainSongsIfEmpty()" not in s:
    anchor='    fun registerPdf(uri: String, displayName: String, songCount: Int) {'
    method='''    private fun seedPublicDomainSongsIfEmpty() {
        PublicDomainSongCatalog.songs.forEach { song ->
            val values = android.content.ContentValues().apply {
                put("title", song.title)
                put("artist", song.artist)
                put("lyrics", song.lyrics)
                put("chords", org.json.JSONArray(song.chords).toString())
                put("source", "builtin:public-domain")
                put("youtube_id", song.youtubeId)
                put("youtube_confidence", song.confidence)
            }
            db.insertWithOnConflict("songs", null, values, android.database.sqlite.SQLiteDatabase.CONFLICT_IGNORE)
        }
    }

'''
    if anchor not in s: raise SystemExit("DB-Methodenanker fehlt.")
    s=s.replace(anchor,method+anchor,1)
if "seedPublicDomainSongsIfEmpty()" not in s[s.find("class SongbookDb"):s.find("object SongbookParser")]:
    marker='        db.execSQL("INSERT OR IGNORE INTO song_pdf_sources(song_id,pdf_uri) SELECT id,source FROM songs WHERE source IS NOT NULL AND source <> \'\'")'
    if marker not in s: raise SystemExit("DB-Init-Marker fehlt.")
    s=s.replace(marker,marker+"\n        seedPublicDomainSongsIfEmpty()",1)
if "SAITENWERK_VISIBLE_SONG_CHORDS_V1" not in s:
    anchor='        val chordDiagram = SongbookChordDiagram(requireContext())'
    block='''        // SAITENWERK_VISIBLE_SONG_CHORDS_V1
        if (song.chords.isNotEmpty()) {
            val chordCard = card()
            chordCard.addView(label("AKKORDE DIESES SONGS", 12f, Color.rgb(224,157,91)))
            chordCard.addView(label(song.chords.distinct().joinToString("     ·     "), 18f, Color.WHITE))
            root.addView(chordCard)
            if (lines.isNotEmpty() && chordMap.length() == 0) {
                lines.indices.forEach { lineIndex ->
                    chordMap.put(lineIndex.toString(), song.chords[(lineIndex / 2).coerceAtMost(song.chords.lastIndex)])
                }
            }
        }
'''
    if anchor not in s: raise SystemExit("Chord UI anchor missing.")
    s=s.replace(anchor,block+anchor,1)
if "SAITENWERK_LYRICS_EMPTY_STATE_V1" not in s:
    anchor='        val lyrics = LinearLayout(requireContext()).apply {'
    block='''        // SAITENWERK_LYRICS_EMPTY_STATE_V1
        root.addView(label("LIEDTEXT", 12f, Color.rgb(224,157,91)))
        if (lines.isEmpty()) root.addView(label(
            "Für diesen Song wurde im PDF kein lesbarer Liedtext gespeichert. Bitte den PDF-Importbericht prüfen.",
            14f, Color.LTGRAY))
'''
    if anchor not in s: raise SystemExit("Lyrics UI anchor missing.")
    s=s.replace(anchor,block+anchor,1)
if "SAITENWERK_MELODY_START_BUTTON_V1" not in s:
    old='''        val row=LinearLayout(requireContext()).apply { orientation=LinearLayout.HORIZONTAL }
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
'''
    new='''        // SAITENWERK_MELODY_START_BUTTON_V1
        val row=LinearLayout(requireContext()).apply { orientation=LinearLayout.HORIZONTAL }
        val play=button("▶ Anhören"); val start=button("▶ Start"); val stop=button("■ Stopp")
        row.addView(play,LinearLayout.LayoutParams(0,dp(46),1f))
        row.addView(start,LinearLayout.LayoutParams(0,dp(46),1f))
        row.addView(stop,LinearLayout.LayoutParams(0,dp(46),1f))
        panel.addView(row)
        val againRow=LinearLayout(requireContext()).apply { orientation=LinearLayout.HORIZONTAL }
        val again=button("↻ Neu erzeugen")
        againRow.addView(again,LinearLayout.LayoutParams(-1,dp(46)))
        panel.addView(againRow)
        fun stopPlayback(){melodyToken++;melodyHandler.removeCallbacksAndMessages(null)}
        fun playMelody(preview:Boolean) {
            stopPlayback(); val token=melodyToken; val bpm=92.0
            val selected=if(preview) notes.filter { it.startBeat < 8.0 } else notes
            selected.forEach { n -> melodyHandler.postDelayed({
                if(token==melodyToken && isAdded) GuitarAudioEngine.playString(requireContext(),n.stringIndex,n.fret,0.62f,35L)
            },(n.startBeat*60000.0/bpm).toLong()) }
        }
        play.setOnClickListener { playMelody(true) }
        start.setOnClickListener { playMelody(false) }
        stop.setOnClickListener { stopPlayback() }
'''
    if old not in s: raise SystemExit("Melody UI block missing.")
    s=s.replace(old,new,1)
p.write_text(s,encoding="utf-8")
print("SONGBOOK-PDF-CATALOG-MELODY-FIX: PASS")
