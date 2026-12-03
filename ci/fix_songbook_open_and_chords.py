#!/usr/bin/env python3
from pathlib import Path
import os
import re

root = Path(os.environ["PROJECT_DIR"])
target = root / "app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
if not target.is_file():
    raise SystemExit("FEHLER: IntelligentSongbook.kt fehlt.")
s = target.read_text(encoding="utf-8")

# Make the complete song card open its song and allow natural card height.
if "card.setOnClickListener { showSong(song) }" not in s:
    old = '''                val open = button("Song öffnen  ›").apply { tag = "saitenwerk-primary"; setOnClickListener { showSong(song) } }
                card.addView(open, LinearLayout.LayoutParams(-1, dp(44).toInt().toInt().toInt()).apply { topMargin = dp(12).toInt() })
                content.addView(card, LinearLayout.LayoutParams(-1, dp(150).toInt().toInt().toInt()).apply { bottomMargin = dp(9).toInt() })'''
    if old not in s:
        raise SystemExit("FEHLER: Songkarten-Aufbau nicht gefunden.")
    new = '''                val open = button("Song öffnen  ›").apply { tag = "saitenwerk-primary"; setOnClickListener { showSong(song) } }
                card.addView(open, LinearLayout.LayoutParams(-1, dp(44).toInt().toInt().toInt()).apply { topMargin = dp(12).toInt() })
                card.isClickable = true
                card.isFocusable = true
                card.setOnClickListener { showSong(song) }
                content.addView(card, LinearLayout.LayoutParams(-1, ViewGroup.LayoutParams.WRAP_CONTENT).apply { bottomMargin = dp(9).toInt() })'''
    s = s.replace(old, new, 1)

start = s.find("    private fun showSong(")
if start < 0:
    raise SystemExit("FEHLER: showSong() nicht gefunden.")
end = s.find("\n    private fun songbookSyncedYoutubeHtml", start)
if end < 0:
    raise SystemExit("FEHLER: Ende von showSong() nicht gefunden.")
show = s[start:end]

# Keep generic View rows because the shared renderer builds complete chord/lyric rows.
show = show.replace("val rows = mutableListOf<TextView>()", "val rows = mutableListOf<View>()", 1)
show = show.replace("        var status: TextView? = null\n", "        var status: TextView? = null\n        var chordIndicator: TextView? = null\n        var playPauseButton: Button? = null\n        var isPlaying = false\n", 1)

# Highlight the active lyric line and derive the active chord from its imported
# horizontal chord positions, interpolated across that line's video duration.
refresh_pattern = re.compile(r"        fun refreshRows\(\) \{.*?        \}\n\n        lateinit var scroll: ScrollView", re.S)
refresh_replacement = '''        fun refreshRows() {
            songbookActiveLine = activeLine
            rows.forEachIndexed { index, view ->
                view.setBackgroundColor(
                    if (index == activeLine) Color.rgb(73, 52, 34)
                    else Color.rgb(22, 24, 29)
                )
            }
        }

        lateinit var scroll: ScrollView'''
show, n = refresh_pattern.subn(refresh_replacement, show, count=1)
if n != 1:
    raise SystemExit("FEHLER: refreshRows-Block nicht gefunden.")

apply_pattern = re.compile(r"        fun applyVideoTime\(seconds: Double\) \{.*?        \}\n\n        val back", re.S)
apply_replacement = '''        fun applyVideoTime(seconds: Double) {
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

            var activeChord = ""
            if (best >= 0) {
                val positioned = Regex("""^\\[\\[CHORDS:([^]]+)]](.*)$""").matchEntire(lines[best])
                if (positioned != null) {
                    val lineStart = times.optDouble(best.toString(), seconds)
                    var lineEnd = lineStart + 4.0
                    for (i in best + 1 until lines.size) {
                        val next = times.optDouble(i.toString(), -1.0)
                        if (next > lineStart) { lineEnd = next; break }
                    }
                    val progress = ((seconds - lineStart) / (lineEnd - lineStart).coerceAtLeast(0.5)).coerceIn(0.0, 1.0)
                    var chosenPosition = -1.0
                    positioned.groupValues[1].split(",").forEach { entry ->
                        val parts = entry.split("@", limit = 2)
                        val chord = parts.firstOrNull().orEmpty().trim()
                        val position = parts.getOrNull(1)?.toDoubleOrNull() ?: 0.0
                        if (chord.isNotBlank() && position <= progress && position >= chosenPosition) {
                            activeChord = chord
                            chosenPosition = position
                        }
                    }
                    if (activeChord.isBlank()) {
                        activeChord = positioned.groupValues[1].substringBefore(",").substringBefore("@").trim()
                    }
                }
            }
            chordIndicator?.text = if (activeChord.isBlank()) "AKKORD JETZT: —" else "AKKORD JETZT:  $activeChord"
            chordIndicator?.setBackgroundColor(if (activeChord.isBlank()) Color.rgb(22, 31, 40) else Color.rgb(92, 59, 27))
            status?.text =
                if (times.length() > 0)
                    "Video " + "%.1f".format(java.util.Locale.US, seconds) + " s · " +
                        times.length() + " von " + lines.size + " Zeilen synchronisiert"
                else
                    "Noch keine Zeitmarken – automatische Synchronisierung wird versucht"
        }

        val back'''
show, n = apply_pattern.subn(apply_replacement, show, count=1)
if n != 1:
    raise SystemExit("FEHLER: applyVideoTime-Block nicht gefunden.")

