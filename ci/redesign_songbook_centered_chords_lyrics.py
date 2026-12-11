#!/usr/bin/env python3
"""Center the live chord and lyric line in the full-screen Songbook playback overlay."""
import os
import re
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
                setPadding(dp(7), dp(5), dp(7), dp(5))
                background = android.graphics.drawable.GradientDrawable().apply {
                    setColor(Color.argb(10, 255, 145, 55))
                    cornerRadius = dp(12).toFloat()
                    setStroke(dp(1), Color.argb(75, 255, 145, 55))
                }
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
'''                    lineView.setShadowLayer(dp(13).toFloat(), 0f, 0f, Color.rgb(255, 105, 24))''',
'''                    lineView.setShadowLayer(dp(13).toFloat(), 0f, 0f, Color.rgb(255, 105, 24))
                    lineView.background = android.graphics.drawable.GradientDrawable().apply {
                        setColor(Color.argb(20, 255, 145, 55))
                        cornerRadius = dp(11).toFloat()
                        setStroke(dp(2), Color.argb(135, 255, 145, 55))
                    }''',
"add soft outline to active lyric")

replace_once(
'''                    lineView.alpha = if (lineIndex < index) (0.48f - distance * 0.075f).coerceAtLeast(0.10f)
                        else (0.34f - distance * 0.035f).coerceAtLeast(0.16f)''',
'''                    lineView.alpha = if (lineIndex < index) (0.48f - distance * 0.075f).coerceAtLeast(0.10f)
                        else (0.34f - distance * 0.035f).coerceAtLeast(0.16f)
                    lineView.background = android.graphics.drawable.GradientDrawable().apply {
                        setColor(Color.argb(5, 255, 145, 55))
                        cornerRadius = dp(11).toFloat()
                        setStroke(dp(1), Color.argb(34, 255, 145, 55))
                    }''',
"add subtle outline to inactive lyric lines")

replace_once(
'''                    lineView.animate().alpha(1f).translationY(0f).setDuration(420L).start()''',
'''                    lineView.animate().alpha(1f).translationY(0f).setDuration(560L)
                        .setInterpolator(android.view.animation.DecelerateInterpolator(1.4f)).start()''',
"soften active lyric entrance")

replace_once(
'''                        overlayLyricScroller.smoothScrollTo(0, targetY)''',
'''                        overlayLyricScrollAnimator?.cancel()
                        val startY = overlayLyricScroller.scrollY
                        overlayLyricScrollAnimator = android.animation.ValueAnimator.ofInt(startY, targetY).apply {
                            duration = 620L
                            interpolator = android.view.animation.DecelerateInterpolator(1.5f)
                            addUpdateListener { animation ->
                                overlayLyricScroller.scrollTo(0, animation.animatedValue as Int)
                            }
                            start()
                        }''',
"replace jumping lyric scroll with smooth animation")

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

replace_once(
'''                    if (chordIndexChanged && lastOverlayChordIndex >= 0) {
                        chordView.animate().cancel()
                        chordView.translationX = (offset + chordShift) * spacing
                        chordView.alpha = targetAlpha * 0.70f
                        chordView.animate().translationX(targetX).alpha(targetAlpha)
                            .setDuration(560L)
                            .setInterpolator(android.view.animation.DecelerateInterpolator(1.5f))
                            .start()
                    } else { chordView.translationX = targetX; chordView.alpha = targetAlpha }''',
'''                    if (lastOverlayChordIndex < 0) {
                        chordView.translationX = targetX
                        chordView.alpha = targetAlpha
                    } else if (chordIndexChanged) {
                        // Animate from the actual current position; do not jump to a synthetic slot.
                        chordView.animate().cancel()
                        chordView.animate().translationX(targetX).alpha(targetAlpha)
                            .setDuration(420L)
                            .setInterpolator(android.view.animation.LinearInterpolator())
                            .start()
                    }
                    // Keep the current animated position on unchanged 250ms playback polls.''',
"prevent chord carousel snapping between playback polls")

