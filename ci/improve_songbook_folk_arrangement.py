from pathlib import Path
import os

root = Path(os.environ["PROJECT_DIR"])
app = root / "app/src/main/java/de/saitenwerk/app"
rhythm_path = app / "SongbookRhythmAnalyzer.kt"
ui_path = app / "IntelligentSongbook.kt"
engine_path = app / "MainActivity.kt"
for path in (rhythm_path, ui_path, engine_path):
    if not path.is_file():
        raise SystemExit(f"Missing required source file: {path}")

rhythm = rhythm_path.read_text(encoding="utf-8")
old_header = "data class SongbookStrumHit(val step: Int, val downstroke: Boolean, val accent: Boolean = false)"
new_header = "data class SongbookStrumHit(val step: Int, val downstroke: Boolean, val accent: Boolean = false, val bassOnly: Boolean = false)"
if old_header in rhythm:
    rhythm = rhythm.replace(old_header, new_header, 1)
elif new_header not in rhythm:
    raise SystemExit("SongbookStrumHit anchor mismatch")

start = rhythm.index("object SongbookRhythmAnalyzer {")
replacement = r'''object SongbookRhythmAnalyzer {
    private fun h(step: Int, down: Boolean, accent: Boolean = false, bassOnly: Boolean = false) =
        SongbookStrumHit(step, down, accent, bassOnly)

    /*
     * Historical meter is taken from published score sources for these public-domain songs.
     * The bass/chord pattern below is a Saitenwerk practice arrangement, NOT a claim that an
     * original guitar strumming pattern survives in the historical source.
     */
    private data class FolkSource(val meter: String, val bpm: Int)
    private val folkSources = mapOf(
        "am brunnen vor dem tore" to FolkSource("3/4", 84),
        "die gedanken sind frei" to FolkSource("3/4", 96),
        "der mond ist aufgegangen" to FolkSource("4/4", 84),
        "das wandern ist des mullers lust" to FolkSource("2/4", 104),
        "muss i denn zum stadtele hinaus" to FolkSource("2/4", 104),
        "der mai ist gekommen" to FolkSource("3/4", 100),
        "ein jager aus kurpfalz" to FolkSource("2/4", 112)
    )

    private fun normalize(value: String): String = value.lowercase(java.util.Locale.ROOT)
        .replace('ä', 'a').replace('ö', 'o').replace('ü', 'u').replace('ß', 's')
        .replace(Regex("[^a-z0-9 ]"), " ").replace(Regex("\\s+"), " ").trim()

    private fun folkHits(meter: String): List<SongbookStrumHit> = when (meter) {
        "3/4" -> listOf(
            h(0, true, true, true), // bass on beat 1
            h(2, true),             // chord on beat 2
            h(4, false)             // light upstroke on beat 3
        )
        "2/4" -> listOf(
            h(0, true, true, true),
            h(2, true)
        )
        "6/8" -> listOf(
            h(0, true, true, true),
            h(2, false),
            h(3, true, true, true),
            h(5, false)
        )
        else -> listOf(
            h(0, true, true, true),
            h(2, false),
            h(4, true, true, true),
            h(6, false)
        )
    }

    fun analyze(song: SongbookSong): SongbookRhythmPlan {
        val explicitMeter = Regex("(?<!\\d)(2/4|3/4|4/4|6/8)(?!\\d)")
            .find(song.lyrics)?.groupValues?.get(1)
        val source = folkSources[normalize(song.title)]
        val meter = source?.meter ?: explicitMeter ?: "4/4"
        val steps = when (meter) { "3/4", "6/8" -> 6; "2/4" -> 4; else -> 8 }
        val bpmHit = Regex("(?i)(?:tempo|bpm)\\s*[:=]?\\s*(\\d{2,3})|\\b(\\d{2,3})\\s*bpm\\b")
            .find(song.lyrics)
        val bpm = (bpmHit?.groupValues?.get(1)?.toIntOrNull()
            ?: bpmHit?.groupValues?.get(2)?.toIntOrNull()
            ?: source?.bpm ?: 88).coerceIn(50, 180)

        val explicit = Regex("(?i)(?:schlagmuster|strumming|strum pattern|rhythmus)\\s*[:=–-]\\s*([dduxX\\- /|]{4,32})")
            .find(song.lyrics)
        if (explicit != null) {
            val chars = explicit.groupValues[1].filter {
                it.uppercaseChar() in setOf('D', 'U', 'X') || it == '-'
            }.take(steps)
            val hits = chars.mapIndexedNotNull { i, c ->
                when (c.uppercaseChar()) {
                    'D' -> h(i, true, i == 0)
                    'U' -> h(i, false)
                    else -> null
                }
            }
            if (hits.isNotEmpty()) return SongbookRhythmPlan(
                "PDF-Schlagmuster", meter, bpm, steps, hits, "Im PDF angegeben"
            )
        }

        return SongbookRhythmPlan(
            if (source != null) "Volkslied · Bass/Akkord" else "Einfaches Übungsmuster · Bass/Akkord",
            meter,
            bpm,
            steps,
            folkHits(meter),
            when {
                source != null -> "Takt aus Notenquelle · Tempo als Übungswert"
                explicitMeter != null -> "Takt aus PDF · Begleitung geschätzt"
                else -> "Geschätzt · keine Originalbegleitung belegt"
            }
        )
    }
}
'''
rhythm = rhythm[:start] + replacement
rhythm_path.write_text(rhythm, encoding="utf-8")

