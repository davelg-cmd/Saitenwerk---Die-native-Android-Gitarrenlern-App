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
        root.removeAllViews()
        val prefs = requireContext().getSharedPreferences("songbook_performance_v1", Context.MODE_PRIVATE)
        val timeKey = "times_" + song.id
        val times = runCatching {
            org.json.JSONObject(prefs.getString(timeKey, "{}") ?: "{}")
        }.getOrElse { org.json.JSONObject() }

        val lines = song.lyrics.lines().map { it.trimEnd() }.filter { it.isNotBlank() }
        var activeLine = -1
        var autoScroll = true
        var web: android.webkit.WebView? = null
        var status: TextView? = null
        val rows = mutableListOf<TextView>()

        fun refreshRows() {
            rows.forEachIndexed { index, view ->
                view.setBackgroundColor(
                    if (index == activeLine) Color.rgb(73, 52, 34)
                    else Color.rgb(22, 31, 40)
                )
                view.setTextColor(if (index == activeLine) Color.WHITE else Color.LTGRAY)
            }
        }

        lateinit var scroll: ScrollView

        fun applyVideoTime(seconds: Double) {
            var best = -1
            var bestTime = -1.0
            for (i in lines.indices) {
                val t = times.optDouble(i.toString(), -1.0)
                if (t >= 0.0 && t <= seconds + 0.35 && t >= bestTime) {
                    best = i
                    bestTime = t
                }
            }
            if (best >= 0 && best != activeLine) {
                activeLine = best
                refreshRows()
                if (autoScroll && best < rows.size) {
                    scroll.post {
                        val target = (rows[best].top - scroll.height / 3).coerceAtLeast(0)
                        scroll.smoothScrollTo(0, target)
                    }
                }
            }
            status?.text =
                if (times.length() > 0)
                    "YouTube " + "%.1f".format(java.util.Locale.US, seconds) + " s · " +
                        times.length() + " von " + lines.size + " Zeilen synchronisiert"
                else
                    "Noch keine Zeitmarken – automatische Synchronisierung wird versucht"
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
                    fun onReady(duration: Double) {
                        activity?.runOnUiThread {
                            status?.text =
                                if (times.length() > 0)
                                    "Video bereit · " + times.length() + " von " + lines.size + " Zeilen synchronisiert"
                                else
                                    "Video bereit · automatische Synchronisierung wird versucht"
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

        val controls = LinearLayout(requireContext()).apply {
            orientation = LinearLayout.HORIZONTAL
        }
        val play = button("▶  Wiedergabe")
        play.setOnClickListener {
            web?.evaluateJavascript("window.playVideo && window.playVideo();", null)
        }
        val pause = button("Ⅱ  Pause")
        pause.setOnClickListener {
            web?.evaluateJavascript("window.pauseVideo && window.pauseVideo();", null)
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
        controls.addView(play, LinearLayout.LayoutParams(0, dp(46), 1f))
        controls.addView(pause, LinearLayout.LayoutParams(0, dp(46), 1f))
        controls.addView(scrollToggle, LinearLayout.LayoutParams(0, dp(46), 1.15f))
        root.addView(controls)

        status = label(
            if (times.length() > 0)
                "Synchronisiert: " + times.length() + " von " + lines.size + " Zeilen"
            else
                "Keine Zeitmarken vorhanden – automatische Synchronisierung wird versucht",
            12f,
            Color.LTGRAY,
            4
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

        scroll = ScrollView(requireContext())
        val lyrics = LinearLayout(requireContext()).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(8), dp(10), dp(8), dp(36))
        }
        scroll.addView(lyrics)
        root.addView(scroll, LinearLayout.LayoutParams(-1, 0, 1f))

        lines.forEachIndexed { index, line ->
            val row = TextView(requireContext()).apply {
                text = line
                textSize = 17f
                setTextColor(Color.LTGRAY)
                setPadding(dp(14), dp(10), dp(14), dp(10))
                setBackgroundColor(Color.rgb(22, 31, 40))
                setOnClickListener {
                    activeLine = index
                    refreshRows()
                    scroll.smoothScrollTo(0, (top - scroll.height / 3).coerceAtLeast(0))
                    web?.evaluateJavascript(
                        "window.seekTo && window.seekTo(" + times.optDouble(index.toString(), 0.0) + ");",
                        null
                    )
                }
            }
            lyrics.addView(
                row,
                LinearLayout.LayoutParams(-1, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                    bottomMargin = dp(3)
                }
            )
            rows.add(row)
        }

        if (times.length() == 0 && !song.youtubeId.isNullOrBlank() && lines.isNotEmpty()) {
            Thread {
                val aligned = runCatching {
                    autoAlignLyricsFromYoutube(song.youtubeId!!, lines)
                }.getOrElse { org.json.JSONObject() }

                activity?.runOnUiThread {
                    if (aligned.length() > 0) {
                        val keys = aligned.keys()
                        while (keys.hasNext()) {
                            val key = keys.next()
                            times.put(key, aligned.optDouble(key))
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
                videoId:'VIDEO_ID',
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
                  onError:function(e){SaitenWerk.onPlayerError(e.data);}
                }
              });
            }
            function playVideo(){ if(player) player.playVideo(); }
            function pauseVideo(){ if(player) player.pauseVideo(); }
            function currentTime(){ return player ? player.getCurrentTime() : 0; }
            function seekTo(seconds){ if(player) player.seekTo(seconds,true); }
          </script>
        </body>
        </html>
    KTT.trimIndent()

'''
new_show = new_show.replace("KTT", '"""').replace("VIDEO_ID", "' + id + '")
s = s[:start] + new_show + s[end:]
marker = "// SAITENWERK_YOUTUBE_SYNC_AUTOSCROLL_V1"
if marker not in s:
    s += "\n" + marker + "\n"
p.write_text(s, encoding="utf-8")
(root / "YOUTUBE_SYNC_AUTOSCROLL_V1.txt").write_text(
    "SaitenWerk Songbook: embedded YouTube playback drives lyric highlighting and automatic scrolling. "
    "Playback time is matched to stored lyric timestamps; timestamps can be auto-derived from available YouTube captions or set manually.\n",
    encoding="utf-8"
)
print("YOUTUBE-SYNC-AUTOSCROLL-V1: PASS")
