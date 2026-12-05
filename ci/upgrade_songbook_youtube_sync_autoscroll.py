#!/usr/bin/env python3
"""Add a YouTube-synchronised Songbook player with lyric auto-scroll."""
from pathlib import Path
import os

root = Path(os.environ["PROJECT_DIR"])
p = root / "app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
s = p.read_text(encoding="utf-8")

start = s.find("    private fun showSong(song: SongbookSong) {")
end = s.find("    private fun transposeChord(", start)
if start < 0 or end < 0:
    raise SystemExit("FEHLER: showSong/transposeChord-Anker nicht gefunden.")

new_show = r'''    private fun showSong(song: SongbookSong) {
        songDetailOpen = true
        root.removeAllViews()
        val prefs = requireContext().getSharedPreferences("songbook_performance_v1", Context.MODE_PRIVATE)
        val timeKey = "times_" + song.id
        val times = runCatching {
            org.json.JSONObject(prefs.getString(timeKey, "{}") ?: "{}")
        }.getOrElse { org.json.JSONObject() }

        val lines = song.lyrics.lines().map { it.trimEnd() }.filter { it.isNotBlank() }
        val chordMap = org.json.JSONObject().apply {
            lines.forEachIndexed { index, line ->
                val match = Regex("""^\[\[CHORDS:([^]]+)]]""").find(line)
                val chordNames = match?.groupValues?.getOrNull(1)?.split(",")
                    ?.map { it.substringBefore("@").trim() }?.filter { it.isNotBlank() }.orEmpty()
                if (chordNames.isNotEmpty()) put(index.toString(), chordNames.joinToString(" · "))
            }
        }
        data class KaraokeChord(val line:Int,val position:Float,val name:String)
        val karaokeChords = lines.mapIndexedNotNull { index, line ->
            val payload = Regex("""^\[\[CHORDS:([^]]+)]]""").find(line)?.groupValues?.getOrNull(1) ?: return@mapIndexedNotNull null
            payload.split(",").mapNotNull { entry ->
                val parts=entry.split("@",limit=2)
                val name=parts.firstOrNull()?.trim().orEmpty()
                val rawPosition=parts.getOrNull(1).orEmpty()
                val lyricText=line.replaceFirst(Regex("""^\[\[CHORDS:[^]]+]]"""),"")
                val position=if(rawPosition.startsWith("#")) {
                    val offset=rawPosition.drop(1).toFloatOrNull()?.takeIf{it.isFinite()} ?: 0f
                    (offset/lyricText.length.coerceAtLeast(1)).coerceIn(0f,1f)
                } else rawPosition.toFloatOrNull()?.takeIf { it.isFinite() }?.coerceIn(0f,1f) ?: 0f
                if(name.isBlank()) null else KaraokeChord(index,position,name)
            }
        }.flatten().sortedWith(compareBy<KaraokeChord>{it.line}.thenBy{it.position})
        val chordDiagram = SongbookChordDiagram(requireContext())
        val currentChord: TextView = label("AKKORD JETZT: —", 16f, Color.rgb(255, 205, 135)).apply {
            gravity = android.view.Gravity.CENTER
            setPadding(dp(12), dp(10), dp(12), dp(10))
            background = android.graphics.drawable.GradientDrawable().apply {
                setColor(Color.rgb(22, 31, 40)); cornerRadius = dp(14).toFloat()
                setStroke(dp(1), Color.rgb(139, 94, 58))
            }
        }
        var playPauseButton: TextView? = null
        var activeLine = -1
        var videoDuration = 0.0
        var autoScroll = true
        var web: android.webkit.WebView? = null
        var status: TextView? = null
        val rows = mutableListOf<View>()

        fun refreshRows() {
            songbookActiveLine = activeLine
            rows.forEachIndexed { index, view ->
                view.setBackgroundColor(if (index == activeLine) Color.rgb(67, 49, 35) else Color.rgb(22, 24, 29))
            }
        }

        val scroll = ScrollView(requireContext())

        fun applyVideoTime(seconds: Double) {
            val previousLine = activeLine
            updateSongbookLine(seconds, times, chordMap, lines, rows, scroll, status, currentChord, chordDiagram)
            activeLine = songbookActiveLine
            if (activeLine in lines.indices) {
                val lineStart = times.optDouble(activeLine.toString(), seconds)
                val nextStart = (activeLine + 1 until lines.size)
                    .firstNotNullOfOrNull { idx -> if(times.has(idx.toString())) times.optDouble(idx.toString()) else null }
                    ?.takeIf { it > lineStart } ?: (lineStart + 4.0)
                val fraction = ((seconds-lineStart)/(nextStart-lineStart).coerceAtLeast(0.25)).toFloat().coerceIn(0f,1f)
                fun lyricViewsFor(row: View?): List<TextView> {
                    val result = mutableListOf<TextView>()
                    when (row) {
                        is LinearLayout -> {
                            for (i in 0 until row.childCount) {
                                val visualLine = row.getChildAt(i) as? LinearLayout ?: continue
                                (visualLine.getChildAt(1) as? TextView)?.let { result += it }
                            }
                        }
                        is FrameLayout -> (row.getChildAt(0) as? TextView)?.let { result += it }
                    }
                    return result
                }
                val lyricViews = lyricViewsFor(rows.getOrNull(activeLine))
                var remainingPlayedChars = (lyricViews.sumOf { it.text.length } * fraction).toInt()
                lyricViews.forEach { lyricView ->
                    val plainText = lyricView.text.toString()
                    val playedChars = remainingPlayedChars.coerceIn(0, plainText.length)
                    val karaokeText = android.text.SpannableString(plainText)
                    if (playedChars > 0) karaokeText.setSpan(
                        android.text.style.ForegroundColorSpan(Color.rgb(255, 190, 112)),
                        0, playedChars, android.text.Spanned.SPAN_EXCLUSIVE_EXCLUSIVE
                    )
                    lyricView.text = karaokeText
                    remainingPlayedChars = (remainingPlayedChars - plainText.length).coerceAtLeast(0)
                }
                if (previousLine != activeLine && previousLine in rows.indices) {
                    lyricViewsFor(rows[previousLine]).forEach {
                        it.text = it.text.toString()
                        it.setTextColor(Color.WHITE)
                    }
                }
                val chord = karaokeChords.lastOrNull { it.line==activeLine && it.position<=fraction }
                currentChord.text = if(chord==null) "AKKORD JETZT: —" else "AKKORD JETZT: " + chord.name
            } else currentChord.text = "AKKORD JETZT: —"
            if (autoScroll && activeLine in rows.indices && activeLine != previousLine) {
                val targetLine = activeLine
                scroll.post {
                    if (autoScroll && targetLine == songbookActiveLine && targetLine in rows.indices) {
                        val target=(rows[targetLine].top-scroll.height/3).coerceAtLeast(0)
                        scroll.smoothScrollTo(0,target)
                    }
                }
            }
        }

        val back = button("‹  Songbook")
        back.setOnClickListener { buildHome() }
        root.addView(back)
        addText(song.title, 26f, Color.WHITE, 2)
        addText(song.artist, 14f, Color.LTGRAY, 8)

        if (!song.youtubeId.isNullOrBlank()) {
            val playerCard = card()
            web = android.webkit.WebView(requireContext()).apply {
                settings.javaScriptEnabled = true
                settings.domStorageEnabled = true
                settings.mediaPlaybackRequiresUserGesture = true
                settings.userAgentString = settings.userAgentString + " SaitenWerk/YouTubeSync"
                webViewClient = android.webkit.WebViewClient()
                addJavascriptInterface(object {
                    @android.webkit.JavascriptInterface
                    fun onTime(seconds: Double) {
                        activity?.runOnUiThread { applyVideoTime(seconds) }
                    }

                    @android.webkit.JavascriptInterface
                    fun onPlaybackState(state: Int) {
                        activity?.runOnUiThread {
                            playPauseButton?.text = if (state == 1) "Ⅱ  Pause" else "▶  Start"
                            if (state == 1 && activeLine < 0 && rows.isNotEmpty()) {
                                activeLine = 0
                                refreshRows()
                                if (autoScroll) scroll.post { scroll.smoothScrollTo(0, 0) }
                            }
                        }
                    }

                    @android.webkit.JavascriptInterface
                    fun onReady(duration: Double) {
                        activity?.runOnUiThread {
                            if(duration.isFinite() && duration > 0.0) videoDuration=duration
                            status?.text =
                                if (times.length() > 0)
                                    "Video bereit · Textlauf aktiv · " + times.length() + " Zeitmarken"
                                else
                                    "Video bereit · warte auf Wiedergabe"
                        }
                    }

                    @android.webkit.JavascriptInterface
                    fun onPlayerError(code: Int) {
                        activity?.runOnUiThread {
                            status?.text = "YouTube konnte das Video nicht einbetten (Fehler " + code + ")."
                        }
                    }
                }, "SaitenWerk")
                loadDataWithBaseURL(
                    "https://www.youtube-nocookie.com",
                    songbookSyncedYoutubeHtml(song.youtubeId),
                    "text/html",
                    "UTF-8",
                    null
                )
            }
            playerCard.addView(web, LinearLayout.LayoutParams(-1, dp(220)))
            root.addView(playerCard)
        } else {
            val missing = card()
            missing.addView(label("Für dieses Lied ist noch kein YouTube-Video verknüpft.", 14f, Color.LTGRAY))
            val find = button("YouTube öffnen")
            find.setOnClickListener { openYoutube(song) }
            missing.addView(find)
            root.addView(missing)
        }

        root.addView(currentChord, LinearLayout.LayoutParams(-1, dp(48).toInt()).apply { topMargin = dp(8); bottomMargin = dp(8) })
        root.addView(chordDiagram, LinearLayout.LayoutParams(-1, dp(110).toInt()))
        val controls = LinearLayout(requireContext()).apply { orientation = LinearLayout.HORIZONTAL }
        playPauseButton = button("▶  Start")
        playPauseButton?.setOnClickListener {
            web?.evaluateJavascript("window.toggleVideo && window.toggleVideo();", null)
            if (web == null) status?.text = "Für dieses Lied ist kein YouTube-Video verknüpft."
        }
        val scrollToggle = button("↕  Auto-Scroll: AN")
        scrollToggle.setOnClickListener {
            autoScroll = !autoScroll
            scrollToggle.text = if (autoScroll) "↕  Auto-Scroll: AN" else "↕  Auto-Scroll: AUS"
            if (autoScroll && activeLine >= 0 && activeLine < rows.size) {
                val target = (rows[activeLine].top - scroll.height / 3).coerceAtLeast(0)
                scroll.smoothScrollTo(0, target)
            }
        }
        controls.addView(playPauseButton, LinearLayout.LayoutParams(0, dp(46).toInt(), 1f))
        controls.addView(scrollToggle, LinearLayout.LayoutParams(0, dp(46).toInt(), 1f))
        root.addView(controls)

        status = label(
            if (times.length() > 0)
                "Synchronisiert: " + times.length() + " von " + lines.size + " Zeilen"
            else
                "Keine Zeitmarken vorhanden – automatische Synchronisierung wird versucht",
            12f,
            Color.LTGRAY
        )
        root.addView(status)

        val manual = button("Zeitmarke für aktuelle Zeile setzen")
        manual.setOnClickListener {
            val index = activeLine.coerceIn(0, (lines.size - 1).coerceAtLeast(0))
            web?.evaluateJavascript("window.currentTime ? String(window.currentTime()) : '0';") { raw ->
                val seconds = raw?.trim('"')?.toDoubleOrNull()
                if (seconds != null) {
                    times.put(index.toString(), seconds)
                    prefs.edit().putString(timeKey, times.toString()).apply()
                    status?.text = "Zeitmarke für Zeile " + (index + 1) + " gespeichert."
                }
            }
        }
        root.addView(manual)

        scroll
        val lyrics = LinearLayout(requireContext()).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(8), dp(10), dp(8), dp(36))
        }
        scroll.addView(lyrics)
        root.addView(scroll, LinearLayout.LayoutParams(-1, 0, 1f))

        renderSongbookLines(lines, chordMap, rows, scroll) { index ->
            activeLine = index
            songbookActiveLine = index
            refreshRows()
            if (index in rows.indices) scroll.smoothScrollTo(0, (rows[index].top - scroll.height / 3).coerceAtLeast(0))
            web?.evaluateJavascript(
                "window.seekTo && window.seekTo(" + times.optDouble(index.toString(), 0.0) + ");",
                null
            )
        }

        val hasPositionedChords = lines.any { it.startsWith("[[CHORDS:") }
        val hasWordChordTimes = times.keys().asSequence().any { it.startsWith("c_") }
        if (times.length() < lines.size && !song.youtubeId.isNullOrBlank() && lines.isNotEmpty()) {
            Thread {
                val aligned = runCatching {
                    autoAlignLyricsFromYoutube(song.youtubeId!!, lines)
                }.getOrElse { org.json.JSONObject() }

                activity?.runOnUiThread {
                    if (aligned.length() > 0) {
                        val keys = aligned.keys()
                        while (keys.hasNext()) {
                            val key = keys.next()
                            if (!times.has(key)) times.put(key, aligned.optDouble(key))
                        }
                        prefs.edit().putString(timeKey, times.toString()).apply()
                        status?.text = "Automatisch synchronisiert: " + times.length() + " von " + lines.size + " Zeilen"
                    } else {
                        status?.text = "Keine passenden Untertitel gefunden. Zeitmarken können manuell gesetzt werden."
                    }
                }
            }.start()
        }

        refreshRows()
    }

    private fun songbookSyncedYoutubeHtml(id: String) = KTT
        <!doctype html>
        <html>
        <head>
          <meta name="referrer" content="strict-origin-when-cross-origin">
          <meta name="viewport" content="width=device-width, initial-scale=1">
          <style>html,body,#player{margin:0;width:100%;height:100%;background:#000;overflow:hidden}</style>
        </head>
        <body>
          <div id="player"></div>
          <script src="https://www.youtube.com/iframe_api"></script>
          <script>
            var player=null;
            var timer=null;
            function onYouTubeIframeAPIReady(){
              player=new YT.Player('player',{
                width:'100%',
                height:'100%',
                videoId:'${id}',
                playerVars:{
                  playsinline:1,
                  controls:1,
                  rel:0,
                  enablejsapi:1,
                  origin:'https://www.youtube-nocookie.com'
                },
                events:{
                  onReady:function(e){
                    SaitenWerk.onReady(e.target.getDuration());
                    timer=setInterval(function(){
                      try{
                        if(player && typeof player.getCurrentTime==='function'){
                          SaitenWerk.onTime(player.getCurrentTime());
                        }
                      }catch(x){}
                    },250);
                  },
                  onStateChange:function(e){SaitenWerk.onPlaybackState(e.data);},
                  onError:function(e){SaitenWerk.onPlayerError(e.data);}
                }
              });
            }
            function toggleVideo(){ if(player){ var state=player.getPlayerState(); if(state===1 || state===3) player.pauseVideo(); else player.playVideo(); } }
            function currentTime(){ return player ? player.getCurrentTime() : 0; }
            function seekTo(seconds){ if(player) player.seekTo(seconds,true); }
          </script>
        </body>
        </html>
    KTT.trimIndent()

'''
new_show = new_show.replace("KTT", '"""')
s = s[:start] + new_show + s[end:]
s = s.replace('currentChord.text=activeChord.ifBlank { "—" }',
              'currentChord.text="AKKORD JETZT: " + activeChord.ifBlank { "—" }')

