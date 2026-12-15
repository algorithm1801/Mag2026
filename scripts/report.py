from __future__ import annotations

import json
import math
import statistics
import sys
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def wilson(successes: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (float("nan"), float("nan"))
    p = successes / n
    den = 1 + z * z / n
    center = (p + z * z / (2 * n)) / den
    margin = z * math.sqrt((p * (1 - p) + z * z / (4 * n)) / n) / den
    return center - margin, center + margin


def main() -> int:
    files = sorted((ROOT / "results").glob("*.jsonl"))
    groups: dict[tuple, list[dict]] = defaultdict(list)
    for path in files:
        for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                print(f"Skipping malformed line {path}:{line_no}: {exc}")
                continue
            key = (row.get("provider_model", row.get("requested_model")), row.get("prompt"), row.get("api_mode"), row.get("json_mode"), row.get("split"))
            groups[key].append(row)
    if not groups:
        print("No real model-run JSONL files found under results/. No metrics computed.")
        return 0
    print("model | prompt | API | format | split | correct/n | accuracy | Wilson 95% CI | median latency ms")
    for key, rows in sorted(groups.items(), key=lambda pair: str(pair[0])):
        successes = sum(bool(r.get("correct")) for r in rows)
        n = len(rows)
        low, high = wilson(successes, n)
        latencies = [float(r["latency_ms"]) for r in rows if isinstance(r.get("latency_ms"), (int, float))]
        median = f"{statistics.median(latencies):.1f}" if latencies else "n/a"
        print(f"{key[0]} | {key[1]} | {key[2]} | {'json' if key[3] else 'text'} | {key[4]} | {successes}/{n} | {successes/n:.3f} | [{low:.3f}, {high:.3f}] | {median}")
        failures = [r for r in rows if not r.get("correct")]
        for r in failures:
            print(f"  error {r.get('id')}: expected={r.get('expected')} got={r.get('prediction')} api_error={r.get('error')}")
    print("Cost is not estimated unless provider billing and token prices are independently recorded in the report.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