replace_once(
'''                        overlayLyricScrollAnimator = android.animation.ValueAnimator.ofInt(startY, targetY).apply {
                            duration = 620L
                            interpolator = android.view.animation.DecelerateInterpolator(1.5f)
                            addUpdateListener { animation ->
                                overlayLyricScroller.scrollTo(0, animation.animatedValue as Int)
                            }
                            start()
                        }''',
'''                        val secondsToNextLine = (nextLineStart - lineStart).coerceIn(0.9, 2.8)
                        overlayLyricScrollAnimator = android.animation.ValueAnimator.ofInt(startY, targetY).apply {
                            // Scroll linearly across the complete lyric interval, not as a short jump.
                            duration = (secondsToNextLine * 1000.0).toLong()
                            interpolator = android.view.animation.LinearInterpolator()
                            addUpdateListener { animation ->
                                overlayLyricScroller.scrollTo(0, animation.animatedValue as Int)
                            }
                            start()
                        }''',
"make lyric movement continuous across timed line interval")

replace_once(
'''        fun setSongbookPlaybackBackgroundBlur(enabled: Boolean) {
            if (android.os.Build.VERSION.SDK_INT >= android.os.Build.VERSION_CODES.S) {
                root.setRenderEffect(
                    if (enabled) android.graphics.RenderEffect.createBlurEffect(
                        dp(15).toFloat(), dp(15).toFloat(), android.graphics.Shader.TileMode.CLAMP
                    ) else null
                )
            }
        }''',
'''        fun setSongbookPlaybackBackgroundBlur(enabled: Boolean) {
            if (android.os.Build.VERSION.SDK_INT >= android.os.Build.VERSION_CODES.S) {
                // Activity decor includes the bottom navigation and sibling app content.
                val activityDecor = requireActivity().window.decorView
                activityDecor.setRenderEffect(
                    if (enabled) android.graphics.RenderEffect.createBlurEffect(
                        dp(18).toFloat(), dp(18).toFloat(), android.graphics.Shader.TileMode.CLAMP
                    ) else null
                )
            }
        }''',
"blur the complete app including bottom navigation")


replace_once(
'''        overlayCard.addView(overlayChordCarousel, LinearLayout.LayoutParams(-1, dp(104)))
''',
'''        // Chords are rendered directly above their matching lyric rows.
''',
"remove large chord display above lyrics")

replace_once(
'''            val lineChordIndices = overlayChordTimeline.indices.filter { overlayChordTimeline[it].line == index }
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
                    chordView.background = android.graphics.drawable.GradientDrawable().apply {
                        setColor(Color.argb(if (offset == 0) 24 else 9, 255, 145, 55))
                        cornerRadius = dp(12).toFloat()
                        setStroke(dp(if (offset == 0) 2 else 1), Color.argb(if (offset == 0) 145 else 58, 255, 145, 55))
                    }
                    chordView.textSize = when (distance) { 0 -> 30f; 1 -> 22f; else -> 17f }
                    chordView.setTypeface(chordView.typeface, if (offset == 0) android.graphics.Typeface.BOLD else android.graphics.Typeface.NORMAL)
                    if (offset == 0) chordView.setShadowLayer(dp(13).toFloat(), 0f, 0f, Color.rgb(255, 105, 24))
                    else chordView.setShadowLayer(0f, 0f, 0f, Color.TRANSPARENT)
                    chordView.scaleX = targetScale; chordView.scaleY = targetScale
                    val width = overlayChordCarousel.width.takeIf { it > 0 } ?: resources.displayMetrics.widthPixels
                    val spacing = (width * 0.285f).coerceAtMost(dp(138).toFloat())
                    val targetX = offset * spacing
                    if (lastOverlayChordIndex < 0) {
                        chordView.translationX = targetX
                        chordView.alpha = targetAlpha
                    } else if (chordIndexChanged) {
                        // Animate from the actual current position; do not jump to a synthetic slot.
                        chordView.animate().cancel()
                        chordView.animate().translationX(targetX).alpha(targetAlpha)
                            .setDuration(420L)
                            .setInterpolator(android.view.animation.LinearInterpolator())
                            .start()
                    }
                    // Keep the current animated position on unchanged 250ms playback polls.
                }
            }
            if (chordIndexChanged) lastOverlayChordIndex = activeChordIndex
            if (activeTimelineChord.isNotBlank())
                overlayChordViews.getOrNull(2)?.contentDescription = "Aktueller Akkord: $activeTimelineChord"
''',
'''            val lineChordIndices = overlayChordTimeline.indices.filter { overlayChordTimeline[it].line == index }
            val progressedChord = lineChordIndices.lastOrNull { overlayChordTimeline[it].position <= lineProgress + 0.015f }
            val playerMatchedChord = lineChordIndices.lastOrNull {
                overlayChordTimeline[it].position <= lineProgress + 0.015f && overlayChordTimeline[it].name.equals(chordName, ignoreCase = true)
            }
            val fallbackChordIndex = overlayChordTimeline.indexOfLast { it.line <= index }
            val activeChordIndex = playerMatchedChord ?: progressedChord ?: fallbackChordIndex.takeIf { it >= 0 } ?: 0
            val activeTimelineChord = overlayChordTimeline.getOrNull(activeChordIndex)?.name?.takeIf { it.isNotBlank() } ?: chordName
            val chordIndexChanged = activeChordIndex != lastOverlayChordIndex
            if (chordIndexChanged) lastOverlayChordIndex = activeChordIndex
''',
"replace top chord carousel with active chord tracking")

