#!/usr/bin/env python3
"""Move Songbook stop control into the playback overlay and clarify mode labels."""
import os
from pathlib import Path

root = Path(os.environ["PROJECT_DIR"])
path = root / "app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
src = path.read_text(encoding="utf-8")

def replace_once(old, new, label):
    global src
    count = src.count(old)
    if count == 1:
        src = src.replace(old, new, 1)
    elif count == 0 and new in src:
        return
    else:
        raise SystemExit(f"{label}: expected exactly one anchor, found {count}")

# Add a dedicated, accessible stop icon to the floating player overlay.
replace_once(
'''        val overlayTabText = label("", 13f, Color.WHITE).apply {
            typeface = android.graphics.Typeface.MONOSPACE
            gravity = android.view.Gravity.CENTER
            setSingleLine(false)
            maxLines = 6
            setPadding(dp(3), dp(2), dp(3), dp(2))
            visibility = View.GONE
        }
        val overlayCard = LinearLayout(requireContext()).apply {''',
'''        val overlayTabText = label("", 13f, Color.WHITE).apply {
            typeface = android.graphics.Typeface.MONOSPACE
            gravity = android.view.Gravity.CENTER
            setSingleLine(false)
            maxLines = 6
            setPadding(dp(3), dp(2), dp(3), dp(2))
            visibility = View.GONE
        }
        val overlayStopButton = label("■", 22f, Color.WHITE).apply {
            gravity = android.view.Gravity.CENTER
            contentDescription = "Wiedergabe stoppen"
            isClickable = true
            isFocusable = true
            minWidth = dp(48)
            minHeight = dp(48)
            background = android.graphics.drawable.GradientDrawable().apply {
                shape = android.graphics.drawable.GradientDrawable.OVAL
                setColor(Color.rgb(151, 66, 54))
                setStroke(dp(1), Color.rgb(224, 157, 91))
            }
            visibility = View.GONE
        }
        val overlayCard = LinearLayout(requireContext()).apply {''',
"overlay stop icon view")

replace_once(
'''        overlayCard.addView(overlayTabText, LinearLayout.LayoutParams(-1, ViewGroup.LayoutParams.WRAP_CONTENT))
        val overlayFrame = FrameLayout(requireContext()).apply {''',
'''        overlayCard.addView(overlayTabText, LinearLayout.LayoutParams(-1, ViewGroup.LayoutParams.WRAP_CONTENT))
        overlayCard.addView(overlayStopButton, LinearLayout.LayoutParams(dp(48), dp(48)).apply {
            topMargin = dp(8)
        })
        val overlayFrame = FrameLayout(requireContext()).apply {''',
"overlay stop icon placement")

replace_once(
'''            isFocusable = false
            isTouchable = false
            isOutsideTouchable = false''',
'''            isFocusable = false
            isTouchable = true
            isOutsideTouchable = false''',
"make overlay controls tappable")

replace_once(
'''        fun showPlaybackOverlay() {
            refreshPlaybackOverlay()
            if (!playbackOverlay.isShowing && root.windowToken != null) {''',
'''        fun showPlaybackOverlay() {
            refreshPlaybackOverlay()
            overlayStopButton.visibility = View.VISIBLE
            if (!playbackOverlay.isShowing && root.windowToken != null) {''',
"show stop icon with overlay")

replace_once(
'''        fun hidePlaybackOverlay() {
            if (playbackOverlay.isShowing) playbackOverlay.dismiss()
        }''',
'''        fun hidePlaybackOverlay() {
            overlayStopButton.visibility = View.GONE
            if (playbackOverlay.isShowing) playbackOverlay.dismiss()
        }''',
"hide stop icon with overlay")

# Clear, descriptive playback mode labels. The original score mode remains explicit.
replace_once('''        val localPlayButton = button("▶  Akkordbegleitung")
        val localStopButton = button("■  Stopp")''',
'''        val localPlayButton = button("▶  Gitarrenbegleitung")''',
"remove bottom stop button and rename accompaniment")
replace_once('''        val localSingAlongButton = if (hasSingAlongChords) button("♪  Gesang mit Akkorden") else null
        val songControlButtons = listOfNotNull(localPlayButton, localMelodyButton, localSingAlongButton, localStopButton)''',
'''        val localSingAlongButton = if (hasSingAlongChords) button("♫  Gesang begleiten") else null
        val songControlButtons = listOfNotNull(localPlayButton, localMelodyButton, localSingAlongButton)''',
"rename singalong and remove stop from button row")