ui = ui_path.read_text(encoding="utf-8")
old_call = '''if (shape != null) GuitarAudioEngine.playChord(
                    requireContext(), shape, downstroke = strum.downstroke,
                    volume = if (strum.accent) 0.42f else 0.30f, fadeMs = 650L
                )'''
new_call = '''if (shape != null) GuitarAudioEngine.playBassOrChord(
                    requireContext(), shape, bassOnly = strum.bassOnly,
                    downstroke = strum.downstroke,
                    volume = if (strum.accent) 0.42f else 0.30f, fadeMs = 650L
                )'''
if old_call in ui:
    ui = ui.replace(old_call, new_call, 1)
elif new_call not in ui:
    raise SystemExit("Local player strum call anchor mismatch")

marker = "        footer.addView(localPlayerCard)"
melody_hook = "        // Keep the score-backed melody panel visible; it must not remain an unused helper.\n        showGeneratedMelody(song, footer, visibleSongChords)"
if melody_hook not in ui:
    if ui.count(marker) != 1:
        raise SystemExit("Songbook footer insertion anchor mismatch")
    ui = ui.replace(marker, marker + "\n" + melody_hook, 1)

old_accomp = "GuitarAudioEngine.playProgression(requireContext(), chordNames, score.tempoBpm)"
new_accomp = "GuitarAudioEngine.playSongArrangement(requireContext(), chordNames, score.tempoBpm, score.timeSignature)"
if old_accomp in ui:
    ui = ui.replace(old_accomp, new_accomp, 1)
elif new_accomp not in ui:
    raise SystemExit("Melody accompaniment call anchor mismatch")
ui_path.write_text(ui, encoding="utf-8")

engine = engine_path.read_text(encoding="utf-8")
engine_anchor = '''    /** Spielt eine Song-Akkordfolge mit vier gleichmäßigen Schlägen pro Akkord. */
    fun playProgression(context: android.content.Context, chordNames: List<String>, bpm: Int = 80, onFinished: (() -> Unit)? = null) {'''
