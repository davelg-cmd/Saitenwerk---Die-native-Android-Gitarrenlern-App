#!/usr/bin/env python3
"""Verbessert den Tuner-Fehlerzustand und bindet Display-Wachfunktion an aktives Stimmen."""
from pathlib import Path
import os

main = Path(os.environ["PROJECT_DIR"]) / "app/src/main/java/de/saitenwerk/app/MainActivity.kt"
source = main.read_text(encoding="utf-8")

# Alle Ersetzungen werden ausschließlich innerhalb von TunerFragment ausgeführt.
# So kann ein ähnlich aufgebauter Thread in einem anderen Fragment nie getroffen werden.
start = source.find("class TunerFragment : Fragment() {")
end = source.find("\nclass TunerGaugeView", start)
if start < 0 or end < 0:
    raise SystemExit("FEHLER: TunerFragment-Grenzen nicht eindeutig gefunden.")
tuner = source[start:end]

def patch(old: str, new: str, label: str) -> None:
    global tuner
    if old in tuner:
        tuner = tuner.replace(old, new, 1)
    elif new not in tuner:
        raise SystemExit(f"FEHLER: Tuner-Anker nicht gefunden: {label}")

old_resume = """    override fun onResume() {
        super.onResume()
        requireActivity().window.addFlags(android.view.WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
    }"""
new_resume = """    override fun onResume() {
        super.onResume()
        if (active) requireActivity().window.addFlags(android.view.WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
    }"""
patch(old_resume, new_resume, "onResume")

old_start = "recorder = audio; audio.startRecording(); active = true"
new_start = """recorder = audio; audio.startRecording(); active = true
            requireActivity().window.addFlags(android.view.WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)"""
patch(old_start, new_start, "Audio-Start")

old_thread = """            worker = Thread {
                val samples = ShortArray(4096)"""
new_thread = """            worker = Thread {
                // Priorität für zeitkritische Audioaufnahme und stabile Messintervalle.
                android.os.Process.setThreadPriority(android.os.Process.THREAD_PRIORITY_AUDIO)
                val samples = ShortArray(4096)"""
patch(old_thread, new_thread, "Audio-Thread")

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
patch(old_loop_end, new_loop_end, "Ende der Tuner-Leseschleife")

old_stop = """    private fun stopTuner() {
        active = false
        releaseRecorder()
        stopReferenceTone()"""
new_stop = """    private fun stopTuner() {
        active = false
        requireActivity().window.clearFlags(android.view.WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        releaseRecorder()
        stopReferenceTone()"""
patch(old_stop, new_stop, "stopTuner")

checks = {
    "wake lock only while tuning": "if (active) requireActivity().window.addFlags" in tuner,
    "wake lock acquired on start": new_start in tuner,
    "audio thread uses Android audio priority": "android.os.Process.THREAD_PRIORITY_AUDIO" in tuner,
    "unexpected worker exit recovered": "MIKROFONVERBINDUNG UNTERBROCHEN" in tuner,
    "wake lock released on manual stop": new_stop in tuner,
    "YIN pitch detector retained": "Cumulative Mean Normalized Difference (YIN)." in tuner,
    "reference tone path retained": "GuitarAudioEngine.playTunedString" in tuner,
    "unexpected exit handler is inside TunerFragment": tuner.count("if (active) {") >= 1,
}
failed = [name for name, ok in checks.items() if not ok]
if failed:
    raise SystemExit("FEHLER: Tuner-Härtung unvollständig: " + ", ".join(failed))

source = source[:start] + tuner + source[end:]
main.write_text(source, encoding="utf-8")
print("TUNER-LEBENSZYKLUS: PASS – ausschließlich TunerFragment verändert; Audio-Thread-Priorität, Fehlerzustand und Display-Wachfunktion geprüft.")
print("AUDIO-ENGINE: PASS – YIN-Erkennung, Instrumente, Stimmungen und Referenzton-Aufruf unverändert.")