replace_once(
'''            val lyricsChanged = overlayLyricViews.size != cleanOverlayLines.size ||
                cleanOverlayLines.indices.any { i -> overlayLyricViews.getOrNull(i)?.text?.toString() != cleanOverlayLines[i] }
            if (lyricsChanged) {
                overlayLyricStack.removeAllViews()
                overlayLyricViews.clear()
                lastOverlayLyricIndex = -1
                cleanOverlayLines.forEach { cleanLine ->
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
''',
'''            val lyricsChanged = overlayLyricViews.size != cleanOverlayLines.size ||
                cleanOverlayLines.indices.any { i -> overlayLyricViews.getOrNull(i)?.contentDescription?.toString() != cleanOverlayLines[i] }
            if (lyricsChanged) {
                overlayLyricStack.removeAllViews()
                overlayLyricViews.clear()
                lastOverlayLyricIndex = -1
                cleanOverlayLines.forEach { cleanLine ->
                    val lineView = label("", 20f, Color.rgb(255, 190, 130)).apply {
                        gravity = android.view.Gravity.CENTER
                        maxLines = 4
                        setPadding(dp(8), dp(12), dp(8), dp(12))
                        setTypeface(typeface, android.graphics.Typeface.NORMAL)
                        contentDescription = cleanLine
                    }
                    overlayLyricViews.add(lineView)
                    overlayLyricStack.addView(lineView, LinearLayout.LayoutParams(
                        ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT
                    ))
                }
            }
            overlayLyricViews.forEachIndexed { lineIndex, lineView ->
                val rowChords = overlayChordTimeline.indices.filter { overlayChordTimeline[it].line == lineIndex }
                val activeRowChord = activeChordIndex.takeIf { it in rowChords }
                val chordSignature = rowChords.joinToString("|") { overlayChordTimeline[it].name } + ":" + (activeRowChord ?: -1)
                if (lineView.tag != chordSignature) {
                    val rowText = android.text.SpannableStringBuilder()
                    rowChords.forEachIndexed { chordPosition, chordTimelineIndex ->
                        val chord = overlayChordTimeline[chordTimelineIndex].name
                        val start = rowText.length
                        rowText.append(chord)
                        val end = rowText.length
                        val isCurrentChord = chordTimelineIndex == activeRowChord
                        rowText.setSpan(android.text.style.ForegroundColorSpan(
                            if (isCurrentChord) Color.rgb(255, 145, 55) else Color.rgb(224, 153, 99)
                        ), start, end, android.text.Spannable.SPAN_EXCLUSIVE_EXCLUSIVE)
                        rowText.setSpan(android.text.style.StyleSpan(android.graphics.Typeface.BOLD),
                            start, end, android.text.Spannable.SPAN_EXCLUSIVE_EXCLUSIVE)
                        rowText.setSpan(android.text.style.RelativeSizeSpan(0.82f),
                            start, end, android.text.Spannable.SPAN_EXCLUSIVE_EXCLUSIVE)
                        if (isCurrentChord) rowText.setSpan(android.text.style.ForegroundColorSpan(Color.rgb(255, 145, 55)),
                            start, end, android.text.Spannable.SPAN_EXCLUSIVE_EXCLUSIVE)
                        if (chordPosition < rowChords.lastIndex) rowText.append("     ")
                    }
                    if (rowChords.isNotEmpty()) rowText.append("\\n")
                    rowText.append(cleanOverlayLines[lineIndex])
                    lineView.text = rowText
                    lineView.tag = chordSignature
                }
                val distance = kotlin.math.abs(lineIndex - index)
''',
"show each chord above its matching lyric line")


def replace_regex_once(pattern: str, replacement: str, label: str) -> None:
    global src
    updated, count = re.subn(pattern, lambda _match: replacement, src, count=1, flags=re.S)
    if count == 1:
        src = updated
    elif replacement.strip() in src:
        return
    else:
        raise SystemExit(f"{label}: expected exactly one matching block, found {count}")