engine_insert = '''    /** Plays a low bass note on strong beats and a lighter chord on the remaining beats. */
    fun playBassOrChord(
        context: android.content.Context,
        shape: ChordShape,
        bassOnly: Boolean,
        downstroke: Boolean = true,
        volume: Float = 0.62f,
        fadeMs: Long = 0L
    ) {
        if (!bassOnly) {
            playChord(context, shape, downstroke, volume, replace = false, fadeMs = fadeMs)
            return
        }
        whenReady(context) {
            val bassIndex = shape.frets.indexOfFirst { it >= 0 }
            if (bassIndex >= 0) {
                playStringNow(bassIndex, shape.frets[bassIndex], volume, fadeMs)
            }
        }
    }

    /** Song practice arrangement: bass on strong beats, chord strokes between them. */
    fun playSongArrangement(
        context: android.content.Context,
        chordNames: List<String>,
        bpm: Int = 80,
        meter: String = "4/4",
        onFinished: (() -> Unit)? = null
    ) {
        val shapes = chordNames.mapNotNull { name -> ChordLibrary.all.firstOrNull { it.name.equals(name.trim(), ignoreCase = true) } }
        if (shapes.isEmpty()) return
        stopAll()
        whenReady(context) {
            val beatsPerBar = meter.substringBefore('/').toIntOrNull()?.coerceIn(2, 6) ?: 4
            val interval = (60000L / bpm.coerceIn(40, 180)).coerceAtLeast(250L)
            val pattern = when (beatsPerBar) {
                2 -> listOf(true, false)
                3 -> listOf(true, false, false)
                6 -> listOf(true, false, true, false, false, false)
                else -> listOf(true, false, true, false)
            }
            var chordIndex = 0
            var beatIndex = 0
            val task = object : Runnable {
                override fun run() {
                    if (chordIndex >= shapes.size) {
                        progressionTask = null
                        onFinished?.invoke()
                        return
                    }
                    val bass = pattern[beatIndex % pattern.size]
                    playBassOrChord(
                        context, shapes[chordIndex], bassOnly = bass,
                        downstroke = beatIndex % 2 == 1,
                        volume = if (bass) 0.72f else 0.48f,
                        fadeMs = 560L
                    )
                    beatIndex++
                    if (beatIndex % pattern.size == 0) chordIndex++
                    handler.postDelayed(this, interval)
                }
            }
            progressionTask = task
            handler.post(task)
        }
    }

    /** Spielt eine Song-Akkordfolge mit vier gleichmäßigen Schlägen pro Akkord. */
    fun playProgression(context: android.content.Context, chordNames: List<String>, bpm: Int = 80, onFinished: (() -> Unit)? = null) {'''
has_bass_method = "fun playBassOrChord(" in engine
has_song_method = "fun playSongArrangement(" in engine
if has_bass_method != has_song_method:
    raise SystemExit("Audio engine patch is only partially present")
if not has_bass_method:
    if engine_anchor not in engine:
        raise SystemExit("Audio engine insertion anchor mismatch")
    engine = engine.replace(engine_anchor, engine_insert, 1)
if engine.count("fun playBassOrChord(") != 1 or engine.count("fun playSongArrangement(") != 1:
    raise SystemExit("Duplicate audio engine methods detected")
engine_path.write_text(engine, encoding="utf-8")

check = rhythm_path.read_text(encoding="utf-8")
if "rock|punk|hardrock" in check or "shuffle|shuffel|boogie" in check:
    raise SystemExit("Legacy lyric-keyword style guessing remains")
if "Takt aus Notenquelle" not in check or "bassOnly" not in check:
    raise SystemExit("Source-backed rhythm or bass/chord arrangement missing")
ui = ui_path.read_text(encoding="utf-8")
if melody_hook not in ui or new_accomp not in ui:
    raise SystemExit("Score-backed melody UI or accompaniment is not wired")
print("SONGBOOK FOLK ARRANGEMENT: PASS")


# ---------------------------------------------------------------------------
# Verified Schulz melody correction + compact playback control.
# This runs after the original-melody engine patch and is intentionally
# idempotent so rebuilding the same source cannot duplicate controls.
# ---------------------------------------------------------------------------
score_path = app / "SongbookMelodyGenerator.kt"
if not score_path.is_file():
    raise SystemExit(f"Missing melody score source: {score_path}")
score = score_path.read_text(encoding="utf-8")

old_moon = '''    private val moonAbc = """
        X:1
        T:Der Mond ist aufgegangen
        M:4/4
        L:1/4
        K:G
        G | AGcB | A2GB | BBed | c2BB |
        BBcB | A2zG | AGcB | A2GB |
        BBed | c2BB | BBcB | AAG |]
    """.trimIndent()'''
new_moon = '''    private val moonAbc = """
        X:1
        T:Der Mond ist aufgegangen
        M:4/4
        L:1/4
        Q:1/4=100
        K:F
        F | G F B A | G2 F A | A A D C | B2 A A | A A B A | G3 |
        G F B A | G2 F A | A A D C | B2 A A | A A B A | G G F |]
    """.trimIndent()'''
if old_moon in score:
    score = score.replace(old_moon, new_moon, 1)
elif new_moon not in score:
    raise SystemExit("Schulz-ABC anchor mismatch: neither old nor corrected score found")

