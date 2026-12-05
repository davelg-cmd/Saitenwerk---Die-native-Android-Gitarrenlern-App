#!/usr/bin/env python3
"""Bindet Dropdowns, Eingabefelder und Dialoge kontrolliert an zentrale UI-Bausteine an."""
from pathlib import Path
import os
import re

project = Path(os.environ["PROJECT_DIR"])
main = project / "app/src/main/java/de/saitenwerk/app/MainActivity.kt"
source = main.read_text(encoding="utf-8")

# 1) Bestehende Spinner-Factory delegiert künftig an den gemeinsamen Adapter.
pattern = re.compile(
    r"    fun spinnerAdapter\(values: List<String>\): ArrayAdapter<String> = object : ArrayAdapter<String>\(this, R\.layout\.sw_spinner_item, values\) \{.*?(?=\n})",
    re.DOTALL,
)
replacement = "    fun spinnerAdapter(values: List<String>): ArrayAdapter<String> =\n        SaitenwerkInputComponents.spinnerAdapter(this, values)"
if replacement in source:
    spinner_count = 0  # Bereits im Quellarchiv integriert.
else:
    source, spinner_count = pattern.subn(replacement, source, count=1)
    if spinner_count != 1:
        raise SystemExit("FEHLER: Spinner-Factory nicht eindeutig gefunden.")

# 2) Das persönliche Lernziel nutzt die zentrale, mehrzeilige Eingabekomponente.
goal_pattern = re.compile(r'        val goal = EditText\(a\)\.apply \{[^\n]*\}')
goal_replacement = (
    '        val goal = SaitenwerkUiComponents.input('
    'a, "z. B. In vier Wochen drei Songs begleiten", singleLine = false'
    ').apply { setText(prefs.getString("learning_path_goal", "")); minLines = 2 }'
)
if goal_replacement in source:
    goal_count = 0  # Bereits im Quellarchiv integriert.
else:
    source, goal_count = goal_pattern.subn(goal_replacement, source, count=1)
    if goal_count != 1:
        raise SystemExit("FEHLER: Lernziel-Eingabefeld nicht eindeutig gefunden.")

# 3) Bereits thematisierte Dialoge werden über einen gemeinsamen Builder erzeugt.
dialog_old = "androidx.appcompat.app.AlertDialog.Builder(a, R.style.ThemeOverlay_Saitenwerk_Dialog)"
dialog_new = "SaitenwerkInputComponents.dialogBuilder(a)"
dialog_count = source.count(dialog_old)
if dialog_count >= 10:
    source = source.replace(dialog_old, dialog_new)
elif dialog_count == 0 and dialog_new in source:
    pass  # Dialoge sind im Quellarchiv bereits zentral angebunden.
else:
    raise SystemExit(f"FEHLER: Unerwartete Dialog-Aufrufstellen: {dialog_count}")

checks = [
    "SaitenwerkInputComponents.spinnerAdapter(this, values)",
    "SaitenwerkUiComponents.input(a,",
    "SaitenwerkInputComponents.dialogBuilder(a)",
]
missing = [item for item in checks if item not in source]
if missing:
    raise SystemExit("FEHLER: Integration unvollständig: " + ", ".join(missing))
if source.count("SaitenwerkInputComponents.dialogBuilder(a)") != dialog_count:
    raise SystemExit("FEHLER: Nicht alle Dialog-Aufrufstellen wurden übernommen.")

main.write_text(source, encoding="utf-8")
print("SAITENWERK INPUT-INTEGRATION: PASS")
print(f"Gemeinsamer Spinner-Adapter, Lernziel-Eingabe und {dialog_count} Dialog-Aufrufstellen angebunden.")