# One shared musical clock for chord accompaniment and sing-along accompaniment.
replace_regex_once(
    r"        fun scheduleLocalBeat\(token: Int\) \{.*?(?=        localPlayButton\.setOnClickListener \{)",
    r'''        fun scheduleLocalBeat(token: Int) {
            if (!localPlaying || token != localSongPlaybackToken) return
            if (localStep >= totalLocalSteps) {
                val wasSingAlong = singAlongActive
                pauseLocalPlayback(reset = true)
                status?.text = if (wasSingAlong) "Gesangsbegleitung abgeschlossen." else "Gitarren-Playback abgeschlossen."
                if (!wasSingAlong) localPlayButton.text = "↻  Akkordbegleitung erneut spielen"
                return
            }
            val beatPosition = localStep / 2.0
            val songPositionSeconds = localSongSecondsAtBeat(beatPosition)
            val lineIndex = localLineStartBeats.indexOfLast { it <= beatPosition }
                .coerceIn(0, (lines.size - 1).coerceAtLeast(0))
            val beatInLine = (beatPosition - localLineStartBeats[lineIndex]).coerceAtLeast(0.0)
            val beatsInLine = SongbookMelodyGenerator.beatsForLine(lines[lineIndex]).coerceAtLeast(1)
            val lineChords = localChordsByLine.getOrNull(lineIndex).orEmpty()
            val stepInBar = localStep % rhythmPlan.stepsPerBar

            if (lineChords.isNotEmpty()) {
                val chordIndex = (beatInLine * lineChords.size / beatsInLine)
                    .toInt().coerceIn(0, lineChords.lastIndex)
                val canonicalChord = SongbookRhythmAnalyzer.canonicalChordName(lineChords[chordIndex])
                currentChord.text = "AKKORD JETZT: " + canonicalChord
                chordDiagram.setChord(canonicalChord)
                if (playbackOverlay.isShowing) refreshPlaybackOverlay()

                if (singAlongActive) {
                    val downstroke = SongbookRhythmAnalyzer.singAlongStrokeAt(rhythmPlan.meterLabel, stepInBar)
                    if (downstroke != null) {
                        val shape = ChordLibrary.all.firstOrNull {
                            SongbookRhythmAnalyzer.canonicalChordName(it.name) == canonicalChord
                        }
                        if (shape != null) {
                            GuitarAudioEngine.playChord(
                                requireContext(), shape, downstroke = downstroke,
                                volume = if (stepInBar == 0) 0.48f else 0.39f,
                                replace = false, fadeMs = 0L
                            )
                        }
                    }
                } else {
                    val shape = ChordLibrary.all.firstOrNull { it.name.equals(canonicalChord, ignoreCase = true) }
                    if (shape != null && SongbookRhythmAnalyzer.usesFingerpicking(song)) {
                        val stringIndex = SongbookRhythmAnalyzer.fingerpickStringIndex(shape, stepInBar, rhythmPlan.stepsPerBar)
                        if (stringIndex != null) {
                            val bassAccent = stepInBar == 0 || stepInBar == 4
                            GuitarAudioEngine.playString(
                                requireContext(), stringIndex, shape.frets[stringIndex],
                                if (bassAccent) 0.44f else 0.27f
                            )
                        }
                    } else {
                        val strum = rhythmPlan.hits.firstOrNull { it.step == stepInBar }
                        if (strum != null && shape != null) GuitarAudioEngine.playBassOrChord(
                            requireContext(), shape, bassOnly = strum.bassOnly,
                            downstroke = strum.downstroke,
                            volume = if (strum.accent) 0.42f else 0.30f, fadeMs = 650L
                        )
                    }
                }
            }

            applyVideoTime(songPositionSeconds, localSource = true)
            status?.text = (if (singAlongActive) "Gesangsbegleitung" else "Gitarren-Playback") +
                " · Zeile " + (lineIndex + 1) + "/" + lines.size + " · " +
                localBpm + " BPM · " + rhythmPlan.name +
                if (knownTimeIndices.size >= 2) " · PDF/YouTube-Zeitmarken" else " · geschätzter Zeilenlauf"
            if (autoScroll && lineIndex in rows.indices && beatInLine == 0.0)
                scrollToSongLine(lineIndex)

            localStep++
            val next = Runnable { scheduleLocalBeat(token) }
            localSongPlaybackTask = next
            val targetElapsed = localStartElapsedRealtime +
                (localSongSecondsAtStep(localStep) * 1000.0).toLong()
            localSongPlaybackHandler.postDelayed(
                next, (targetElapsed - android.os.SystemClock.elapsedRealtime()).coerceAtLeast(0L)
            )
        }
''',
    "replace separate accompaniment scheduler with shared musical clock"
)

