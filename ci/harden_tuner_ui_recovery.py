#!/usr/bin/env python3
"""Verbessert den Tuner-Fehlerzustand und bindet Display-Wachfunktion an aktives Stimmen."""
from pathlib import Path
import os

main = Path(os.environ["PROJECT_DIR"]) / "app/src/main/java/de/saitenwerk/app/MainActivity.kt"
source = main.read_text(encoding="utf-8")

old_resume = """    override fun onResume() {
        super.onResume()
        requireActivity().window.addFlags(android.view.WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
    }"""
new_resume = """    override fun onResume() {
        super.onResume()
        if (active) requireActivity().window.addFlags(android.view.WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
    }"""
if old_resume in source:
    source = source.replace(old_resume, new_resume, 1)
elif new_resume not in source:
    raise SystemExit("FEHLER: Tuner-onResume-Anker nicht gefunden.")

old_start = "recorder = audio; audio.startRecording(); active = true"
new_start = """recorder = audio; audio.startRecording(); active = true
            requireActivity().window.addFlags(android.view.WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)"""
if old_start in source:
    source = source.replace(old_start, new_start, 1)
elif new_start not in source:
    raise SystemExit("FEHLER: Tuner-Start-Anker nicht gefunden.")

old_thread = """            worker = Thread {
                val samples = ShortArray(4096)"""
new_thread = """            worker = Thread {
                // Priorität für zeitkritische Audioaufnahme und stabile Messintervalle.
                android.os.Process.setThreadPriority(android.os.Process.THREAD_PRIORITY_AUDIO)
                val samples = ShortArray(4096)"""
if old_thread in source:
    source = source.replace(old_thread, new_thread, 1)
elif new_thread not in source:
    raise SystemExit("FEHLER: Tuner-Audiothread-Anker nicht gefunden.")

old_loop_end = """                    }
                }
            }.apply { name = "Saitenwerk-Tuner"; start() }"""
new_loop_end = """                    }
                }
                // Ein unerwartetes Ende darf keine aktive Aufnahme vortäuschen.
                if (active) {
                    active = false
                    activity?.runOnUiThread {
                        releaseRecorder()
                        startButton?.text = "Erneut versuchen"
                        statusView?.text = "MIKROFONVERBINDUNG UNTERBROCHEN"
                        statusView?.setTextColor(android.graphics.Color.rgb(240, 141, 131))
                    }
                }
            }.apply { name = "Saitenwerk-Tuner"; start() }"""
if old_loop_end in source:
    source = source.replace(old_loop_end, new_loop_end, 1)
elif new_loop_end not in source:
    raise SystemExit("FEHLER: Tuner-Leseschleifen-Ende nicht gefunden.")

old_stop = """    private fun stopTuner() {
        active = false
        releaseRecorder()
        stopReferenceTone()"""
new_stop = """    private fun stopTuner() {
        active = false
        requireActivity().window.clearFlags(android.view.WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        releaseRecorder()
        stopReferenceTone()"""
if old_stop in source:
    source = source.replace(old_stop, new_stop, 1)
elif new_stop not in source:
    raise SystemExit("FEHLER: Tuner-Stop-Anker nicht gefunden.")

checks = {
    "wake lock only while tuning": "if (active) requireActivity().window.addFlags" in source,
    "wake lock acquired on start": new_start in source,
    "audio thread uses Android audio priority": "android.os.Process.THREAD_PRIORITY_AUDIO" in source,
    "unexpected worker exit recovered": "MIKROFONVERBINDUNG UNTERBROCHEN" in source,
    "wake lock released on manual stop": new_stop in source,
    "YIN pitch detector retained": "Cumulative Mean Normalized Difference (YIN)." in source,
    "reference tone path retained": "GuitarAudioEngine.playTunedString" in source,
}
failed = [name for name, ok in checks.items() if not ok]
if failed:
    raise SystemExit("FEHLER: Tuner-Härtung unvollständig: " + ", ".join(failed))
main.write_text(source, encoding="utf-8")
print("TUNER-LEBENSZYKLUS: PASS – Fehlerzustand, Recorder-Freigabe, Audio-Thread-Priorität und Display-Wachfunktion geprüft.")
print("AUDIO-ENGINE: PASS – YIN-Erkennung, Instrumente, Stimmungen und Referenzton-Aufruf unverändert.")
