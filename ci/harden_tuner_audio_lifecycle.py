#!/usr/bin/env python3
"""Sichert das geordnete Stoppen des Tuner-Audiothreads ab."""
from pathlib import Path
import os

root = Path(os.environ["PROJECT_DIR"])
path = root / "app/src/main/java/de/saitenwerk/app/MainActivity.kt"
source = path.read_text(encoding="utf-8")

old_read = """                    val n = audio.read(samples, 0, samples.size)
                    if (n > 2048) {"""
new_read = """                    val n = try {
                        audio.read(samples, 0, samples.size)
                    } catch (_: IllegalStateException) {
                        break
                    } catch (_: RuntimeException) {
                        if (active) resetPitchDisplay()
                        break
                    }
                    // Negative AudioRecord-Statuswerte bedeuten einen nicht behebbaren Lesefehler.
                    if (n < 0) break
                    if (n > 2048) {"""
if old_read in source:
    source = source.replace(old_read, new_read, 1)
elif new_read not in source:
    raise SystemExit("FEHLER: AudioRecord-Leseschleife nicht eindeutig gefunden.")

old_release = """    private fun releaseRecorder() {
        try { recorder?.stop() } catch (_: Exception) { }
        try { recorder?.release() } catch (_: Exception) { }
        recorder = null; worker = null
    }
    private fun stopTuner() {
        active = false
        releaseRecorder()
        stopReferenceTone()
        startButton?.text = "Stimmen starten"
        statusView?.text = "BEREIT · SAITE ANSCHLAGEN"
    }"""
new_release = """    private fun releaseRecorder() {
        // Erst die Leseschleife beenden, dann AudioRecord freigeben.
        active = false
        val audio = recorder
        val audioWorker = worker
        try { audio?.stop() } catch (_: IllegalStateException) { } catch (_: RuntimeException) { }

        if (audioWorker != null && audioWorker !== Thread.currentThread()) {
            try { audioWorker.join(350L) } catch (_: InterruptedException) {
                Thread.currentThread().interrupt()
            }
        }

        // Falls der Treiber den Read-Aufruf nicht durch stop() löst, release() als Fallback.
        if (audioWorker?.isAlive == true) {
            try { audio?.release() } catch (_: RuntimeException) { }
            try { audioWorker.join(150L) } catch (_: InterruptedException) {
                Thread.currentThread().interrupt()
            }
        } else {
            try { audio?.release() } catch (_: RuntimeException) { }
        }
        recorder = null
        worker = null
    }
    private fun stopTuner() {
        active = false
        releaseRecorder()
        stopReferenceTone()
        startButton?.text = "Stimmen starten"
        statusView?.text = "BEREIT · SAITE ANSCHLAGEN"
    }"""
if old_release in source:
    source = source.replace(old_release, new_release, 1)
elif not all(item in source for item in (
    "private fun releaseRecorder()",
    "audioWorker.join(350L)",
    "audioWorker?.isAlive == true",
    "audio?.release()",
    "private fun stopTuner()",
)):
    raise SystemExit("FEHLER: Recorder-Freigabe nicht eindeutig gefunden.")

required = [
    "audio.read(samples, 0, samples.size)",
    "if (n < 0) break",
    "audioWorker.join(350L)",
    "audioWorker?.isAlive == true",
    "audio?.release()",
    "private fun stopTuner()",
]
missing = [item for item in required if item not in source]
if missing:
    raise SystemExit("FEHLER: Tuner-Lifecycle-Absicherung unvollständig: " + ", ".join(missing))
if source.count("private fun releaseRecorder()") != 1 or source.count("private fun stopTuner()") != 1:
    raise SystemExit("FEHLER: Recorder-/Stop-Funktionen sind nicht eindeutig.")
path.write_text(source, encoding="utf-8")
print("TUNER-AUDIO-LIFECYCLE: PASS – Read-Fehler, negative Statuswerte, geordnetes Stoppen, begrenztes Join und Release-Fallback geprüft.")
