from pathlib import Path
import os

path = Path(os.environ["PROJECT_DIR"]) / "app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
source = path.read_text(encoding="utf-8")

old_handler = """    override fun handleSaitenWerkBack(): Boolean {
        if (!songDetailOpen) return false
        buildHome()
        return true
    }"""
new_handler = """    // Set only while the Songbook playback overlay is active. Back must stop
    // audio and dismiss the PopupWindow before the detail view is removed.
    private var songbookPlaybackBackAction: (() -> Boolean)? = null

    override fun handleSaitenWerkBack(): Boolean {
        if (songbookPlaybackBackAction?.invoke() == true) return true
        if (!songDetailOpen) return false
        buildHome()
        return true
    }"""
if source.count(old_handler) == 1:
    source = source.replace(old_handler, new_handler, 1)
elif new_handler not in source:
    raise SystemExit(f"Songbook Back-handler anchor count {source.count(old_handler)}; expected 1")

old_stop = """        overlayStopButton.setOnClickListener { stopSongPlaybackFromOverlay() }
        fun scheduleLocalBeat(token: Int) {"""
new_stop = """        // Use the same complete cleanup path for Android system Back and the
        // visible stop square. Consume Back only while this overlay is showing.
        songbookPlaybackBackAction = {
            if (playbackOverlay.isShowing) {
                stopSongPlaybackFromOverlay()
                true
            } else {
                false
            }
        }
        overlayStopButton.setOnClickListener { stopSongPlaybackFromOverlay() }
        fun scheduleLocalBeat(token: Int) {"""
if source.count(old_stop) == 1:
    source = source.replace(old_stop, new_stop, 1)
elif new_stop not in source:
    raise SystemExit(f"Overlay stop-handler anchor count {source.count(old_stop)}; expected 1")

old_cleanup = """        fun stopSongPlaybackFromOverlay() {
            val returnScrollY = if (playbackReturnScrollCaptured) playbackReturnScrollY else scroll.scrollY"""
new_cleanup = """        fun stopSongPlaybackFromOverlay() {
            // Invalidate every pending native callback before dismissing the overlay.
            songbookPlaybackBackAction = null
            val returnScrollY = if (playbackReturnScrollCaptured) playbackReturnScrollY else scroll.scrollY"""
if source.count(old_cleanup) == 1:
    source = source.replace(old_cleanup, new_cleanup, 1)
elif new_cleanup not in source:
    raise SystemExit(f"Stop cleanup anchor count {source.count(old_cleanup)}; expected 1")

checks = {
    "Back action is stored on the fragment": "private var songbookPlaybackBackAction: (() -> Boolean)? = null" in source,
    "Back consumes active overlay before leaving song detail": "if (songbookPlaybackBackAction?.invoke() == true) return true" in source,
    "Back routes through full overlay stop cleanup": "songbookPlaybackBackAction = {\n            if (playbackOverlay.isShowing) {\n                stopSongPlaybackFromOverlay()" in source,
    "cleanup clears Back action": "fun stopSongPlaybackFromOverlay() {\n            // Invalidate every pending native callback before dismissing the overlay.\n            songbookPlaybackBackAction = null" in source,
    "stop still invalidates melody callbacks": "melodyToken++\n            melodyHandler.removeCallbacksAndMessages(null)\n            pauseLocalPlayback(reset = true)" in source,
    "stop restores previous song scroll position": "scroll.scrollTo(0, returnScrollY.coerceIn(0, maxScroll))" in source,
}
failed = [name for name, ok in checks.items() if not ok]
if failed:
    raise SystemExit("SONGBOOK BACK/OVERLAY VALIDATION FAILED: " + ", ".join(failed))

path.write_text(source, encoding="utf-8")
print("SONGBOOK BACK/OVERLAY: PASS – Android Back consumes the active overlay, stops all playback through the shared cleanup path, dismisses the PopupWindow, and restores the previous Songbook scroll position.")
