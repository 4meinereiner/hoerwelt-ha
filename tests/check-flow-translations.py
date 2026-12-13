"""Reject incomplete flow translations in published integration packages."""

import json
from pathlib import Path

component = Path("custom_components/hoerwelt")


def labels(value):
    if isinstance(value, dict):
        for key, child in value.items():
            for path in labels(child):
                yield (key, *path)
    elif isinstance(value, str) and value.strip():
        yield ()


strings = json.loads((component / "strings.json").read_text(encoding="utf-8"))
for language in ("de", "en"):
    translation = json.loads((component / "translations" / f"{language}.json").read_text(encoding="utf-8"))
    if set(labels(strings)) != set(labels(translation)):
        raise ValueError(f"Incomplete Hörwelt flow translations for {language}")
for path in (
    ("config", "step", "reconfigure", "data", "announcement_key"),
    ("config", "step", "reconfigure", "data", "clear_key"),
    ("options", "step", "init", "menu_options", "pairing"),
    ("options", "step", "transfer_key", "data", "pairing_qr"),
):
    if path not in set(labels(strings)):
        raise ValueError(f"Missing label: {path}")