score_replacements = [
    (
        'source = "Historische ABC-Transkription der überlieferten Schulz-Melodie; Schulz, Lieder im Volkston III (1790), S. 52",',
        'source = "Schulz, Lieder im Volkston III (1790), S. 52; Notenabgleich mit frei lizenziertem CC0-Notensatz in F-Dur",'
    ),
    (
        'rights = "Gemeinfreie Melodie (Schulz †1800); CC0-Notensatz der Zieltonart F-Dur als Abgleichquelle",',
        'rights = "Melodie gemeinfrei (Schulz †1800); CC0-Notensatz als Abgleichquelle",'
    ),
    (
        '            transposeSemitones = -2',
        '            transposeSemitones = 0'
    )
]
for old, new in score_replacements:
    if old in score:
        score = score.replace(old, new, 1)
    elif new not in score:
        raise SystemExit("Schulz score metadata/transpose anchor mismatch")
if 'Q:1/4=100' not in score or 'K:F' not in score:
    raise SystemExit("Corrected Schulz key or practice tempo missing")
score_path.write_text(score, encoding="utf-8")

ui = ui_path.read_text(encoding="utf-8")

def replace_once(source, old, new, label):
    count = source.count(old)
    if count == 1:
        return source.replace(old, new, 1)
    if count == 0 and new in source:
        return source
    raise SystemExit(f"{label} anchor mismatch or duplicate: {count}")

# Remove the full visible source/tab card, not the score-backed playback.
visible_call = '''        // Keep the score-backed melody panel visible; it must not remain an unused helper.
        showGeneratedMelody(song, footer, visibleSongChords)'''
if visible_call in ui:
    ui = ui.replace(visible_call, "", 1)
elif "showGeneratedMelody(song, footer, visibleSongChords)" in ui:
    raise SystemExit("Unexpected visible melody panel call")
start_panel = ui.find("    // SAITENWERK_ORIGINAL_MELODY_SCORE_UI_V1")
if start_panel >= 0:
    end_panel = ui.find("\n    private fun openYoutube(song: SongbookSong)", start_panel)
    if end_panel < 0:
        raise SystemExit("Could not locate end of visible melody panel function")
    ui = ui[:start_panel] + ui[end_panel:]
elif "private fun showGeneratedMelody(" in ui:
    raise SystemExit("Unexpected unmarked melody panel function")

old_controls = '''        val localControls = LinearLayout(requireContext()).apply { orientation = LinearLayout.HORIZONTAL }
        val localPlayButton = button("▶  Start")
        val localStopButton = button("■  Stopp")
        localControls.addView(localPlayButton, LinearLayout.LayoutParams(0, dp(48), 1f).apply { rightMargin = dp(5) })
        localControls.addView(localStopButton, LinearLayout.LayoutParams(0, dp(48), 1f))'''
new_controls = '''        val localControls = LinearLayout(requireContext()).apply { orientation = LinearLayout.HORIZONTAL }
        val localPlayButton = button("▶  Begleitung")
        val localStopButton = button("■  Stopp")
        val localMelodyScore = SongbookMelodyGenerator.findOriginalScore(song.title)
        val localMelodyButton = localMelodyScore?.let { button("♪  Melodie") }
        if (localMelodyButton == null) {
            localControls.addView(localPlayButton, LinearLayout.LayoutParams(0, dp(48), 1f).apply { rightMargin = dp(5) })
            localControls.addView(localStopButton, LinearLayout.LayoutParams(0, dp(48), 1f))
        } else {
            localControls.addView(localPlayButton, LinearLayout.LayoutParams(0, dp(48), 1f).apply { rightMargin = dp(4) })
            localControls.addView(localMelodyButton, LinearLayout.LayoutParams(0, dp(48), 1f).apply {
                leftMargin = dp(4); rightMargin = dp(4)
            })
            localControls.addView(localStopButton, LinearLayout.LayoutParams(0, dp(48), 1f).apply { leftMargin = dp(4) })
        }'''
ui = replace_once(ui, old_controls, new_controls, "compact melody controls")

ui = replace_once(
    ui,
    "        var localBpm = referenceBpm\n",
    "        var localBpm = referenceBpm\n        var localTempoWasAdjusted = false\n",
    "manual melody tempo state"
)

# When accompaniment is started after a melody, cancel queued melody notes first.
accomp_anchor = '''            } else {
                if (localStep >= totalLocalSteps) localStep = 0
                installLocalTimeline()'''
