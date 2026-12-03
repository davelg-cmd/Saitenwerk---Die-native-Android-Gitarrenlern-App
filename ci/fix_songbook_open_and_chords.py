#!/usr/bin/env python3
from pathlib import Path
import os, re

target = Path(os.environ["PROJECT_DIR"]) / "app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
s = target.read_text(encoding="utf-8")

def function_span(source, signature):
    start = source.find(signature)
    if start < 0: raise SystemExit("FEHLER: Funktion nicht gefunden: " + signature)
    brace = source.find("{", start)
    if brace < 0: raise SystemExit("FEHLER: Funktionsblock fehlt: " + signature)
    depth = 0
    in_string = False
    triple = False
    escaped = False
    i = brace
    while i < len(source):
        if source.startswith('"""', i):
            triple = not triple; i += 3; continue
        ch = source[i]
        if not triple:
            if ch == '"' and not escaped: in_string = not in_string
            if not in_string:
                if ch == '{': depth += 1
                elif ch == '}':
                    depth -= 1
                    if depth == 0: return start, i + 1
            if ch == '\\' and not escaped: escaped = True
            else: escaped = False
        i += 1
    raise SystemExit("FEHLER: Funktionsende nicht erkannt: " + signature)

start, end = function_span(s, "private fun showSong(")
show = s[start:end]

# Make the entire card tappable and remove the fixed-height clipping.
if "card.setOnClickListener { showSong(song) }" not in s:
    showcard = '''                val open = button("Song öffnen  ›").apply { tag = "saitenwerk-primary"; setOnClickListener { showSong(song) } }
                card.addView(open, LinearLayout.LayoutParams(-1, dp(44).toInt().toInt().toInt()).apply { topMargin = dp(12).toInt() })
                content.addView(card, LinearLayout.LayoutParams(-1, dp(150).toInt().toInt().toInt()).apply { bottomMargin = dp(9).toInt() })'''
    replacement = '''                val open = button("Song öffnen  ›").apply { tag = "saitenwerk-primary"; setOnClickListener { showSong(song) } }
                card.addView(open, LinearLayout.LayoutParams(-1, dp(44).toInt().toInt().toInt()).apply { topMargin = dp(12).toInt() })
                card.isClickable = true
                card.isFocusable = true
                card.setOnClickListener { showSong(song) }
                content.addView(card, LinearLayout.LayoutParams(-1, ViewGroup.LayoutParams.WRAP_CONTENT).apply { bottomMargin = dp(9).toInt() })'''
    if showcard not in s: raise SystemExit("FEHLER: Songkarten-Code nicht gefunden.")
    s = s.replace(showcard, replacement, 1)
    start, end = function_span(s, "private fun showSong(")
    show = s[start:end]

# Use the shared renderer; it strips the internal [[CHORDS:...]] metadata and places chords above lyrics.
show = show.replace("val rows = mutableListOf<TextView>()", "val rows = mutableListOf<View>()", 1)
show = show.replace("        val lines = song.lyrics.lines().map { it.trimEnd() }.filter { it.isNotBlank() }\n        var activeLine = -1", """        val lines = song.lyrics.lines().map { it.trimEnd() }.filter { it.isNotBlank() }
        val chordMap = org.json.JSONObject().apply {
            lines.forEachIndexed { index, line ->
                val match = Regex("^\\\\[\\\\[CHORDS:([^]]+)]]").find(line)
                val chord = match?.groupValues?.getOrNull(1)?.substringBefore(",")?.substringBefore("@").orEmpty()
                if (chord.isNotBlank()) put(index.toString(), chord)
            }
        }
        val chordDiagram = SongbookChordDiagram(requireContext())
        var activeLine = -1""", 1)
show = show.replace("        var status: TextView? = null\n", "        var status: TextView? = null\n        lateinit var currentChord: TextView\n        var playPauseButton: TextView? = null\n", 1)

# Existing helper uses this shared active row index.
show = show.replace("        fun refreshRows() {\n            rows.forEachIndexed", "        fun refreshRows() {\n            songbookActiveLine = activeLine\n            rows.forEachIndexed", 1)

# Replace the current time callback logic with shared lyric renderer + active chord indicator.
old_callback = """        fun applyVideoTime(seconds: Double) {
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
        }"""
new_callback = """        fun applyVideoTime(seconds: Double) {
            updateSongbookLine(seconds, times, chordMap, lines, rows, scroll, status, currentChord, chordDiagram)
            activeLine = songbookActiveLine
            if (autoScroll && activeLine in rows.indices) {
                scroll.post { scroll.smoothScrollTo(0, (rows[activeLine].top - scroll.height / 3).coerceAtLeast(0)) }
            }
        }"""
if old_callback not in show: raise SystemExit("FEHLER: Originale applyVideoTime-Funktion nicht exakt gefunden.")
show = show.replace(old_callback, new_callback, 1)

