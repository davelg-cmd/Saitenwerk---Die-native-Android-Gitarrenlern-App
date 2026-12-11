#!/usr/bin/env python3
"""Center the live chord and lyric line in the full-screen Songbook playback overlay."""
import os
from pathlib import Path
root = Path(os.environ["PROJECT_DIR"])
path = root / "app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
src = path.read_text(encoding="utf-8")
def replace_once(old: str, new: str, label: str) -> None:
    global src
    count = src.count(old)
    if count == 1: src = src.replace(old, new, 1)
    elif count == 0 and new in src: return
    else: raise SystemExit(f"{label}: expected exactly one anchor, found {count}")

replace_once(
'''        val overlayChordDiagram = SongbookChordDiagram(requireContext())
        val overlayLyricStack = LinearLayout(requireContext()).apply {''',
'''        val overlayChordTimeline = buildList<KaraokeChord> {
            lines.forEachIndexed { lineIndex, line ->
                val positioned = karaokeChords.filter { it.line == lineIndex }
                if (positioned.isNotEmpty()) addAll(positioned) else {
                    val tagged = Regex("""^\\[\\[CHORDS:([^]]+)]]""").find(line)
                        ?.groupValues?.getOrNull(1)?.split(",")
                        ?.map { it.substringBefore("@").trim() }?.filter { it.isNotBlank() }.orEmpty()
                    val mapped = chordMap.optString(lineIndex.toString(), "").split("·").map { it.trim() }.filter { it.isNotBlank() }
                    val names = tagged.ifEmpty { mapped }.ifEmpty {
                        if (song.chords.isNotEmpty()) listOf(song.chords[(lineIndex / 2).coerceAtMost(song.chords.lastIndex)]) else emptyList()
                    }
                    names.forEachIndexed { i, name -> add(KaraokeChord(lineIndex, i.toFloat() / names.size.coerceAtLeast(1), name)) }
                }
            }
        }.sortedWith(compareBy<KaraokeChord> { it.line }.thenBy { it.position })
        val overlayChordCarousel = FrameLayout(requireContext()).apply {
            clipChildren = true; clipToPadding = true; setPadding(0, dp(4), 0, dp(4))
        }
        val overlayChordViews = (0 until 5).map { slot ->
            label("", if (slot == 2) 30f else if (kotlin.math.abs(slot - 2) == 1) 22f else 17f, Color.rgb(255, 190, 130)).apply {
                gravity = android.view.Gravity.CENTER; maxLines = 1
                ellipsize = android.text.TextUtils.TruncateAt.END
                setPadding(dp(4), dp(4), dp(4), dp(4))
                overlayChordCarousel.addView(this, FrameLayout.LayoutParams(if (slot == 2) dp(164) else dp(126), dp(72), android.view.Gravity.CENTER))
            }
        }
        var lastOverlayChordIndex = -1
        var overlayPlaybackSeconds = 0.0
        val overlayLyricStack = LinearLayout(requireContext()).apply {''',
"create centered chord timeline")

replace_once(
'''        val overlayLyricViews = mutableListOf<TextView>()
        var lastOverlayLyricIndex = -1''',
'''        val overlayLyricViews = mutableListOf<TextView>()
        var lastOverlayLyricIndex = -1 // SAITENWERK_CENTERED_LYRIC_SAFE_PADDING_V1
        overlayLyricScroller.viewTreeObserver.addOnGlobalLayoutListener {
            if (overlayLyricScroller.height > 0 && overlayLyricViews.isNotEmpty()) {
                val topSpace = (overlayLyricScroller.height / 2 - overlayLyricViews.first().height / 2).coerceAtLeast(dp(12))
                val bottomSpace = (overlayLyricScroller.height / 2 - overlayLyricViews.last().height / 2).coerceAtLeast(dp(12))
                if (overlayLyricStack.paddingTop != topSpace || overlayLyricStack.paddingBottom != bottomSpace)
                    overlayLyricStack.setPadding(dp(8), topSpace, dp(8), bottomSpace)
            }
        }''',
"center first and last lyric rows")

replace_once(
"        val overlayChordText = label(\"—\", 25f, Color.rgb(255, 157, 70)).apply {\n"
"            gravity = android.view.Gravity.CENTER\n"
"            setTypeface(typeface, android.graphics.Typeface.BOLD)\n"
"            setShadowLayer(dp(13).toFloat(), 0f, 0f, Color.rgb(255, 112, 28))\n"
"            setPadding(dp(8), dp(1), dp(8), dp(1))\n"
"        }\n", "", "remove obsolete single chord label")

