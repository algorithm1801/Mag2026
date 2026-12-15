from __future__ import annotations

import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open(encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, 1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{line_no}: invalid JSON: {exc}") from exc
            if not isinstance(row, dict):
                raise ValueError(f"{path}:{line_no}: expected a JSON object")
            rows.append(row)
    return rows


def load_docs(path: Path | None = None) -> list[dict[str, Any]]:
    return load_jsonl(path or ROOT / "data" / "source_docs.jsonl")


def load_examples(path: Path | None = None) -> list[dict[str, Any]]:
    return load_jsonl(path or ROOT / "data" / "golden.jsonl")
