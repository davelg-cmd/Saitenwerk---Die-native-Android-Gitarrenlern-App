#!/usr/bin/env python3
"""Blur the complete Songbook background during playback and glow the live HUD orange."""
import os
from pathlib import Path

root = Path(os.environ["PROJECT_DIR"])
path = root / "app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
src = path.read_text(encoding="utf-8")

def replace_once(old: str, new: str, label: str) -> None:
    global src
    count = src.count(old)
    if count == 1:
        src = src.replace(old, new, 1)
    elif count == 0 and new in src:
        return
    else:
        raise SystemExit(f"{label}: expected exactly one anchor, found {count}")

# Warm Saitenwerk copper-orange chord with a soft halo.
replace_once(
'''        val overlayChordText = label("—", 25f, Color.rgb(255, 205, 135)).apply {
            gravity = android.view.Gravity.CENTER
            setTypeface(typeface, android.graphics.Typeface.BOLD)
            setPadding(dp(8), dp(1), dp(8), dp(1))
        }''',
'''        val overlayChordText = label("—", 25f, Color.rgb(255, 157, 70)).apply {
            gravity = android.view.Gravity.CENTER
            setTypeface(typeface, android.graphics.Typeface.BOLD)
            setShadowLayer(dp(13).toFloat(), 0f, 0f, Color.rgb(255, 112, 28))
            setPadding(dp(8), dp(1), dp(8), dp(1))
        }'''.replace("seventy","70"),
"orange glowing current chord")

# Lyrics are orange too, with sufficient contrast and a restrained glow.
replace_once(
'''        val overlayLyricText = label("Liedtext wird geladen …", 16f, Color.WHITE).apply {
            gravity = android.view.Gravity.CENTER
            maxLines = 2
            ellipsize = android.text.TextUtils.TruncateAt.END
            setPadding(dp(8), dp(3), dp(8), dp(2))
        }''',
'''        val overlayLyricText = label("Liedtext wird geladen …", 16f, Color.rgb(255, 177, 105)).apply {
            gravity = android.view.Gravity.CENTER
            maxLines = 2
            ellipsize = android.text.TextUtils.TruncateAt.END
            setShadowLayer(dp(9).toFloat(), 0f, 0f, Color.rgb(226, 105, 28))
            setPadding(dp(8), dp(3), dp(8), dp(2))
        }''',
"orange glowing lyrics")

# The previous stop-control step creates a transparent copper square.
# Shift the glyph itself to the requested brighter orange and strengthen its halo.
replace_once(
'''        val overlayStopButton = label("■", 24f, Color.rgb(224, 157, 91)).apply {
            gravity = android.view.Gravity.CENTER
            contentDescription = "Wiedergabe stoppen"
            isClickable = true
            isFocusable = true
            minWidth = dp(48)
            minHeight = dp(48)
            // Keep a generous touch target, but show only the copper stop square.
            background = android.graphics.drawable.ColorDrawable(Color.TRANSPARENT)
            setShadowLayer(9f, 0f, 0f, Color.argb(190, 224, 157, 91))
            alpha = 0.96f
            visibility = View.GONE
        }''',
'''        val overlayStopButton = label("■", 24f, Color.rgb(255, 145, 55)).apply {
            gravity = android.view.Gravity.CENTER
            contentDescription = "Wiedergabe stoppen"
            isClickable = true
            isFocusable = true
            minWidth = dp(48)
            minHeight = dp(48)
            // Keep a generous touch target, but show only the orange stop square.
            background = android.graphics.drawable.ColorDrawable(Color.TRANSPARENT)
            setShadowLayer(dp(12).toFloat(), 0f, 0f, Color.rgb(255, 104, 24))
            alpha = 0.96f
            visibility = View.GONE
        }''',
"orange stop square and glow")

