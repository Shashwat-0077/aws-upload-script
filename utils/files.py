"""Find CSV files and derive table names."""

import os
import re

SKIP_DIRS = {"node_modules", "__pycache__"}


def find_csvs(root: str) -> list[str]:
    found = []
    for folder, dirs, files in os.walk(root):
        # don't search hidden folders such as .venv or .git
        dirs[:] = [d for d in dirs if not d.startswith(".") and d not in SKIP_DIRS]
        found += [os.path.join(folder, f) for f in files if f.lower().endswith(".csv")]
    return sorted(found)


def clean_name(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_") or "dataset"


def table_name(path: str) -> str:
    return clean_name(os.path.splitext(os.path.basename(path))[0])