replace_once(
'''        overlayCard.addView(overlayPatternText, LinearLayout.LayoutParams(-1, dp(48)))
        overlayCard.addView(overlayChordText, LinearLayout.LayoutParams(-1, dp(44)))
        overlayCard.addView(overlayChordDiagram, LinearLayout.LayoutParams(-1, dp(190)))
        overlayCard.addView(overlayLyricScroller, LinearLayout.LayoutParams(
            -1, 0, 1f
        ).apply {''',
'''        overlayCard.addView(overlayPatternText, LinearLayout.LayoutParams(-1, dp(48)))
        overlayCard.addView(overlayChordCarousel, LinearLayout.LayoutParams(-1, dp(104)))
        overlayCard.addView(overlayLyricScroller, LinearLayout.LayoutParams(
            -1, 0, 1f
        ).apply {''',
"replace chord diagram with chord carousel")

replace_once(
'''        val overlayFrame = FrameLayout(requireContext()).apply {
            setBackgroundColor(Color.TRANSPARENT)
            addView(overlayCard, FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT,
                android.view.Gravity.CENTER
            ))
        }''',
'''        val overlayFrame = FrameLayout(requireContext()).apply {
            setBackgroundColor(Color.TRANSPARENT)
            setOnApplyWindowInsetsListener { view, insets ->
                val safeTopBottom = if (android.os.Build.VERSION.SDK_INT >= 30) {
                    val safe = insets.getInsets(android.view.WindowInsets.Type.systemBars() or android.view.WindowInsets.Type.displayCutout())
                    safe.top to safe.bottom
                } else {
                    @Suppress("DEPRECATION")
                    insets.systemWindowInsetTop to insets.systemWindowInsetBottom
                }
                view.setPadding(0, safeTopBottom.first, 0, safeTopBottom.second)
                insets
            }
            addView(overlayCard, FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT,
                android.view.Gravity.CENTER
            ))
        }''',
"respect system navigation and status bar insets")

replace_once(
'''                overlayChordText.visibility = View.GONE
                overlayChordDiagram.visibility = View.GONE
                overlayLyricScroller.visibility = View.GONE''',
'''                overlayChordCarousel.visibility = View.GONE
                overlayLyricScroller.visibility = View.GONE''',
"hide chord carousel in original melody mode")
replace_once(
'''            overlayChordText.visibility = View.VISIBLE
            overlayChordDiagram.visibility = View.VISIBLE
            overlayLyricScroller.visibility = View.VISIBLE''',
'''            overlayChordCarousel.visibility = View.VISIBLE
            overlayLyricScroller.visibility = View.VISIBLE''',
"show chord carousel in accompaniment mode")

replace_once(
'''        fun applyVideoTime(seconds: Double, localSource: Boolean = false) {
            if (localPlaybackActive && !localSource) return''',
'''        fun applyVideoTime(seconds: Double, localSource: Boolean = false) {
            if (localPlaybackActive && !localSource) return
            overlayPlaybackSeconds = seconds''',
"track playback time for chord timeline")