replace_regex_once(
    r"        fun scheduleSingAlongStep\(token: Int\) \{.*?(?=        localSingAlongButton\?\.setOnClickListener singAlongClick@\\{)",
    "        fun scheduleSingAlongStep(token: Int) = scheduleLocalBeat(token)\n",
    "route sing-along through shared scheduler"
)

# Wait for the overlay and every lyric row to be laid out and drawn before starting the clock.
replace_once(
    "        localPlayButton.setOnClickListener {",
    '''        fun beginPlaybackAfterPresentation(token: Int, onReady: () -> Unit) {
            val deadline = android.os.SystemClock.elapsedRealtime() + 5000L
            val waitForLayout = object : Runnable {
                override fun run() {
                    if (!isAdded || !localPlaying || token != localSongPlaybackToken) return
                    val lyricRowsReady = overlayLyricViews.isNotEmpty() &&
                        overlayLyricViews.all { it.isLaidOut && it.height > 0 }
                    val presentationReady = playbackOverlay.isShowing &&
                        overlayFrame.isLaidOut && overlayFrame.width > 0 && overlayFrame.height > 0 &&
                        overlayLyricScroller.isLaidOut && overlayLyricScroller.height > 0 &&
                        lyricRowsReady
                    if (presentationReady) {
                        // Allow two display frames after layout so the first lyric/chord frame
                        // is actually presented before any guitar sample is triggered.
                        overlayFrame.postOnAnimation {
                            if (isAdded && localPlaying && token == localSongPlaybackToken) {
                                overlayFrame.postOnAnimation {
                                    if (isAdded && localPlaying && token == localSongPlaybackToken &&
                                        playbackOverlay.isShowing) onReady()
                                }
                            }
                        }
                    } else if (android.os.SystemClock.elapsedRealtime() < deadline) {
                        overlayFrame.postDelayed(this, 16L)
                    } else {
                        status?.text = "Wiedergabe nicht gestartet: Liedtext und Anzeige wurden nicht vollständig aufgebaut."
                        pauseLocalPlayback(reset = true)
                    }
                }
            }
            overlayFrame.post(waitForLayout)
        }

        localPlayButton.setOnClickListener {''',
    "gate playback on complete overlay presentation"
)

# Render the first lyric line before opening the overlay, not on the first audible beat.
replace_once(
    '''                overlayTabScore = null
                showPlaybackOverlay()
                localPlayButton.isEnabled = false''',
    '''                overlayTabScore = null
                applyVideoTime(localSongSecondsAtStep(localStep), localSource = true)
                showPlaybackOverlay()
                localPlayButton.isEnabled = false''',
    "prepare first lyric frame before chord accompaniment"
)
replace_once(
    '''            overlayTabScore = null
            showPlaybackOverlay()
            localPlayButton.isEnabled = false
            singAlongButton.isEnabled = false''',
    '''            overlayTabScore = null
            applyVideoTime(localSongSecondsAtStep(localStep), localSource = true)
            showPlaybackOverlay()
            localPlayButton.isEnabled = false
            singAlongButton.isEnabled = false''',
    "prepare first lyric frame before sing-along accompaniment"
)

# Start the elapsed-realtime clock only after both audio preparation and UI presentation.
replace_regex_once(
    r'''                GuitarAudioEngine\.prepare\(requireContext\(\)\) \{\s*if\(isAdded && localPlaying && token==localSongPlaybackToken\) \{.*?scheduleLocalBeat\(token\)\s*\}\s*\}''',
    '''                GuitarAudioEngine.prepare(requireContext()) {
                    if (isAdded && localPlaying && token == localSongPlaybackToken) {
                        beginPlaybackAfterPresentation(token) {
                            localStartElapsedRealtime = android.os.SystemClock.elapsedRealtime() -
                                (localSongSecondsAtStep(localStep) * 1000.0).toLong()
                            localPlayButton.isEnabled = true
                            localPlayButton.text = "Ⅱ  Akkordbegleitung pausieren"
                            status?.text = "Gitarren-Playback · " + rhythmPlan.name + " · " + localBpm + " BPM"
                            scheduleLocalBeat(token)
                        }
                    }
                }''',
    "start chord accompaniment only after audio and display are ready"
)

