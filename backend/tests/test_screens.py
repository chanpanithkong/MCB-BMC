"""The screens are drawn from the definitions of the backend, so the exported file must be fresh and complete in Khmer."""
import json
import re

from app.export_resources import TARGET, definitions, texts


def test_exported_definitions_are_fresh():
    assert json.loads(TARGET.read_text(encoding="utf-8")) == json.loads(json.dumps(definitions())), "Run: python -m app.export_resources"


def test_every_definition_text_has_khmer():
    km = json.loads((TARGET.parent / "locales" / "km.json").read_text(encoding="utf-8"))
    missing = [t for t in texts() if re.search("[A-Za-z]{2}", t) and t not in km and re.sub(r"\s+", "_", t.strip().upper()) not in km]
    assert missing == []