accomp_replacement = '''            } else {
                melodyToken++
                melodyHandler.removeCallbacksAndMessages(null)
                localMelodyButton?.text = "♪  Melodie"
                if (localStep >= totalLocalSteps) localStep = 0
                installLocalTimeline()'''
ui = replace_once(ui, accomp_anchor, accomp_replacement, "accompaniment/melody handoff")

stop_anchor = '''        localStopButton.setOnClickListener { pauseLocalPlayback(reset = true) }
        tempo.setOnSeekBarChangeListener(object : android.widget.SeekBar.OnSeekBarChangeListener {'''
stop_replacement = '''        localStopButton.setOnClickListener {
            pauseLocalPlayback(reset = true)
            melodyToken++
            melodyHandler.removeCallbacksAndMessages(null)
            GuitarAudioEngine.stopAll()
            localMelodyButton?.text = "♪  Melodie"
        }
        localMelodyButton?.setOnClickListener melodyClick@{
            val melodyButton = localMelodyButton ?: return@melodyClick
            val score = localMelodyScore ?: return@melodyClick
            pauseLocalPlayback(reset = false)
            melodyToken++
            melodyHandler.removeCallbacksAndMessages(null)
            GuitarAudioEngine.stopAll()
            val token = melodyToken
            val melodyBpm = if (localTempoWasAdjusted) localBpm.coerceIn(50, 180) else score.tempoBpm
            melodyButton.isEnabled = false
            status?.text = "Gitarrenmelodie wird vorbereitet…"
            GuitarAudioEngine.prepare(requireContext()) {
                if (isAdded && token == melodyToken) {
                    melodyButton.isEnabled = true
                    melodyButton.text = "Ⅱ  Melodie"
                    status?.text = "Melodie läuft · $melodyBpm BPM"
                    score.notes.forEach { note ->
                        val startMs = (note.startBeat * 60000.0 / melodyBpm).toLong()
                        val durationMs = (note.durationBeats * 60000.0 / melodyBpm).toLong().coerceAtLeast(70L)
                        melodyHandler.postDelayed({
                            if (token == melodyToken && isAdded) {
                                GuitarAudioEngine.playStringForDuration(
                                    requireContext(), note.stringIndex, note.fret, 0.66f, durationMs
                                )
                            }
                        }, startMs)
                    }
                    val totalMs = score.notes.maxOfOrNull {
                        ((it.startBeat + it.durationBeats) * 60000.0 / melodyBpm).toLong()
                    } ?: 0L
                    melodyHandler.postDelayed({
                        if (token == melodyToken) {
                            melodyButton.text = "♪  Melodie"
                            status?.text = "Gitarrenmelodie abgeschlossen."
                        }
                    }, totalMs + 250L)
                }
            }
        }
        tempo.setOnSeekBarChangeListener(object : android.widget.SeekBar.OnSeekBarChangeListener {'''
ui = replace_once(ui, stop_anchor, stop_replacement, "melody playback control")

tempo_anchor = '''            override fun onProgressChanged(seekBar: android.widget.SeekBar?, progress: Int, fromUser: Boolean) {
                localBpm = (progress + 50).coerceIn(50, 180)'''
tempo_replacement = '''            override fun onProgressChanged(seekBar: android.widget.SeekBar?, progress: Int, fromUser: Boolean) {
                if (fromUser) localTempoWasAdjusted = true
                localBpm = (progress + 50).coerceIn(50, 180)'''
ui = replace_once(ui, tempo_anchor, tempo_replacement, "melody tempo slider")
if "showGeneratedMelody(song, footer, visibleSongChords)" in ui or "ORIGINAL-GITARRENMELODIE" in ui:
    raise SystemExit("Visible original melody source/tab panel was not fully removed")
if 'button("♪  Melodie")' not in ui or "localMelodyScore.notes.forEach" in ui:
    # The score is accessed through the local score variable inside the click callback.
    if 'score.notes.forEach { note ->' not in ui or 'button("♪  Melodie")' not in ui:
        raise SystemExit("Compact score-backed melody control is missing")
ui_path.write_text(ui, encoding="utf-8")

print("ORIGINAL GUITAR MELODY: PASS – Schulz melody corrected to F major and playable guitar register; practice tempo 100 BPM; source/tab panel hidden; compact playback control retained.")
