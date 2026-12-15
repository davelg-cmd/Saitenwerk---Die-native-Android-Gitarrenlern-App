from pathlib import Path
import os

root = Path(os.environ["PROJECT_DIR"])
path = root / "app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
source = path.read_text(encoding="utf-8")

old_check = """                    val lyricRowsReady = overlayLyricViews.isNotEmpty() &&
                        overlayLyricViews.all { it.isLaidOut && it.height > 0 }
                    val presentationReady = playbackOverlay.isShowing &&
                        overlayFrame.isLaidOut && overlayFrame.width > 0 && overlayFrame.height > 0 &&
                        overlayLyricScroller.isLaidOut && overlayLyricScroller.height > 0 &&
                        lyricRowsReady"""
new_check = """                    // Only the active lyric row must be laid out before audio starts.
                    // Off-screen rows can legitimately report an incomplete layout while
                    // a dismissed PopupWindow is being attached again.
                    val activeLyricIndex = activeLine.coerceIn(0, (overlayLyricViews.size - 1).coerceAtLeast(0))
                    val activeLyricView = overlayLyricViews.getOrNull(activeLyricIndex)
                    val activeLyricReady = activeLyricView?.let {
                        it.isLaidOut && it.width > 0 && it.height > 0
                    } ?: lines.isEmpty()
                    val presentationReady = playbackOverlay.isShowing &&
                        overlayFrame.isLaidOut && overlayFrame.width > 0 && overlayFrame.height > 0 &&
                        overlayCard.isLaidOut && overlayCard.width > 0 && overlayCard.height > 0 &&
                        overlayLyricScroller.isLaidOut && overlayLyricScroller.width > 0 && overlayLyricScroller.height > 0 &&
                        activeLyricReady"""
if source.count(old_check) != 1:
    if new_check in source:
        pass
    else:
        raise SystemExit(f"Playback layout readiness anchor count {source.count(old_check)}; expected 1")
else:
    source = source.replace(old_check, new_check, 1)

old_show = """                playbackOverlay.showAtLocation(root, android.view.Gravity.FILL, 0, 0)
                overlayFrame.post { overlayFrame.requestApplyInsets() }"""
new_show = """                playbackOverlay.showAtLocation(root, android.view.Gravity.FILL, 0, 0)
                // PopupWindow content is detached on dismiss and must be measured again
                // on every fresh playback session before the first guitar sample.
                overlayFrame.requestLayout()
                overlayCard.requestLayout()
                overlayLyricScroller.requestLayout()
                overlayLyricStack.requestLayout()
                overlayFrame.post {
                    overlayFrame.requestApplyInsets()
                    overlayFrame.requestLayout()
                    overlayCard.requestLayout()
                    overlayLyricScroller.requestLayout()
                    overlayLyricStack.requestLayout()
                }"""
if source.count(old_show) != 1:
    if new_show not in source:
        raise SystemExit(f"Overlay show anchor count {source.count(old_show)}; expected 1")
else:
    source = source.replace(old_show, new_show, 1)

checks = {
    "all lyric rows no longer gate playback": "overlayLyricViews.all { it.isLaidOut && it.height > 0 }" not in source,
    "active lyric row gates playback": "val activeLyricReady = activeLyricView?.let" in source,
    "overlay card measured before playback": "overlayCard.isLaidOut && overlayCard.width > 0 && overlayCard.height > 0" in source,
    "overlay relayout requested on reopen": "overlayLyricStack.requestLayout()" in source,
    "two-frame presentation barrier retained": source.count("overlayFrame.postOnAnimation") >= 2,
    "audio preparation callback retained": "GuitarAudioEngine.prepare(requireContext())" in source,
}
failed = [name for name, ok in checks.items() if not ok]
if failed:
    raise SystemExit("SONGBOOK REPLAY LAYOUT VALIDATION FAILED: " + ", ".join(failed))

path.write_text(source, encoding="utf-8")
print("SONGBOOK REPLAY LAYOUT: PASS – playback waits for the visible active lyric row and a measured overlay; off-screen lyric rows no longer block a replay; PopupWindow layout is refreshed on each reopen.")