# Player bridge callback reports real play/pause state.
needle = '''                    fun onTime(seconds: Double) {
                        activity?.runOnUiThread { applyVideoTime(seconds) }
                    }

                    @android.webkit.JavascriptInterface
                    fun onReady'''
repl = '''                    fun onTime(seconds: Double) {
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
                    fun onReady'''
if needle not in show: raise SystemExit("FEHLER: YouTube-Bridge nicht gefunden.")
show = show.replace(needle, repl, 1)

# One shared chord label and one toggle button.
needle = '''        val controls = LinearLayout(requireContext()).apply {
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
        val scrollToggle = button("↕  Auto-Scroll: AN")'''
repl = '''        currentChord = label("AKKORD JETZT: —", 16f, Color.rgb(255, 205, 135)).apply {
            gravity = android.view.Gravity.CENTER
            setPadding(dp(12), dp(10), dp(12), dp(10))
            background = android.graphics.drawable.GradientDrawable().apply {
                setColor(Color.rgb(22, 31, 40)); cornerRadius = dp(14).toFloat()
                setStroke(dp(1), Color.rgb(139, 94, 58))
            }
        }
        root.addView(currentChord, LinearLayout.LayoutParams(-1, dp(48)).apply { topMargin = dp(8); bottomMargin = dp(8) })
        root.addView(chordDiagram, LinearLayout.LayoutParams(-1, dp(110)))
        val controls = LinearLayout(requireContext()).apply {
            orientation = LinearLayout.HORIZONTAL
        }
        playPauseButton = button("▶  Start")
        playPauseButton?.setOnClickListener {
            web?.evaluateJavascript("window.toggleVideo && window.toggleVideo();", null)
            if (web == null) status?.text = "Für dieses Lied ist kein YouTube-Video verknüpft."
        }
        val scrollToggle = button("↕  Auto-Scroll: AN")'''
if needle not in show: raise SystemExit("FEHLER: Play/Pause-Steuerung nicht gefunden.")
show = show.replace(needle, repl, 1)
show = show.replace('''        controls.addView(play, LinearLayout.LayoutParams(0, dp(46), 1f))
        controls.addView(pause, LinearLayout.LayoutParams(0, dp(46), 1f))
        controls.addView(scrollToggle, LinearLayout.LayoutParams(0, dp(46), 1.15f))''',
'''        controls.addView(playPauseButton, LinearLayout.LayoutParams(0, dp(46), 1f))
        controls.addView(scrollToggle, LinearLayout.LayoutParams(0, dp(46), 1f))''', 1)

# Shared renderer must run after ScrollView has its child container.
a = show.find("        lines.forEachIndexed { index, line ->")
b = show.find("\n\n        if (times.length() == 0", a)
if a < 0 or b < 0: raise SystemExit("FEHLER: Lyrics-Aufbau nicht gefunden.")
show = show[:a] + '''        renderSongbookLines(lines, chordMap, rows, scroll) { index ->
            activeLine = index
            refreshRows()
            if (index in rows.indices) scroll.smoothScrollTo(0, (rows[index].top - scroll.height / 3).coerceAtLeast(0))
            web?.evaluateJavascript("window.seekTo && window.seekTo(" + times.optDouble(index.toString(), 0.0) + ");", null)
        }''' + show[b:]

s = s[:start] + show + s[end:]

# Toggle player controls and notify Android of actual playback state.
hstart, hend = function_span(s, "private fun songbookSyncedYoutubeHtml")
html = s[hstart:hend]
html = html.replace("onError:function(e){SaitenWerk.onPlayerError(e.data);}",
                    "onStateChange:function(e){SaitenWerk.onPlaybackState(e.data);},\\n                  onError:function(e){SaitenWerk.onPlayerError(e.data);}", 1)
html = html.replace("function playVideo(){ if(player) player.playVideo(); }\n            function pauseVideo(){ if(player) player.pauseVideo(); }",
                    "function toggleVideo(){ if(player){ var state=player.getPlayerState(); if(state===1 || state===3) player.pauseVideo(); else player.playVideo(); } }", 1)
if "function toggleVideo()" not in html or "onPlaybackState(e.data)" not in html:
    raise SystemExit("FEHLER: YouTube-Toggle konnte nicht eingesetzt werden.")
s = s[:hstart] + html + s[hend:]

required = ["renderSongbookLines(lines, chordMap, rows, scroll)", "AKKORD JETZT: —", "window.toggleVideo", "onPlaybackState(e.data)", "function toggleVideo()"]
missing = [x for x in required if x not in s]
if missing: raise SystemExit("FEHLER: Validierung: " + ", ".join(missing))
if "val pause = button(" in show or "val play = button(" in show:
    raise SystemExit("FEHLER: getrennte Play/Pause-Buttons sind noch vorhanden.")
target.write_text(s, encoding="utf-8")
print("SONGBOOK VIDEO/Lyrics SYNC + CHORD INDICATOR + SINGLE PLAY/PAUSE: PASS")