# Blur the actual Songbook root behind the floating playback overlay.
blur_function = '''        fun setSongbookPlaybackBackgroundBlur(enabled: Boolean) {
            if (android.os.Build.VERSION.SDK_INT >= android.os.Build.VERSION_CODES.S) {
                root.setRenderEffect(
                    if (enabled) android.graphics.RenderEffect.createBlurEffect(
                        dp(15).toFloat(), dp(15).toFloat(), android.graphics.Shader.TileMode.CLAMP
                    ) else null
                )
            }
        }

'''
replace_once(
'''            refreshPlaybackOverlay()
            overlayStopButton.visibility = View.VISIBLE''',
'''            refreshPlaybackOverlay()
            setSongbookPlaybackBackgroundBlur(true)
            overlayStopButton.visibility = View.VISIBLE''',
"activate full app background blur")
replace_once(
'''        fun hidePlaybackOverlay() {
            overlayStopButton.visibility = View.GONE
            if (playbackOverlay.isShowing) playbackOverlay.dismiss()
        }''',
'''        fun hidePlaybackOverlay() {
            setSongbookPlaybackBackgroundBlur(false)
            overlayStopButton.visibility = View.GONE
            if (playbackOverlay.isShowing) playbackOverlay.dismiss()
        }''',
"clear full app background blur")
replace_once(
'''        fun showPlaybackOverlay() {''',
blur_function + '''        fun showPlaybackOverlay() {''',
"background blur helper")


# Expand the transparent playback window to the complete display.
replace_once(
'''        val overlayCard = LinearLayout(requireContext()).apply {
            orientation = LinearLayout.VERTICAL
            gravity = android.view.Gravity.CENTER
            setPadding(dp(12), dp(8), dp(12), dp(8))
            background = android.graphics.drawable.GradientDrawable().apply {
                setColor(Color.argb(244, 18, 25, 32))
                cornerRadius = dp(15).toFloat()
                setStroke(dp(1), Color.rgb(164, 112, 67))
            }
        }''',
'''        val overlayCard = LinearLayout(requireContext()).apply {
            orientation = LinearLayout.VERTICAL
            gravity = android.view.Gravity.CENTER
            setPadding(dp(22), dp(24), dp(22), dp(24))
            background = android.graphics.drawable.ColorDrawable(Color.TRANSPARENT)
        }''',
"transparent full-screen overlay surface")
replace_once(
'''        val overlayFrame = FrameLayout(requireContext()).apply {
            setPadding(dp(14), 0, dp(14), 0)
            addView(overlayCard, FrameLayout.LayoutParams(-1, ViewGroup.LayoutParams.WRAP_CONTENT))
        }
        val playbackOverlay = android.widget.PopupWindow(
            overlayFrame, ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT, false
        ).apply {''',
'''        val overlayFrame = FrameLayout(requireContext()).apply {
            setBackgroundColor(Color.TRANSPARENT)
            addView(overlayCard, FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT,
                android.view.Gravity.CENTER
            ))
        }
        val playbackOverlay = android.widget.PopupWindow(
            overlayFrame, ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT, false
        ).apply {''',
"full-screen transparent popup dimensions")
replace_once(
'''                playbackOverlay.showAtLocation(
                    root, android.view.Gravity.BOTTOM or android.view.Gravity.CENTER_HORIZONTAL, 0, dp(88)
                )
            } else if (playbackOverlay.isShowing) {
                playbackOverlay.update(0, dp(88), ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT)
            }''',
'''                playbackOverlay.showAtLocation(root, android.view.Gravity.FILL, 0, 0)
            } else if (playbackOverlay.isShowing) {
                playbackOverlay.update(0, 0, ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT)
            }''',
"show and update full-screen overlay")