# Robust chord-position layout: never pass an inverted range to coerceIn().
old_position = 'val x=parts.getOrNull(1)?.toFloatOrNull()?.coerceIn(previous,0.98f) ?: previous'
new_position = '''val rawX = parts.getOrNull(1)?.toFloatOrNull()?.takeIf { it.isFinite() }
                    val x = rawX?.coerceIn(0f, 0.98f)?.coerceAtLeast(previous) ?: previous'''
if old_position in s:
    if s.count(old_position) != 1:
        raise SystemExit("FEHLER: Akkordpositions-Ausdruck ist nicht eindeutig.")
    s = s.replace(old_position, new_position, 1)
elif new_position not in s:
    raise SystemExit("FEHLER: Akkordpositions-Anker nicht gefunden.")
if "coerceIn(previous,0.98f)" in s:
    raise SystemExit("FEHLER: Unsicherer Akkordpositions-Bereich ist noch vorhanden.")
marker = "// SAITENWERK_YOUTUBE_SYNC_AUTOSCROLL_V1"
if marker not in s:
    s += "\n" + marker + "\n"
p.write_text(s, encoding="utf-8")
(root / "YOUTUBE_SYNC_AUTOSCROLL_V1.txt").write_text(
    "SaitenWerk Songbook: embedded YouTube playback drives lyric highlighting and automatic scrolling. "
    "Playback time is matched to stored lyric timestamps; timestamps can be auto-derived from available YouTube captions or set manually.\n",
    encoding="utf-8"
)
print("YOUTUBE-SYNC-AUTOSCROLL-V4: PASS – Callback-Initialisierung und sichere Akkordpositions-Grenzen ohne leeren coerceIn-Bereich. – Lyrics mit Akkorden, Auto-Scroll, Akkordanzeige und Start/Pause-Schalter.")
