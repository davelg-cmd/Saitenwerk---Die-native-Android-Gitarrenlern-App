from pathlib import Path
import os

root = Path(os.environ["PROJECT_DIR"])
path = root / "app/src/main/java/de/saitenwerk/app/IntelligentSongbook.kt"
source = path.read_text(encoding="utf-8")

old = """        val hasSingAlongChords = song.chords.isNotEmpty() || visibleSongChords.isNotEmpty() ||
            chordMap.length() > 0 || lines.any { it.startsWith("[[CHORDS:") }
        val localMelodyButton = localMelodyScore?.let { button("♪  Originalmelodie zupfen") }
        val localSingAlongButton = if (hasSingAlongChords) button("♫  Gesang begleiten") else null"""
new = """        val hasSingAlongChords = song.chords.isNotEmpty() || visibleSongChords.isNotEmpty() ||
            chordMap.length() > 0 || lines.any { it.startsWith("[[CHORDS:") }
        // Keep all three playback modes visible for every song. A mode without
        // source material explains what is missing instead of silently vanishing.
        val localMelodyButton = button(
            if (localMelodyScore != null) "♪  Originalmelodie zupfen" else "♪  Originalmelodie · Noten fehlen"
        )
        val localSingAlongButton = button("♫  Gesang begleiten")"""
if source.count(old) != 1:
    if new not in source:
        raise SystemExit(f"Playback button anchor count {source.count(old)}; expected 1")

if old in source:
    source = source.replace(old,new,1)

old = """        localPlayButton.setOnClickListener {
            if (localPlaying) {"""
new = """        localPlayButton.setOnClickListener {
            if (!hasSingAlongChords) {
                status?.text = "Für dieses Lied sind noch keine Akkorde hinterlegt. Bitte zuerst Akkorde ergänzen."
                return@setOnClickListener
            }
            if (localPlaying) {"""
if source.count(old) != 1:
    if new not in source:
        raise SystemExit(f"Chord-play listener anchor count {source.count(old)}; expected 1")
if old in source:
    source = source.replace(old,new,1)

old = """        localMelodyButton?.setOnClickListener melodyClick@{
            val melodyButton = localMelodyButton ?: return@melodyClick
            val score = localMelodyScore ?: return@melodyClick"""
new = """        localMelodyButton.setOnClickListener melodyClick@{
            val melodyButton = localMelodyButton
            val score = localMelodyScore
            if (score == null) {
                status?.text = "Für dieses Lied liegt noch keine geprüfte Originalnotenquelle vor. Es wird keine Melodie erfunden."
                return@melodyClick
            }"""
if source.count(old) != 1:
    if new not in source:
        raise SystemExit(f"Original melody listener anchor count {source.count(old)}; expected 1")
if old in source:
    source = source.replace(old,new,1)

old = """        localSingAlongButton?.setOnClickListener singAlongClick@{
            val singAlongButton = localSingAlongButton ?: return@singAlongClick
            if (singAlongActive) {"""
new = """        localSingAlongButton.setOnClickListener singAlongClick@{
            val singAlongButton = localSingAlongButton
            if (!hasSingAlongChords) {
                status?.text = "Gesangsbegleitung ist für dieses Lied noch nicht vorbereitet: Es fehlen die Akkordangaben."
                return@singAlongClick
            }
            if (singAlongActive) {"""
if source.count(old) != 1:
    if new not in source:
        raise SystemExit(f"Sing-along listener anchor count {source.count(old)}; expected 1")
if old in source:
    source = source.replace(old,new,1)

# References to the now-always-present buttons no longer need nullable safe calls.
source = source.replace("localMelodyButton?.text =", "localMelodyButton.text =")
source = source.replace("localMelodyButton?.isEnabled =", "localMelodyButton.isEnabled =")
source = source.replace("localSingAlongButton?.text =", "localSingAlongButton.text =")
source = source.replace("localSingAlongButton?.isEnabled =", "localSingAlongButton.isEnabled =")

checks = {
    "three controls always constructed": 'val localMelodyButton = button(' in source and 'val localSingAlongButton = button("♫  Gesang begleiten")' in source,
    "original melody has truthful missing-score explanation": "Es wird keine Melodie erfunden." in source,
    "chord accompaniment handles missing chord source": "Bitte zuerst Akkorde ergänzen." in source,
    "sing-along handles missing chord source": "Es fehlen die Akkordangaben." in source,
    "all playback handlers remain wired": "localMelodyButton.setOnClickListener" in source and "localSingAlongButton.setOnClickListener" in source and "localPlayButton.setOnClickListener" in source,
    "existing verified score playback retained": "score.notes.forEach { note ->" in source and "GuitarAudioEngine.playStringForDuration(" in source,
    "no synthetic melody fallback introduced": "SongbookMelodyGenerator.generate(" not in source,
}
failed = [name for name, ok in checks.items() if not ok]
if failed:
    raise SystemExit("SONGBOOK ALL-MODES VALIDATION FAILED: " + ", ".join(failed))

path.write_text(source, encoding="utf-8")
print("SONGBOOK ALL-MODES: PASS – Akkord, Gesang und Originalmelodie controls are present on every song; unavailable source data produces a clear explanation; verified score playback remains unchanged.")