replace_once(
'''        val overlayTabText = label("", 13f, Color.WHITE).apply {
            typeface = android.graphics.Typeface.MONOSPACE
            gravity = android.view.Gravity.CENTER
            setSingleLine(false)
            maxLines = 6
            setPadding(dp(3), dp(2), dp(3), dp(2))
            visibility = View.GONE
        }''',
'''        val overlayTabText = label("", 13f, Color.rgb(255, 190, 130)).apply {
            typeface = android.graphics.Typeface.MONOSPACE
            gravity = android.view.Gravity.CENTER
            setSingleLine(false)
            maxLines = 6
            setPadding(dp(3), dp(2), dp(3), dp(2))
            visibility = View.GONE
        }
        val overlayFretboard = SongbookMelodyFretboard(requireContext()).apply {
            visibility = View.GONE
        }''',
"add live melody fretboard")
replace_once(
'''        overlayCard.addView(overlayLyricText, LinearLayout.LayoutParams(-1, ViewGroup.LayoutParams.WRAP_CONTENT))
        overlayCard.addView(overlayTabText, LinearLayout.LayoutParams(-1, ViewGroup.LayoutParams.WRAP_CONTENT))''',
'''        overlayCard.addView(overlayLyricText, LinearLayout.LayoutParams(-1, ViewGroup.LayoutParams.WRAP_CONTENT))
        overlayCard.addView(overlayFretboard, LinearLayout.LayoutParams(-1, dp(142)))
        overlayCard.addView(overlayTabText, LinearLayout.LayoutParams(-1, ViewGroup.LayoutParams.WRAP_CONTENT))''',
"place fretboard and tabs in overlay")
replace_once(
'''                        note != null -> note.fret.toString().padEnd(3, '-')
                        sustained != null -> "==="''',
'''                        note != null -> if ((note.startBeat * 2.0 + 0.5).toInt() == currentUnit) "[${note.fret}]".padEnd(3, '-') else note.fret.toString().padEnd(3, '-')
                        sustained != null -> "==="''',
"highlight currently played tablature note")
replace_once(
'''                overlayPatternText.visibility = View.GONE
                overlayChordText.visibility = View.GONE
                overlayLyricText.visibility = View.GONE
                overlayTabText.visibility = View.VISIBLE
                overlayTabText.text = overlayTabScore?.let { renderOriginalTabWindow(it, tabBeat) }
                    ?: "Keine geprüfte Tabulatur verfügbar."
                return
            }
            overlayTabText.visibility = View.GONE''',
'''                overlayPatternText.visibility = View.GONE
                overlayChordText.visibility = View.GONE
                overlayLyricText.visibility = View.GONE
                overlayFretboard.visibility = View.VISIBLE
                overlayTabText.visibility = View.VISIBLE
                val score = overlayTabScore
                val activeNote = score?.notes?.lastOrNull { it.startBeat <= tabBeat }
                    ?: score?.notes?.firstOrNull()
                overlayFretboard.setNote(activeNote?.stringIndex ?: -1, activeNote?.fret ?: -1)
                overlayTabText.text = score?.let { renderOriginalTabWindow(it, tabBeat) }
                    ?: "Keine geprüfte Tabulatur verfügbar."
                return
            }
            overlayFretboard.visibility = View.GONE
            overlayTabText.visibility = View.GONE''',
"show live guitar fingering and matching tabs for original melody")

replace_once(
'''private class SimpleTextWatcher(val changed:(String)->Unit): android.text.TextWatcher {''',
'''private class SongbookMelodyFretboard(context: Context) : View(context) {
    private val paint = android.graphics.Paint(android.graphics.Paint.ANTI_ALIAS_FLAG)
    private var activeString = -1
    private var activeFret = -1

    fun setNote(stringIndex: Int, fret: Int) {
        if (activeString != stringIndex || activeFret != fret) {
            activeString = stringIndex
            activeFret = fret
            invalidate()
        }
    }

    override fun onDraw(canvas: android.graphics.Canvas) {
        super.onDraw(canvas)
        val left = width * 0.16f
        val right = width * 0.94f
        val top = height * 0.17f
        val bottom = height * 0.78f
        val fretCount = 5
        val fretWidth = (right - left) / fretCount
        val stringGap = (bottom - top) / 5f
        val firstFret = if (activeFret > fretCount) ((activeFret - 1) / fretCount) * fretCount + 1 else 1

        paint.style = android.graphics.Paint.Style.STROKE
        paint.strokeWidth = dp(1).toFloat()
        paint.color = Color.rgb(190, 155, 119)
        for (string in 0..5) {
            val y = bottom - string * stringGap
            paint.strokeWidth = dp(if (string == 0 || string == 5) 2 else 1).toFloat()
            canvas.drawLine(left, y, right, y, paint)
        }
        for (fret in 0..fretCount) {
            val x = left + fret * fretWidth
            paint.strokeWidth = dp(if (fret == 0) 3 else 1).toFloat()
            canvas.drawLine(x, top, x, bottom, paint)
        }

        paint.style = android.graphics.Paint.Style.FILL
        paint.textSize = dp(10).toFloat()
        paint.textAlign = android.graphics.Paint.Align.CENTER
        paint.color = Color.rgb(255, 190, 130)
        for (string in 5 downTo 0) {
            val y = bottom - string * stringGap + dp(3)
            canvas.drawText(listOf("E", "A", "D", "G", "B", "e")[string], left - dp(13), y, paint)
        }
        if (activeString in 0..5 && activeFret >= 0) {
            val x = if (activeFret == 0) left else left + (activeFret - firstFret + 0.5f) * fretWidth
            val y = bottom - activeString * stringGap
            if (x in left..right) {
                paint.color = Color.rgb(255, 145, 55)
                paint.setShadowLayer(dp(9).toFloat(), 0f, 0f, Color.rgb(255, 104, 24))
                canvas.drawCircle(x, y, dp(9).toFloat(), paint)
                paint.clearShadowLayer()
                paint.color = Color.WHITE
                paint.textSize = dp(10).toFloat()
                canvas.drawText(activeFret.toString(), x, y + dp(3), paint)
            }
        }
        paint.color = Color.rgb(255, 190, 130)
        paint.textSize = dp(10).toFloat()
        paint.textAlign = android.graphics.Paint.Align.CENTER
        canvas.drawText(
            if (activeFret >= 0) "AKTUELLER TON · BUND $activeFret" else "GITARREN-GRIFFBILD",
            width / 2f, height - dp(3).toFloat(), paint
        )
    }

    private fun dp(value: Int): Int = (value * resources.displayMetrics.density).toInt()
}

private class SimpleTextWatcher(val changed:(String)->Unit): android.text.TextWatcher {''',
"add live fretboard renderer")