# Update all state labels to match the button names.
src = src.replace('localSingAlongButton?.text = "♪  Gesang mit Akkorden"', 'localSingAlongButton?.text = "♫  Gesang begleiten"')
src = src.replace('localSingAlongButton?.text = "♪  Gesang mit Akkorden"', 'localSingAlongButton?.text = "♫  Gesang begleiten"')
src = src.replace('localPlayButton.text = if (reset) "▶  Start" else "▶  Fortsetzen"', 'localPlayButton.text = if (reset) "▶  Gitarrenbegleitung" else "▶  Fortsetzen"')
src = src.replace('localPlayButton.text = "↻  Erneut abspielen"', 'localPlayButton.text = "↻  Gitarrenbegleitung erneut"')
src = src.replace('localPlayButton.text = "…  Bereite vor"', 'localPlayButton.text = "…  Bereite vor"')
src = src.replace('localPlayButton.text = "Ⅱ  Pause"', 'localPlayButton.text = "Ⅱ  Pause"')
src = src.replace('singAlongButton.text = "…  Akkorde zum Gesang"', 'singAlongButton.text = "…  Gesangsbegleitung"')
src = src.replace('singAlongButton.text = "Ⅱ  Gesang mit Akkorden"', 'singAlongButton.text = "Ⅱ  Pause"')

# Remove the old dedicated stop-button listener.
replace_once(
'''        localStopButton.setOnClickListener {
            pauseLocalPlayback(reset = true)
            melodyToken++
            melodyHandler.removeCallbacksAndMessages(null)
            GuitarAudioEngine.stopAll()
            localMelodyButton?.text = "♪  Originalmelodie zupfen"
        }
''',
'',
"remove old bottom stop listener")

# The overlay stop action stops local accompaniment, sing-along, original melody and YouTube.
replace_once(
'''            if (reset) status?.text = "Gitarren-Playback gestoppt."
        }
        fun scheduleLocalBeat(token: Int) {''',
'''            if (reset) status?.text = "Wiedergabe gestoppt."
        }
        fun stopSongPlaybackFromOverlay() {
            melodyToken++
            melodyHandler.removeCallbacksAndMessages(null)
            pauseLocalPlayback(reset = true)
            GuitarAudioEngine.stopAll()
            web?.evaluateJavascript(
                "if(window.pauseVideo){window.pauseVideo();} else if(window.player && player.pauseVideo){player.pauseVideo();}",
                null
            )
            localMelodyButton?.isEnabled = true
            localMelodyButton?.text = "♪  Originalmelodie zupfen"
            localSingAlongButton?.isEnabled = true
            localSingAlongButton?.text = "♫  Gesang begleiten"
            localPlayButton.isEnabled = true
            localPlayButton.text = "▶  Gitarrenbegleitung"
            playPauseButton?.text = "▶  Start"
            status?.text = "Wiedergabe gestoppt."
        }
        overlayStopButton.setOnClickListener { stopSongPlaybackFromOverlay() }
        fun scheduleLocalBeat(token: Int) {''',
"wire overlay stop action")

# Consistent sing-along state label when it is prepared and playing.
src = src.replace('singAlongButton.text = "Ⅱ  Gesang mit Akkorden"', 'singAlongButton.text = "Ⅱ  Pause"')

# Guard against regressions: no lower stop button, a live overlay stop action exists.
checks = {
    "bottom stop button removed": "localStopButton" not in src,
    "three named playback modes": 'button("▶  Gitarrenbegleitung")' in src and
        'button("♪  Originalmelodie zupfen")' in src and 'button("♫  Gesang begleiten")' in src,
    "stop icon in overlay": 'label("■", 22f, Color.WHITE)' in src and "overlayCard.addView(overlayStopButton" in src,
    "overlay accepts taps": "isTouchable = true" in src,
    "stop icon only during overlay": "overlayStopButton.visibility = View.VISIBLE" in src and
        "overlayStopButton.visibility = View.GONE" in src,
    "stop action wired": "overlayStopButton.setOnClickListener { stopSongPlaybackFromOverlay() }" in src,
    "stops melody callbacks": "melodyHandler.removeCallbacksAndMessages(null)" in src and
        "fun stopSongPlaybackFromOverlay()" in src,
    "stops YouTube playback": "window.pauseVideo()" in src,
    "no stale old singalong label": "Gesang mit Akkorden" not in src,
}
failed = [name for name, ok in checks.items() if not ok]
if failed:
    raise SystemExit("SONGBOOK PLAYBACK CONTROLS VALIDATION FAILED: " + ", ".join(failed))

path.write_text(src, encoding="utf-8")
print("SONGBOOK PLAYBACK CONTROLS: PASS – three clear mode buttons; stop action moved to tappable overlay icon.")