replace_once(
'''            overlayChordText.text = chordName
            overlayChordDiagram.setChord(chordName)
            overlayPatternText.text = overlayPatternLabel''',
'''            overlayPatternText.text = overlayPatternLabel
            val lineStart = playbackTimes.optDouble(index.toString(), overlayPlaybackSeconds)
            val nextLineStart = (index + 1 until lines.size).firstNotNullOfOrNull { next ->
                if (playbackTimes.has(next.toString())) playbackTimes.optDouble(next.toString()) else null
            }?.takeIf { it > lineStart } ?: (lineStart + 4.0)
            val lineProgress = ((overlayPlaybackSeconds - lineStart) / (nextLineStart - lineStart).coerceAtLeast(0.25)).toFloat().coerceIn(0f, 1f)
            val lineChordIndices = overlayChordTimeline.indices.filter { overlayChordTimeline[it].line == index }
            val progressedChord = lineChordIndices.lastOrNull { overlayChordTimeline[it].position <= lineProgress + 0.015f }
            val playerMatchedChord = lineChordIndices.lastOrNull {
                overlayChordTimeline[it].position <= lineProgress + 0.015f && overlayChordTimeline[it].name.equals(chordName, ignoreCase = true)
            }
            val fallbackChordIndex = overlayChordTimeline.indexOfLast { it.line <= index }
            val activeChordIndex = playerMatchedChord ?: progressedChord ?: fallbackChordIndex.takeIf { it >= 0 } ?: 0
            val activeTimelineChord = overlayChordTimeline.getOrNull(activeChordIndex)?.name?.takeIf { it.isNotBlank() } ?: chordName
            val chordIndexChanged = activeChordIndex != lastOverlayChordIndex
            val chordShift = if (lastOverlayChordIndex >= 0) activeChordIndex - lastOverlayChordIndex else 0
            overlayChordViews.forEachIndexed { slot, chordView ->
                val offset = slot - 2
                val item = overlayChordTimeline.getOrNull(activeChordIndex + offset)
                val itemName = item?.name ?: if (offset == 0 && chordName.isNotBlank() && chordName != "—") chordName else null
                if (itemName == null) chordView.visibility = View.INVISIBLE else {
                    chordView.visibility = View.VISIBLE; chordView.text = itemName
                    val distance = kotlin.math.abs(offset)
                    val targetAlpha = when (distance) { 0 -> 1f; 1 -> 0.48f; else -> 0.16f }
                    val targetScale = when (distance) { 0 -> 1.08f; 1 -> 0.90f; else -> 0.76f }
                    chordView.setTextColor(if (offset == 0) Color.rgb(255, 151, 65) else Color.rgb(255, 190, 130))
                    chordView.textSize = when (distance) { 0 -> 30f; 1 -> 22f; else -> 17f }
                    chordView.setTypeface(chordView.typeface, if (offset == 0) android.graphics.Typeface.BOLD else android.graphics.Typeface.NORMAL)
                    if (offset == 0) chordView.setShadowLayer(dp(13).toFloat(), 0f, 0f, Color.rgb(255, 105, 24))
                    else chordView.setShadowLayer(0f, 0f, 0f, Color.TRANSPARENT)
                    chordView.scaleX = targetScale; chordView.scaleY = targetScale
                    val width = overlayChordCarousel.width.takeIf { it > 0 } ?: resources.displayMetrics.widthPixels
                    val spacing = (width * 0.285f).coerceAtMost(dp(138).toFloat())
                    val targetX = offset * spacing
                    if (chordIndexChanged && lastOverlayChordIndex >= 0) {
                        chordView.animate().cancel()
                        chordView.translationX = (offset + chordShift) * spacing
                        chordView.alpha = targetAlpha * 0.70f
                        chordView.animate().translationX(targetX).alpha(targetAlpha).setDuration(320L).start()
                    } else { chordView.translationX = targetX; chordView.alpha = targetAlpha }
                }
            }
            if (chordIndexChanged) lastOverlayChordIndex = activeChordIndex
            if (activeTimelineChord.isNotBlank())
                overlayChordViews.getOrNull(2)?.contentDescription = "Aktueller Akkord: $activeTimelineChord"''',
"animate centered current and upcoming chords")

replace_once(
'''            if (overlayLyricViews.size != lines.size) {
                overlayLyricStack.removeAllViews()
                overlayLyricViews.clear()
                lines.forEach { rawLine ->
                    val cleanLine = rawLine.let {
                        if (it.startsWith("[[CHORDS:")) it.substringAfter("]]") else it
                    }.trim().ifBlank { " " }''',
'''            val cleanOverlayLines = lines.map { rawLine ->
                rawLine.let { if (it.startsWith("[[CHORDS:")) it.substringAfter("]]") else it }.trim().ifBlank { " " }
            }
            val lyricsChanged = overlayLyricViews.size != cleanOverlayLines.size ||
                cleanOverlayLines.indices.any { i -> overlayLyricViews.getOrNull(i)?.text?.toString() != cleanOverlayLines[i] }
            if (lyricsChanged) {
                overlayLyricStack.removeAllViews()
                overlayLyricViews.clear()
                lastOverlayLyricIndex = -1
                cleanOverlayLines.forEach { cleanLine ->''',
"refresh lyric stack for changed song content")