# Rebuild the accompaniment overlay as a full-height, vertically balanced stage:
# pattern at the top, a large chord diagram, and a multi-line animated lyric viewport.
replace_once(
'''        val overlayLyricText = label("Liedtext wird geladen …", 16f, Color.rgb(255, 177, 105)).apply {
            gravity = android.view.Gravity.CENTER
            maxLines = 2
            ellipsize = android.text.TextUtils.TruncateAt.END
            setShadowLayer(dp(9).toFloat(), 0f, 0f, Color.rgb(226, 105, 28))
            setPadding(dp(8), dp(3), dp(8), dp(2))
        }''',
'''        val overlayLyricText = label("Liedtext wird geladen …", 16f, Color.rgb(255, 177, 105)).apply {
            gravity = android.view.Gravity.CENTER
            maxLines = 2
            ellipsize = android.text.TextUtils.TruncateAt.END
            setShadowLayer(dp(9).toFloat(), 0f, 0f, Color.rgb(226, 105, 28))
            setPadding(dp(8), dp(3), dp(8), dp(2))
        }
        val overlayChordDiagram = SongbookChordDiagram(requireContext())
        val overlayLyricStack = LinearLayout(requireContext()).apply {
            orientation = LinearLayout.VERTICAL
            gravity = android.view.Gravity.CENTER
            setPadding(dp(8), dp(12), dp(8), dp(12))
        }
        val overlayLyricScroller = android.widget.ScrollView(requireContext()).apply {
            isFillViewport = true
            clipToPadding = false
            overScrollMode = View.OVER_SCROLL_NEVER
            addView(overlayLyricStack, android.widget.FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT
            ))
        }
        val overlayLyricViews = mutableListOf<TextView>()
        var lastOverlayLyricIndex = -1''',
"create multi-line animated lyric viewport")
replace_once(
'''        overlayCard.addView(overlayPatternText, LinearLayout.LayoutParams(-1, ViewGroup.LayoutParams.WRAP_CONTENT))
        overlayCard.addView(overlayChordText, LinearLayout.LayoutParams(-1, ViewGroup.LayoutParams.WRAP_CONTENT))
        overlayCard.addView(overlayLyricText, LinearLayout.LayoutParams(-1, ViewGroup.LayoutParams.WRAP_CONTENT))
        overlayCard.addView(overlayFretboard, LinearLayout.LayoutParams(-1, dp(142)))
        overlayCard.addView(overlayTabText, LinearLayout.LayoutParams(-1, ViewGroup.LayoutParams.WRAP_CONTENT))
        overlayCard.addView(overlayStopButton, LinearLayout.LayoutParams(dp(48), dp(48)).apply {
            topMargin = dp(8)
        })''',
'''        overlayCard.addView(overlayPatternText, LinearLayout.LayoutParams(-1, dp(48)))
        overlayCard.addView(overlayChordText, LinearLayout.LayoutParams(-1, dp(44)))
        overlayCard.addView(overlayChordDiagram, LinearLayout.LayoutParams(-1, dp(190)))
        overlayCard.addView(overlayLyricScroller, LinearLayout.LayoutParams(
            -1, 0, 1f
        ).apply {
            topMargin = dp(8)
            bottomMargin = dp(8)
        })
        overlayCard.addView(overlayFretboard, LinearLayout.LayoutParams(-1, dp(142)))
        overlayCard.addView(overlayTabText, LinearLayout.LayoutParams(-1, ViewGroup.LayoutParams.WRAP_CONTENT))
        overlayCard.addView(overlayStopButton, LinearLayout.LayoutParams(dp(58), dp(58)).apply {
            topMargin = dp(8)
            bottomMargin = dp(4)
        })''',
"full-height vertical playback hierarchy")
replace_once(
'''            val index = activeLine.takeIf { it in lines.indices } ?: 0
            val lyric = lines.getOrNull(index).orEmpty()
                .let { line -> if (line.startsWith("[[CHORDS:")) line.substringAfter("]]") else line }.trim()
            val chordFromPlayer = currentChord.text.toString().substringAfter(":").trim()
            val chordFromMap = chordMap.optString(index.toString(), "").split("·")
                .firstOrNull()?.trim().orEmpty()
            overlayChordText.text = (chordFromPlayer.takeIf { it.isNotBlank() && it != "—" }
                ?: chordFromMap).ifBlank { "—" }
            overlayLyricText.text = lyric.ifBlank { song.title }
            overlayPatternText.text = overlayPatternLabel''',
'''            val index = activeLine.takeIf { it in lines.indices } ?: 0
            val chordFromPlayer = currentChord.text.toString().substringAfter(":").trim()
            val chordFromMap = chordMap.optString(index.toString(), "").split("·")
                .firstOrNull()?.trim().orEmpty()
            val chordName = (chordFromPlayer.takeIf { it.isNotBlank() && it != "—" }
                ?: chordFromMap).ifBlank { "—" }
            overlayChordText.text = chordName
            overlayChordDiagram.setChord(chordName)
            overlayPatternText.text = overlayPatternLabel

            if (overlayLyricViews.size != lines.size) {
                overlayLyricStack.removeAllViews()
                overlayLyricViews.clear()
                lines.forEach { rawLine ->
                    val cleanLine = rawLine.let {
                        if (it.startsWith("[[CHORDS:")) it.substringAfter("]]") else it
                    }.trim().ifBlank { " " }
                    val lineView = label(cleanLine, 20f, Color.rgb(255, 190, 130)).apply {
                        gravity = android.view.Gravity.CENTER
                        maxLines = 3
                        setPadding(dp(8), dp(12), dp(8), dp(12))
                        setTypeface(typeface, android.graphics.Typeface.NORMAL)
                    }
                    overlayLyricViews.add(lineView)
                    overlayLyricStack.addView(lineView, LinearLayout.LayoutParams(
                        ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT
                    ))
                }
            }
            overlayLyricViews.forEachIndexed { lineIndex, lineView ->
                val distance = kotlin.math.abs(lineIndex - index)
                if (lineIndex == index) {
                    lineView.setTextColor(Color.rgb(255, 151,  sixtyFive))
                    lineView.setTypeface(lineView.typeface, android.graphics.Typeface.BOLD)
                    lineView.setShadowLayer(dp(13).toFloat(), 0f, 0f, Color.rgb(255, 105, 24))
                    lineView.alpha = 1f
                } else {
                    lineView.setTextColor(Color.rgb(255, 190, 130))
                    lineView.setTypeface(lineView.typeface, android.graphics.Typeface.NORMAL)
                    lineView.setShadowLayer(0f, 0f, 0f, Color.TRANSPARENT)
                    lineView.alpha = if (lineIndex < index) (0.48f - distance * 0.075f).coerceAtLeast(0.10f)
                        else (0.34f - distance * 0.035f).coerceAtLeast(0.16f)
                }
                if (lineIndex == index && lastOverlayLyricIndex != index) {
                    lineView.translationY = dp(24).toFloat()
                    lineView.animate().alpha(1f).translationY(0f).setDuration(420L).start()
                }
            }
            if (lastOverlayLyricIndex != index) {
                lastOverlayLyricIndex = index
                overlayLyricScroller.post {
                    val current = overlayLyricViews.getOrNull(index)
                    if (current != null) {
                        val targetY = (current.top - (overlayLyricScroller.height - current.height) / 2)
                            .coerceAtLeast(0)
                        overlayLyricScroller.smoothScrollTo(0, targetY)
                    }
                }
            }'''.replace("sixtyFive","65"),
"animate and scroll current lyric line")
replace_once(
'''                overlayPatternText.visibility = View.GONE
                overlayChordText.visibility = View.GONE
                overlayLyricText.visibility = View.GONE
                overlayFretboard.visibility = View.VISIBLE''',
'''                overlayPatternText.visibility = View.GONE
                overlayChordText.visibility = View.GONE
                overlayChordDiagram.visibility = View.GONE
                overlayLyricScroller.visibility = View.GONE
                overlayLyricText.visibility = View.GONE
                overlayFretboard.visibility = View.VISIBLE''',
"hide accompaniment stack for original melody mode")
replace_once(
'''            overlayChordText.visibility = View.VISIBLE
            overlayLyricText.visibility = View.VISIBLE
            overlayPatternText.visibility = View.VISIBLE''',
'''            overlayChordText.visibility = View.VISIBLE
            overlayChordDiagram.visibility = View.VISIBLE
            overlayLyricScroller.visibility = View.VISIBLE
            overlayLyricText.visibility = View.GONE
            overlayPatternText.visibility = View.VISIBLE''',
"show accompaniment stack")

