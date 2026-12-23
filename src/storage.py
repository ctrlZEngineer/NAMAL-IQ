"""Reading and writing the JSON files in data/."""

import json
import os
from pathlib import Path

PROJECT_FOLDER = Path(__file__).resolve().parent.parent
DATA_FOLDER = PROJECT_FOLDER / "data"


def load_json(path, default=None):
    """Return the file contents, or `default` if the file does not exist."""
    if not path.exists():
        return default
    with open(path, "r", encoding="utf-8-sig") as file:
        return json.load(file)


def save_json(path, data):
    """Write to a temporary file first so a crash cannot half-write data."""
    temporary = path.with_suffix(".tmp")
    with open(temporary, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=2, ensure_ascii=False)
    os.replace(temporary, path)
