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
'''        val overlayChordText = label("—", 25f, Color.rgb(255, 157,  seventy)).apply {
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

checks = {
    "current chord orange glow": "setShadowLayer(dp(13).toFloat()" in src and "Color.rgb(255, 157, 70)" in src,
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
