from pathlib import Path
import os

root = Path(os.environ["PROJECT_DIR"])
path = root / "app/src/main/java/de/saitenwerk/app/MainActivity.kt"
source = path.read_text(encoding="utf-8")

def replace_once(old: str, new: str, label: str) -> None:
    global source
    count = source.count(old)
    if count == 0 and new in source:
        return
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one anchor, found {count}")
    source = source.replace(old, new, 1)

# Every queued readiness request is bound to the playback generation in
# which it was created. stopAll() advances that generation so stale callbacks
# from a previous mode cannot start audio after a stop or mode switch.
replace_once(
    """    private var progressionTask: Runnable? = null
    private val openFrequencies""",
    """    private var progressionTask: Runnable? = null
    private var playbackGeneration: Long = 0L
    private val openFrequencies""",
    "add playback generation"
)

# SoundPool load callbacks may arrive on its internal thread. Marshal readiness
# bookkeeping onto the engine's Handler and serialize it with start/stop calls.
replace_once(
    """        created.setOnLoadCompleteListener { _, sampleId, status ->
            if (status == 0) loadedIds.add(sampleId)
            if (loadedIds.size == 6) {
                val ready = pendingActions.toList()
                pendingActions.clear()
                ready.forEach { it.invoke() }
            }
        }""",
    """        created.setOnLoadCompleteListener { _, sampleId, status ->
            handler.post {
                synchronized(GuitarAudioEngine) {
                    if (status == 0) loadedIds.add(sampleId)
                    if (loadedIds.size == 6) {
                        val ready = pendingActions.toList()
                        pendingActions.clear()
                        ready.forEach { action -> runCatching { action.invoke() } }
                    }
                }
            }
        }""",
    "serialize SoundPool load completion"
)

replace_once(
    """    private fun whenReady(context: android.content.Context, action: () -> Unit) {
        initialize(context)
        if (loadedIds.size == 6) action() else pendingActions.add(action)
    }""",
    """    @Synchronized
    private fun whenReady(context: android.content.Context, action: () -> Unit) {
        initialize(context)
        val requestGeneration = playbackGeneration
        val guardedAction = {
            if (requestGeneration == playbackGeneration) action()
        }
        if (loadedIds.size == 6) guardedAction() else pendingActions.add(guardedAction)
    }""",
    "serialize audio readiness requests"
)

# Stop only cancels work belonging to the previous session. Keep the SoundPool
# and loaded sample IDs alive so the next mode can immediately schedule audio.
start = source.find("    fun stopAll() {", source.find("object GuitarAudioEngine"))
end = source.find("\n    }\n}", start)
if start < 0 or end < 0:
    raise SystemExit("stopAll(): exact method boundaries not found")
old_stop = source[start:end + 6]
new_stop = """    @Synchronized
    fun stopAll() {
        playbackGeneration++
        progressionTask?.let { handler.removeCallbacks(it) }
        progressionTask = null
        scheduled.toList().forEach { task -> handler.removeCallbacks(task) }
        scheduled.clear()

        val player = pool
        activeStreams.toList().forEach { stream ->
            runCatching { player?.stop(stream) }
        }
        activeStreams.clear()

        // Pending actions belong to the stopped session and must not leak into
        // the next one. Access is serialized with whenReady/load callbacks.
        pendingActions.clear()
    }"""
source = source[:start] + new_stop + source[end + 6:]

checks = {
    "SoundPool callback is serialized": "handler.post {\n                synchronized(GuitarAudioEngine)" in source,
    "readiness queue is synchronized": "@Synchronized\n    private fun whenReady" in source,
    "stopAll is synchronized": "@Synchronized\n    fun stopAll()" in source,
    "generation advances on stop": "playbackGeneration++" in source,
    "queued actions are generation guarded": "if (requestGeneration == playbackGeneration) action()" in source,
    "single stop cleanup": source.count("SAITENWERK_AUDIO_STOP_ALL_STREAMS_V1") == 0,
    "samples stay loaded after stop": "loadedIds.clear()" not in source,
}
failed = [name for name, ok in checks.items() if not ok]
if failed:
    raise SystemExit("GUITAR AUDIO RESTART VALIDATION FAILED: " + ", ".join(failed))

path.write_text(source, encoding="utf-8")
print("GUITAR AUDIO RESTART: PASS – SoundPool readiness, pending actions and stop cleanup are serialized; loaded samples remain reusable across playback modes.")
