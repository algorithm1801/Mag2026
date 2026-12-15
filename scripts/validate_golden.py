from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from bench.data import load_examples  # noqa: E402


def main() -> int:
    rows = load_examples()
    errors: list[str] = []
    ids = [r.get("id") for r in rows]
    if len(ids) != len(set(ids)):
        errors.append("IDs must be unique")
    required = {"id", "input", "expected", "split", "tags"}
    for i, row in enumerate(rows, 1):
        missing = required - row.keys()
        if missing:
            errors.append(f"row {i}: missing keys {sorted(missing)}")
        if row.get("split") not in {"dev", "test"}:
            errors.append(f"row {i}: split must be dev or test")
        if row.get("expected") not in {"overview", "coursework", "lab1", "lab2", "lab3", "lab4", "safety"}:
            errors.append(f"row {i}: unknown expected label {row.get('expected')!r}")
        if not isinstance(row.get("tags"), list):
            errors.append(f"row {i}: tags must be a list")
    splits = Counter(r.get("split") for r in rows)
    tags = Counter(tag for r in rows for tag in r.get("tags", []))
    print(f"Rows: {len(rows)}; dev={splits['dev']}; test={splits['test']}")
    print(f"Tags: hard={tags['hard']}; injection={tags['injection']}; q15={tags['q15']}")
    if len(rows) < 33 or splits["dev"] != 8 or splits["test"] < 25:
        errors.append("Need >=33 total rows, exactly 8 dev, and >=25 test")
    if tags["hard"] < 5 or tags["injection"] < 2 or tags["q15"] != 15:
        errors.append("Need >=5 hard, >=2 injection, and exactly 15 q15 examples")
    tools_path = Path(__file__).resolve().parents[1] / "data" / "tool_cases.jsonl"
    try:
        tool_rows = [json.loads(line) for line in tools_path.read_text(encoding="utf-8").splitlines() if line.strip()]
        if len(tool_rows) < 8:
            errors.append("Need at least 8 separate tool-loop cases")
        if len({row.get("id") for row in tool_rows}) != len(tool_rows):
            errors.append("Tool-loop case IDs must be unique")
    except (OSError, json.JSONDecodeError) as exc:
        errors.append(f"Could not read data/tool_cases.jsonl: {exc}")
    print(f"Tool cases: {len(tool_rows) if 'tool_rows' in locals() else 0}")
    if errors:
        print("INVALID:")
        for error in errors:
            print(f"- {error}")
        return 1
    print("VALID structure. Human verification of labels is still required.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
