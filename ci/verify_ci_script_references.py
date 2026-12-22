#!/usr/bin/env python3
"""Fail the build if CI contains dead or missing Python patch scripts."""
from pathlib import Path
import re

root = Path(__file__).resolve().parents[1]
workflow_path = root / ".github/workflows/build-apk.yml"
workflow = workflow_path.read_text(encoding="utf-8")
referenced = set(re.findall(r"\bci/[A-Za-z0-9_.-]+\.py\b", workflow))
tracked = {f"ci/{path.name}" for path in (root / "ci").glob("*.py")}

def has_compressed_source(script: str) -> bool:
    return any((root / (script + suffix)).is_file() for suffix in (".gz", ".gz.b64"))

missing = sorted(path for path in referenced if path not in tracked and not has_compressed_source(path))
unused = sorted(tracked - referenced)
if missing or unused:
    if missing:
        print("CI references missing scripts without compressed source:")
        print("\n".join(missing))
    if unused:
        print("Unreferenced CI scripts:")
        print("\n".join(unused))
    raise SystemExit(1)
print(
    f"CI SCRIPT REFERENCES: PASS – {len(tracked)} vorhandene Python-Skripte, "
    f"{len(referenced)} Workflow-Referenzen; komprimierte bedingte Skripte berücksichtigt."
)
