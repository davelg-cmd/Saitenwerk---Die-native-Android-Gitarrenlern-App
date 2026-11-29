#!/usr/bin/env python3
"""Preserve valid multi-choice chord selections when the dialog is dismissed with Back."""
from pathlib import Path
import os

path = Path(os.environ["PROJECT_DIR"]) / "app/src/main/java/de/saitenwerk/app/MainActivity.kt"
source = path.read_text(encoding="utf-8")
marker = "setOnCancelListener { applyChordSelection(false) }"
if marker not in source:
    old = '''                val selectionOrder = selectedChordNames.toMutableList()
                androidx.appcompat.app.AlertDialog.Builder(a, R.style.ThemeOverlay_Saitenwerk_Dialog)
                    .setTitle("Akkordfolge für den Gitarrenklang")
                    .setMultiChoiceItems(names, checked) { _, which, isChecked ->
                        checked[which] = isChecked
                        if (isChecked) {
                            if (names[which] !in selectionOrder) selectionOrder.add(names[which])
                        } else {
                            selectionOrder.remove(names[which])
                        }
                    }
                    .setPositiveButton("Übernehmen") { dialog, _ ->
                        val chosen = selectionOrder.filter { name ->
                            val index = names.indexOf(name)
                            index >= 0 && checked[index]
                        }
                        if (chosen.isNotEmpty() && (trainingMode != "changes" || chosen.size >= 2)) {
                            selectedChordNames.clear()
                            selectedChordNames.addAll(chosen)
                            selectedChords = selectedChordNames.mapNotNull { name -> ChordLibrary.all.firstOrNull { it.name == name } }
                            val ordered = org.json.JSONArray(selectedChordNames).toString()
                            prefs.edit().putString("learn_training_chords_ordered", ordered)
                                .putString("learn_strum_chords_ordered", ordered)
                                .putStringSet("learn_strum_chords", selectedChordNames.toSet())
                                .putString("learn_strum_chord", selectedChordNames.first())
                                .putStringSet("chord_training_selected_chords", selectedChordNames.toSet()).apply()
                            chordButton.text = "Akkorde · " + selectedChordNames.joinToString(" – ")
                            chordSequenceLabel.text = selectedChordNames.joinToString("   →   ")
                            chordDiagram.setChord(selectedChords.firstOrNull())
                            status.text = selectedChordNames.size.toString() + " Akkorde ausgewählt · ein Akkord pro Takt"
                        } else {
                            android.widget.Toast.makeText(a, if (trainingMode == "changes") "Wähle mindestens zwei Akkorde für Akkordwechsel." else "Bitte mindestens einen Akkord auswählen.", android.widget.Toast.LENGTH_SHORT).show()
                        }
                        dialog.dismiss()
                    }.setNegativeButton("Abbrechen", null).show()'''
    new = '''                val selectionOrder = selectedChordNames.toMutableList()
                fun applyChordSelection(showError: Boolean) {
                    val chosen = selectionOrder.filter { name ->
                        val index = names.indexOf(name)
                        index >= 0 && checked[index]
                    }
                    if (chosen.isNotEmpty() && (trainingMode != "changes" || chosen.size >= 2)) {
                        selectedChordNames.clear()
                        selectedChordNames.addAll(chosen)
                        selectedChords = selectedChordNames.mapNotNull { name -> ChordLibrary.all.firstOrNull { it.name == name } }
                        val ordered = org.json.JSONArray(selectedChordNames).toString()
                        prefs.edit().putString("learn_training_chords_ordered", ordered)
                            .putString("learn_strum_chords_ordered", ordered)
                            .putStringSet("learn_strum_chords", selectedChordNames.toSet())
                            .putString("learn_strum_chord", selectedChordNames.first())
                            .putStringSet("chord_training_selected_chords", selectedChordNames.toSet()).apply()
                        chordButton.text = "Akkorde · " + selectedChordNames.joinToString(" – ")
                        chordSequenceLabel.text = selectedChordNames.joinToString("   →   ")
                        chordDiagram.setChord(selectedChords.firstOrNull())
                        status.text = selectedChordNames.size.toString() + " Akkorde ausgewählt · ein Akkord pro Takt"
                    } else if (showError) {
                        android.widget.Toast.makeText(a, if (trainingMode == "changes") "Wähle mindestens zwei Akkorde für Akkordwechsel." else "Bitte mindestens einen Akkord auswählen.", android.widget.Toast.LENGTH_SHORT).show()
                    }
                }
                androidx.appcompat.app.AlertDialog.Builder(a, R.style.ThemeOverlay_Saitenwerk_Dialog)
                    .setTitle("Akkordfolge für den Gitarrenklang")
                    .setMultiChoiceItems(names, checked) { _, which, isChecked ->
                        checked[which] = isChecked
                        if (isChecked) {
                            if (names[which] !in selectionOrder) selectionOrder.add(names[which])
                        } else {
                            selectionOrder.remove(names[which])
                        }
                    }
                    // System-Zurück übernimmt eine gültige Auswahl; „Abbrechen“ verwirft sie bewusst.
                    .setOnCancelListener { applyChordSelection(false) }
                    .setPositiveButton("Übernehmen") { dialog, _ ->
                        applyChordSelection(true)
                        dialog.dismiss()
                    }.setNegativeButton("Abbrechen", null).show()'''
    if source.count(old) != 1:
        raise SystemExit("MEHRFACHAUSWAHL: Dialoganker nicht eindeutig gefunden.")
    source = source.replace(old, new, 1)
    path.write_text(source, encoding="utf-8")

checks = [
    "setOnCancelListener { applyChordSelection(false) }",
    'setNegativeButton("Abbrechen", null)',
    'putString("learn_training_chords_ordered", ordered)',
    'putStringSet("chord_training_selected_chords", selectedChordNames.toSet())',
]
missing = [item for item in checks if item not in source]
if missing:
    raise SystemExit("MEHRFACHAUSWAHL: Validierung fehlgeschlagen: " + ", ".join(missing))
print("CHECKBOX-/MEHRFACHAUSWAHL: PASS – gültige Auswahl wird bei System-Zurück übernommen; explizites Abbrechen verwirft sie.")