# Receive actual YouTube player state so the single button always says Play or Pause.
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
                            isPlaying = state == 1
                            playPauseButton?.text = if (isPlaying) "Ⅱ  Pause" else "▶  Start"
                            if (isPlaying && activeLine < 0 && rows.isNotEmpty()) {
                                activeLine = 0
                                refreshRows()
                                if (autoScroll) scroll.post { scroll.smoothScrollTo(0, 0) }
                            }
                        }
                    }

                    @android.webkit.JavascriptInterface
                    fun onReady'''
if needle not in show:
    raise SystemExit("FEHLER: YouTube-JavaScript-Bridge nicht gefunden.")
show = show.replace(needle, repl, 1)

# Replace the two separate playback buttons with one toggle button.
controls_pattern = re.compile(r"        val controls = LinearLayout\(requireContext\(\)\)\.apply \{\n            orientation = LinearLayout\.HORIZONTAL\n        \}.*?        root\.addView\(controls\)", re.S)
controls_replacement = '''        chordIndicator = label("AKKORD JETZT: —", 16f, Color.rgb(255, 205, 135)).apply {
            gravity = android.view.Gravity.CENTER
            setPadding(dp(12), dp(10), dp(12), dp(10))
            background = android.graphics.drawable.GradientDrawable().apply {
                setColor(Color.rgb(22, 31, 40))
                cornerRadius = dp(14).toFloat()
                setStroke(dp(1), Color.rgb(139, 94, 58))
            }
        }
        root.addView(chordIndicator, LinearLayout.LayoutParams(-1, dp(48)).apply {
            topMargin = dp(8); bottomMargin = dp(8)
        })

        val controls = LinearLayout(requireContext()).apply {
            orientation = LinearLayout.HORIZONTAL
        }
        playPauseButton = button("▶  Start").apply {
            setOnClickListener {
                web?.evaluateJavascript("window.toggleVideo && window.toggleVideo();", null)
                if (web == null) {
                    status?.text = "Für dieses Lied ist kein YouTube-Video verknüpft."
                }
            }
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
        controls.addView(playPauseButton, LinearLayout.LayoutParams(0, dp(46), 1f))
        controls.addView(scrollToggle, LinearLayout.LayoutParams(0, dp(46), 1f))
        root.addView(controls)'''
show, n = controls_pattern.subn(controls_replacement, show, count=1)
if n != 1:
    raise SystemExit("FEHLER: Wiedergabesteuerung nicht gefunden.")

# Use the existing renderer: it strips [[CHORDS:...]] metadata and places chords above lyrics.
rows_block_pattern = re.compile(r"        lines\.forEachIndexed \{ index, line ->.*?        \}\n\n        if \(times\.length\(\) == 0", re.S)
rows_block_replacement = '''        renderSongbookLines(lines, org.json.JSONObject(), rows, scroll) { index ->
            activeLine = index
            refreshRows()
            if (index < rows.size) {
                scroll.smoothScrollTo(0, (rows[index].top - scroll.height / 3).coerceAtLeast(0))
            }
            web?.evaluateJavascript(
                "window.seekTo && window.seekTo(" + times.optDouble(index.toString(), 0.0) + ");",
                null
            )
        }

        if (times.length() == 0'''
show, n = rows_block_pattern.subn(rows_block_replacement, show, count=1)
if n != 1:
    raise SystemExit("FEHLER: Lyrics-Zeilenblock in showSong() nicht gefunden.")

s = s[:start] + show + s[end:]

# Add actual playback toggle and state callback to the embedded YouTube player.
html_start = s.find("    private fun songbookSyncedYoutubeHtml")
html_end = s.find("\n    private fun transposeChord", html_start)
if html_start < 0 or html_end < 0:
    raise SystemExit("FEHLER: YouTube-HTML-Funktion nicht gefunden.")
html = s[html_start:html_end]
html = html.replace(
    "onError:function(e){SaitenWerk.onPlayerError(e.data);}",
    "onStateChange:function(e){SaitenWerk.onPlaybackState(e.data);},\\n                  onError:function(e){SaitenWerk.onPlayerError(e.data);}",
    1
)
html = html.replace(
    "function playVideo(){ if(player) player.playVideo(); }\\n            function pauseVideo(){ if(player) player.pauseVideo(); }",
    "function toggleVideo(){ if(player){ var state=player.getPlayerState(); if(state===1 || state===3) player.pauseVideo(); else player.playVideo(); } }",
    1
)
if "function toggleVideo()" not in html or "onPlaybackState(e.data)" not in html:
    raise SystemExit("FEHLER: YouTube-Toggle konnte nicht eingesetzt werden.")
s = s[:html_start] + html + s[html_end:]

checks = [
    "renderSongbookLines(lines, org.json.JSONObject(), rows, scroll)",
    'chordIndicator = label("AKKORD JETZT: —"',
    'playPauseButton = button("▶  Start")',
    "window.toggleVideo && window.toggleVideo()",
    "function toggleVideo()",
    "onPlaybackState(e.data)",
]
missing = [x for x in checks if x not in s]
if missing:
    raise SystemExit("FEHLER: Validierung fehlgeschlagen: " + "; ".join(missing))
if "val pause = button(" in s or "val play = button(" in s:
    raise SystemExit("FEHLER: Doppelte Play/Pause-Steuerung ist noch vorhanden.")

target.write_text(s, encoding="utf-8")
print("SONGBOOK VIDEO SYNC + CHORD HIGHLIGHT + SINGLE PLAY/PAUSE: PASS")