replace_regex_once(
    r'''            GuitarAudioEngine\.prepare\(requireContext\(\)\) \{\s*if \(isAdded && singAlongActive && token == localSongPlaybackToken\) \{.*?scheduleSingAlongStep\(token\)\s*\}\s*\}''',
    '''            GuitarAudioEngine.prepare(requireContext()) {
                if (isAdded && singAlongActive && token == localSongPlaybackToken) {
                    beginPlaybackAfterPresentation(token) {
                        localStartElapsedRealtime = android.os.SystemClock.elapsedRealtime() -
                            (localSongSecondsAtStep(localStep) * 1000.0).toLong()
                        singAlongButton.isEnabled = true
                        singAlongButton.text = "Ⅱ  Pause"
                        status?.text = "Gesangsbegleitung · Akkorde · " + localBpm + " BPM"
                        scheduleLocalBeat(token)
                    }
                }
            }''',
    "start sing-along only after audio and display are ready"
)

# Let the lyric stream move for the complete measured line interval instead of stopping at 2.8s.
replace_once(
    "val secondsToNextLine = (nextLineStart - lineStart).coerceIn(0.9, 2.8)",
    "val secondsToNextLine = (nextLineStart - lineStart).coerceIn(0.9, 30.0)",
    "scroll lyrics smoothly for the complete line interval"
)


checks = {
    "no chord diagram": "val overlayChordDiagram = SongbookChordDiagram(requireContext())" not in src and "overlayChordDiagram.setChord" not in src and "val overlayChordText = label" not in src,
    "per-line chord rows": "val rowChords = overlayChordTimeline.indices.filter { overlayChordTimeline[it].line == lineIndex }" in src and "rowText.append(\"\\n\")" in src and "overlayCard.addView(overlayChordCarousel" not in src,
    "inline chord highlighting": "val isCurrentChord = chordTimelineIndex == activeRowChord" in src and "Color.rgb(255, 145, 55)" in src,
    "no large chord carousel": "overlayCard.addView(overlayChordCarousel" not in src and "overlayChordDiagram" not in src,
    "centered lyric scrolling": "ValueAnimator.ofInt(startY, targetY)" in src and "overlayLyricScrollAnimator?.cancel()" in src and "lastOverlayLyricIndex != index" in src and "secondsToNextLine * 1000.0" in src,
    "first and last lyric centering": "overlayLyricScroller.height / 2 - overlayLyricViews.first().height / 2" in src and "overlayLyricViews.last().height / 2" in src and "SAITENWERK_CENTERED_LYRIC_SAFE_PADDING_V1" in src,
    "lyric refresh on song change": "val lyricsChanged = overlayLyricViews.size != cleanOverlayLines.size" in src,
    "shared accompaniment scheduler": "if (singAlongActive) {" in src and "fun scheduleSingAlongStep(token: Int) = scheduleLocalBeat(token)" in src,
    "playback waits for audio and rendered lyrics": "fun beginPlaybackAfterPresentation(token: Int, onReady: () -> Unit)" in src and "overlayLyricViews.all { it.isLaidOut && it.height > 0 }" in src and "overlayFrame.postOnAnimation" in src,
    "both modes start after presentation": src.count("beginPlaybackAfterPresentation(token) {") >= 2,
    "continuous lyric interval": "coerceIn(0.9, 30.0)" in src,
    "system bar insets": "WindowInsets.Type.systemBars()" in src and "safeTopBottom.first, 0, safeTopBottom.second" in src,
    "full activity navigation blur": "val activityDecor = requireActivity().window.decorView" in src and "activityDecor.setRenderEffect" in src,
    "original melody mode separate": "overlayFretboard.setNote" in src and "overlayChordCarousel.visibility = View.GONE" in src,
}
failed = [name for name, ok in checks.items() if not ok]
if failed: raise SystemExit("CENTERED SONGBOOK OVERLAY VALIDATION FAILED: " + ", ".join(failed))
path.write_text(src, encoding="utf-8")
print("CENTERED SONGBOOK OVERLAY: PASS – playback waits for prepared audio and fully rendered lyrics; chord and sing-along modes share one clock; chords stay above matching lyric lines; continuous smooth scrolling; full app blur and safe areas respected.")
