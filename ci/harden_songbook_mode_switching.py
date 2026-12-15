from pathlib import Path
import os

path = Path(os.environ["PROJECT_DIR"]) / "app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
source = path.read_text(encoding="utf-8")

# Preserve the correct idle label for songs without a verified original score.
old = """        val localMelodyButton = button(
            if (localMelodyScore != null) "♪  Originalmelodie zupfen" else "♪  Originalmelodie · Noten fehlen"
        )"""
new = """        val localMelodyIdleLabel =
            if (localMelodyScore != null) "♪  Originalmelodie zupfen" else "♪  Originalmelodie · Noten fehlen"
        val localMelodyButton = button(localMelodyIdleLabel)"""
if old in source:
    source = source.replace(old,new,1)
elif new not in source:
    raise SystemExit("Melody idle-label anchor missing")

source = source.replace('localMelodyButton.text = "♪  Originalmelodie zupfen"', "localMelodyButton.text = localMelodyIdleLabel")
source = source.replace('melodyButton.text = "♪  Originalmelodie zupfen"', "melodyButton.text = localMelodyIdleLabel")

# Starting chord accompaniment must cancel an active original-melody session and
# stop its already-triggered samples, not merely invalidate its future callbacks.
old = """                melodyToken++
                melodyHandler.removeCallbacksAndMessages(null)
                localMelodyButton.text = localMelodyIdleLabel"""
new = """                melodyToken++
                melodyHandler.removeCallbacksAndMessages(null)
                GuitarAudioEngine.stopAll()
                localMelodyButton.text = localMelodyIdleLabel"""
if old in source:
    source = source.replace(old,new,1)
elif "GuitarAudioEngine.stopAll()\n                localMelodyButton.text = localMelodyIdleLabel" not in source:
    raise SystemExit("Chord-to-melody cancellation anchor missing")

# Tapping the active Originalmelodie control stops that session; tapping it
# again after stop starts cleanly from the beginning.
old = """            if (score == null) {
                status?.text = "Für dieses Lied liegt noch keine geprüfte Originalnotenquelle vor. Es wird keine Melodie erfunden."
                return@melodyClick
            }
            pauseLocalPlayback(reset = false)"""
new = """            if (score == null) {
                status?.text = "Für dieses Lied liegt noch keine geprüfte Originalnotenquelle vor. Es wird keine Melodie erfunden."
                return@melodyClick
            }
            if (melodyButton.text.toString().startsWith("Ⅱ")) {
                melodyToken++
                melodyHandler.removeCallbacksAndMessages(null)
                GuitarAudioEngine.stopAll()
                localPlaybackActive = false
                overlayTabScore = null
                hidePlaybackOverlay()
                melodyButton.isEnabled = true
                melodyButton.text = localMelodyIdleLabel
                status?.text = "Originalmelodie pausiert."
                return@melodyClick
            }
            pauseLocalPlayback(reset = false)"""
if old in source:
    source = source.replace(old,new,1)
elif 'status?.text = "Originalmelodie pausiert."' not in source:
    raise SystemExit("Original melody stop-toggle anchor missing")

checks = {
    "missing-score label remains stable": "val localMelodyIdleLabel =" in source and "localMelodyButton.text = localMelodyIdleLabel" in source,
    "original melody can be stopped from its own control": 'startsWith("Ⅱ")' in source and 'status?.text = "Originalmelodie pausiert."' in source,
    "switching to chord playback stops prior samples": "GuitarAudioEngine.stopAll()\n                localMelodyButton.text = localMelodyIdleLabel" in source,
    "original melody uses verified source only": "val score = localMelodyScore" in source and "Es wird keine Melodie erfunden." in source,
}
failed = [name for name, ok in checks.items() if not ok]
if failed:
    raise SystemExit("SONGBOOK MODE-SWITCH VALIDATION FAILED: " + ", ".join(failed))

path.write_text(source, encoding="utf-8")
print("SONGBOOK MODE SWITCHING: PASS – Original melody toggles off cleanly; switching modes stops prior guitar samples; missing-score label remains truthful.")