replace_once(
'''                playbackOverlay.showAtLocation(root, android.view.Gravity.FILL, 0, 0)
            } else if (playbackOverlay.isShowing) {''',
'''                playbackOverlay.showAtLocation(root, android.view.Gravity.FILL, 0, 0)
                overlayFrame.post { overlayFrame.requestApplyInsets() }
            } else if (playbackOverlay.isShowing) {''',
"request safe-area insets after popup display")


replace_once(
'''        val overlayLyricViews = mutableListOf<TextView>()
        var lastOverlayLyricIndex = -1 // SAITENWERK_CENTERED_LYRIC_SAFE_PADDING_V1''',
'''        val overlayLyricViews = mutableListOf<TextView>()
        var lastOverlayLyricIndex = -1 // SAITENWERK_CENTERED_LYRIC_SAFE_PADDING_V1
        var overlayLyricScrollAnimator: android.animation.ValueAnimator? = null''',
"prepare interruptible smooth lyric scrolling")

replace_once(
'''                chordView.setPadding(dp(4), dp(4), dp(4), dp(4))
                overlayChordCarousel.addView(this, FrameLayout.LayoutParams(if (slot == 2) dp(164) else dp(126), dp(72), android.view.Gravity.CENTER))''',
'''                setPadding(dp(7), dp(5), dp(7), dp(5))
                background = android.graphics.drawable.GradientDrawable().apply {
                    setColor(Color.argb(10, 255, 145, 55))
                    cornerRadius = dp(12).toFloat()
                    setStroke(dp(1), Color.argb(75, 255, 145, 55))
                }
                overlayChordCarousel.addView(this, FrameLayout.LayoutParams(if (slot == 2) dp(164) else dp(126), dp(72), android.view.Gravity.CENTER))''',
"add soft copper outline to chord cards")

replace_once(
'''                    chordView.setTextColor(if (offset == 0) Color.rgb(255, 151, 65) else Color.rgb(255, 190, 130))
                    chordView.textSize = when (distance) { 0 -> 30f; 1 -> 22f; else -> 17f }''',
'''                    chordView.setTextColor(if (offset == 0) Color.rgb(255, 151, 65) else Color.rgb(255, 190, 130))
                    chordView.background = android.graphics.drawable.GradientDrawable().apply {
                        setColor(Color.argb(if (offset == 0) 24 else 9, 255, 145, 55))
                        cornerRadius = dp(12).toFloat()
                        setStroke(dp(if (offset == 0) 2 else 1), Color.argb(if (offset == 0) 145 else 58, 255, 145, 55))
                    }
                    chordView.textSize = when (distance) { 0 -> 30f; 1 -> 22f; else -> 17f }''',
"highlight current chord with a soft glowing border")

replace_once(
'''                        chordView.animate().translationX(targetX).alpha(targetAlpha).setDuration(320L).start()''',
'''                        chordView.animate().translationX(targetX).alpha(targetAlpha)
                            .setDuration(560L)
                            .setInterpolator(android.view.animation.DecelerateInterpolator(1.5f))
                            .start()''',
"soften chord carousel motion")

