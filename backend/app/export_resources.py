"""Writes the definitions of all resources for the screens: python -m app.export_resources

tests/test_screens.py fails when the file is older than the definitions, or when a text has no Khmer."""
import json
from pathlib import Path

import app.resources  # noqa: F401
from app.services.engine import RESOURCES, F
from app.services.reports import REPORTS

TARGET = Path(__file__).resolve().parents[2] / "frontend" / "src" / "lib" / "resources.json"


def describe(f: F) -> dict:
    item = {"name": f.name, "label": f.label, "kind": f.kind, "required": bool(f.required and f.kind != "bool"), "listed": f.listed, "write": f.write, "edit": f.edit and f.write}
    more = {"ref": f.ref, "options": f.options, "help": f.help, "default": f.default, "within": f.within, "min": f.min, "max": f.max if f.kind == "text" else None, "secret": f.secret or None}
    return {**item, **{k: v for k, v in more.items() if v not in (None, "")}}


def definitions() -> dict:
    return {path: {
        "module": r.module, "title": r.title, "purpose": r.purpose, "ui": r.ui, "states": r.states, "creatable": r.creatable, "patch": r.patch, "editable": r.editable, "initial": r.initial_state, "order": r.order,
        "fields": [describe(f) for f in r.fields],
        "actions": [{"name": a.name, "label": a.label, "letter": a.letter, "states": a.states, "help": a.help, "params": [describe(f) for f in a.params]} for a in r.actions],
    } for path, r in RESOURCES.items()}


def texts() -> set[str]:
    """Every English text of these definitions that a person reads."""
    found = {t for r in REPORTS.values() for t in (r.title, r.note, *r.columns)}
    for r in definitions().values():
        found |= {r["title"], r["purpose"], *r["states"]}
        for f in [*r["fields"], *(f for a in r["actions"] for f in a["params"])]:
            found |= {f["label"], f.get("help", ""), *f.get("options", [])}
        for a in r["actions"]:
            found |= {a["label"], a["help"]}
    return found - {""}


if __name__ == "__main__":
    TARGET.write_text(json.dumps(definitions(), ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(RESOURCES)} resources written to {TARGET.name}")
