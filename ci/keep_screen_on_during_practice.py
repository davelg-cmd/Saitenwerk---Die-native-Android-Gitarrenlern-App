from pathlib import Path
import os
import re

main = Path(os.environ["PROJECT_DIR"]) / "app/src/main/java/de/saitenwerk/app/MainActivity.kt"
source = main.read_text(encoding="utf-8")

def keep_awake_in_fragment(source: str, class_name: str, end_marker: str) -> str:
    # Fragment-Klassen dürfen zusätzliche Interfaces implementieren
    # (z. B. SaitenWerkBackHandler). Nicht auf die alte exakte Deklaration
    # "class X : Fragment() {" festlegen.
    declaration = re.compile(
        r"(?m)^class\\s+" + re.escape(class_name) +
        r"\\s*:\\s*Fragment\\(\\)(?:\\s*,[^\\n{]+)?\\s*\\{"
    )
    match = declaration.search(source)
    start = match.start() if match else -1
    if start < 0:
        raise SystemExit(f"FEHLER: Fragment {class_name} nicht gefunden")
    end = source.find(end_marker, start)
    if end < 0:
        raise SystemExit(f"FEHLER: Ende von {class_name} nicht gefunden")
    fragment = source[start:end]

    resume_call = "requireActivity().window.addFlags(android.view.WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)"
    pause_call = "requireActivity().window.clearFlags(android.view.WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)"

    def inject(method: str, super_call: str, call: str, before_super: bool) -> None:
        nonlocal fragment
        pattern = rf"(    override fun {method}\(\)\s*\{{\s*)"
        match = re.search(pattern, fragment)
        if match:
            body_start = match.end()
            if call in fragment[body_start:]:
                return
            super_pattern = re.compile(rf"super\.{method}\(\)")
            super_match = super_pattern.search(fragment, body_start)
            if not super_match:
                raise SystemExit(f"FEHLER: super.{method}() in {class_name} fehlt")
            position = super_match.start() if before_super else super_match.end()
            fragment = fragment[:position] + call + "\n        " + fragment[position:]
        else:
            block = (
                f"    override fun {method}() {{\n"
                + (f"        {call}\n        {super_call}\n" if before_super
                   else f"        {super_call}\n        {call}\n")
                + "    }\n\n"
            )
            marker = "    override fun onCreateView"
            if fragment.count(marker) != 1:
                raise SystemExit(f"FEHLER: onCreateView-Einfügepunkt in {class_name} nicht eindeutig")
            fragment = fragment.replace(marker, block + marker, 1)

    inject("onResume", "super.onResume()", resume_call, False)
    inject("onPause", "super.onPause()", pause_call, True)

    if resume_call not in fragment or pause_call not in fragment:
        raise SystemExit(f"FEHLER: Display-Wachhalten in {class_name} unvollständig")
    return source[:start] + fragment + source[end:]

source = keep_awake_in_fragment(source, "TunerFragment", "\nclass TunerGaugeView")
source = keep_awake_in_fragment(source, "LearnFragment", "\nclass PathFragment")

# Validate both fragment blocks with the same tolerant declaration matcher.
def fragment_block(source: str, class_name: str, end_marker: str) -> str:
    declaration = re.compile(
        r"(?m)^class\\s+" + re.escape(class_name) +
        r"\\s*:\\s*Fragment\\(\\)(?:\\s*,[^\\n{]+)?\\s*\\{"
    )
    match = declaration.search(source)
    if not match:
        raise SystemExit(f"FEHLER: Fragment-Deklaration {class_name} fehlt nach Einfügen.")
    end = source.find(end_marker, match.start())
    if end < 0:
        raise SystemExit(f"FEHLER: Ende von {class_name} fehlt nach Einfügen.")
    return source[match.start():end]

tuner = fragment_block(source, "TunerFragment", "\\nclass TunerGaugeView")
learn = fragment_block(source, "LearnFragment", "\\nclass PathFragment")
if "FLAG_KEEP_SCREEN_ON" not in tuner:
    raise SystemExit("FEHLER: Display-Flag im Stimmgerät fehlt")
if "FLAG_KEEP_SCREEN_ON" not in learn:
    raise SystemExit("FEHLER: Display-Flag im Lernstudio fehlt")

main.write_text(source, encoding="utf-8")
print("DISPLAY WÄHREND ÜBUNGEN UND STIMMEN AN: PASS")