replace_once(
'''            overlayLyricViews.forEachIndexed { lineIndex, lineView ->
                val distance = kotlin.math.abs(lineIndex - index)
                if (lineIndex == index) {
                    lineView.setTextColor(Color.rgb(255, 151, 65))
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
            }''',
'''            val lyricLineChanged = lastOverlayLyricIndex != index
            overlayLyricViews.forEachIndexed { lineIndex, lineView ->
                val distance = kotlin.math.abs(lineIndex - index)
                val isCurrent = lineIndex == index
                val targetAlpha = if (isCurrent) 1f else if (lineIndex < index)
                    (0.48f - distance * 0.075f).coerceAtLeast(0.10f)
                else (0.34f - distance * 0.035f).coerceAtLeast(0.16f)
                lineView.setTextColor(if (isCurrent) Color.rgb(255, 151, 65) else Color.rgb(255, 190, 130))
                lineView.setTypeface(lineView.typeface, if (isCurrent) android.graphics.Typeface.BOLD else android.graphics.Typeface.NORMAL)
                lineView.setShadowLayer(if (isCurrent) dp(13).toFloat() else 0f, 0f, 0f,
                    if (isCurrent) Color.rgb(255, 105, 24) else Color.TRANSPARENT)
                lineView.background = android.graphics.drawable.GradientDrawable().apply {
                    setColor(Color.argb(if (isCurrent) 20 else 5, 255, 145, 55))
                    cornerRadius = dp(11).toFloat()
                    setStroke(dp(if (isCurrent) 2 else 1),
                        Color.argb(if (isCurrent) 135 else 34, 255, 145, 55))
                }
                if (lyricLineChanged) {
                    lineView.animate().cancel()
                    if (isCurrent) lineView.translationY = dp(18).toFloat()
                    lineView.animate().alpha(targetAlpha)
                        .translationY(if (isCurrent) 0f else lineView.translationY)
                        .setDuration(560L)
                        .setInterpolator(android.view.animation.DecelerateInterpolator(1.4f))
                        .start()
                } else {
                    lineView.alpha = targetAlpha
                }
            }
            if (lyricLineChanged) {
                lastOverlayLyricIndex = index
                overlayLyricScroller.post {
                    val current = overlayLyricViews.getOrNull(index)
                    if (current != null) {
                        val targetY = (current.top - (overlayLyricScroller.height - current.height) / 2)
                            .coerceAtLeast(0)
                        overlayLyricScrollAnimator?.cancel()
                        val startY = overlayLyricScroller.scrollY
                        overlayLyricScrollAnimator = android.animation.ValueAnimator.ofInt(startY, targetY).apply {
                            duration = 620L
                            interpolator = android.view.animation.DecelerateInterpolator(1.5f)
                            addUpdateListener { animation ->
                                overlayLyricScroller.scrollTo(0, animation.animatedValue as Int)
                            }
                            start()
                        }
                    }
                }
            }''',
"animate lyric fades and smoothly scroll the active line")

replace_once(
'''        val overlayStopButton = label("■", 24f, Color.rgb(255, 145, 55)).apply {''',
'''        val overlayStopButton = label("■", 30f, Color.rgb(255, 145, 55)).apply {''',
"enlarge stop symbol")
replace_once(
'''            minWidth = dp(48)
            minHeight = dp(48)''',
'''            minWidth = dp(64)
            minHeight = dp(64)''',
"enlarge stop touch target")
replace_once(
'''        overlayCard.addView(overlayStopButton, LinearLayout.LayoutParams(dp(58), dp(58)).apply {
            topMargin = dp(8)
            bottomMargin = dp(4)
        })''',
'''        overlayCard.addView(overlayStopButton, LinearLayout.LayoutParams(dp(70), dp(70)).apply {
            topMargin = dp(5)
            bottomMargin = dp(22)
        })''',
"make stop button larger and lift it above navigation area")

checks = {
    "no chord diagram": "val overlayChordDiagram = SongbookChordDiagram(requireContext())" not in src and "overlayChordDiagram.setChord" not in src and "val overlayChordText = label" not in src,
    "five-slot chord timeline": "val overlayChordTimeline = buildList<KaraokeChord>" in src and "overlayChordViews = (0 until 5)" in src and "val activeChordIndex = playerMatchedChord" in src,
    "center chord glow": "offset == 0) Color.rgb(255, 151, 65)" in src and "targetX = offset * spacing" in src,
    "right-to-left chord motion": "(offset + chordShift) * spacing" in src and "chordView.animate().translationX(targetX)" in src,
    "centered lyric scrolling": "overlayLyricScroller.smoothScrollTo(0, targetY)" in src and "lastOverlayLyricIndex != index" in src,
    "first and last lyric centering": "overlayLyricScroller.height / 2 - overlayLyricViews.first().height / 2" in src and "overlayLyricViews.last().height / 2" in src and "SAITENWERK_CENTERED_LYRIC_SAFE_PADDING_V1" in src,
    "lyric refresh on song change": "val lyricsChanged = overlayLyricViews.size != cleanOverlayLines.size" in src,
    "system bar insets": "WindowInsets.Type.systemBars()" in src and "safeTopBottom.first, 0, safeTopBottom.second" in src,
    "original melody mode separate": "overlayFretboard.setNote" in src and "overlayChordCarousel.visibility = View.GONE" in src,
}
failed = [name for name, ok in checks.items() if not ok]
if failed: raise SystemExit("CENTERED SONGBOOK OVERLAY VALIDATION FAILED: " + ", ".join(failed))
path.write_text(src, encoding="utf-8")
print("CENTERED SONGBOOK OVERLAY: PASS – current chord centered and glowing; upcoming chords move right-to-left and fade; current lyric line centered; system bars respected.")