checks = {
    "transparent fullscreen overlay": "ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT, false" in src and "android.view.Gravity.FILL" in src and "ColorDrawable(Color.TRANSPARENT)" in src,
    "full-screen overlay has no opaque card": "setColor(Color.argb(244, 18, 25, 32))" not in src,
    "original melody displays fretboard": "SongbookMelodyFretboard(requireContext())" in src and "overlayFretboard.setNote" in src,
    "original melody displays live tablature": "renderOriginalTabWindow(it, tabBeat)" in src and 'if ((note.startBeat * 2.0 + 0.5).toInt() == currentUnit) "[${note.fret}]"' in src,
    "fretboard renderer exists": "private class SongbookMelodyFretboard" in src,
}
failed = [name for name, ok in checks.items() if not ok]
if failed:
    raise SystemExit("SONGBOOK FULLSCREEN TAB/FRETBOARD VALIDATION FAILED: " + ", ".join(failed))

checks = {
    "current chord orange glow": "setShadowLayer(dp(13).toFloat()" in src,
    "lyrics orange glow": "Color.rgb(255, 177, 105)" in src and "setShadowLayer(dp(9).toFloat()" in src,
    "stop square orange glow": 'label("■", 24f, Color.rgb(255, 145, 55))' in src and "setShadowLayer(dp(12).toFloat()" in src,
    "stop surface remains transparent": "ColorDrawable(Color.TRANSPARENT)" in src and "GradientDrawable.OVAL" not in src,
    "background blur enabled": "setSongbookPlaybackBackgroundBlur(true)" in src,
    "background blur cleared": "setSongbookPlaybackBackgroundBlur(false)" in src,
    "Android 12+ render blur": "RenderEffect.createBlurEffect" in src and "Build.VERSION_CODES.S" in src,
}
failed = [name for name, ok in checks.items() if not ok]
if failed:
    raise SystemExit("SONGBOOK ORANGE BLUR OVERLAY VALIDATION FAILED: " + ", ".join(failed))

path.write_text(src, encoding="utf-8")
print("SONGBOOK ORANGE BLUR OVERLAY: PASS – full app background blur; current chord, lyrics and stop square glow copper-orange.")
