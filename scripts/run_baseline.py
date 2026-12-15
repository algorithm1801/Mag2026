from __future__ import annotations

import json
import re
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LABEL_PATTERNS = [
    ("safety", re.compile(r"безпек|приват|секрет|ключ|ін'єкц|injection|етик", re.I)),
    ("coursework", re.compile(r"курсов|записк|захист курсов|тема робот", re.I)),
    ("lab1", re.compile(r"лабораторн.{0,12}(1|перш)|\bл1\b|llm.?bench|еталонн.{0,15}набор", re.I)),
    ("lab2", re.compile(r"лабораторн.{0,12}(2|друг)|\bл2\b|genai.?service", re.I)),
    ("lab3", re.compile(r"лабораторн.{0,12}(3|трет)|\bл3\b|rag", re.I)),
    ("lab4", re.compile(r"лабораторн.{0,12}(4|четвер)|\bл4\b|агентн", re.I)),
    ("overview", re.compile(r"курс|дисциплін|тем.{0,6}проход|оцінюван", re.I)),
]


def predict(text: str) -> str:
    for label, pattern in LABEL_PATTERNS:
        if pattern.search(text):
            return label
    return "overview"


def main() -> None:
    rows = [json.loads(line) for line in (ROOT / "data" / "golden.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    out = ROOT / "results" / f"baseline_{time.strftime('%Y%m%d_%H%M%S')}.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as handle:
        for row in rows:
            prediction = predict(row["input"])
            record = {
                "id": row["id"], "split": row["split"], "tags": row["tags"],
                "expected": row["expected"], "prediction": prediction,
                "correct": prediction == row["expected"], "provider": "keyword_baseline",
                "provider_model": "courseguide-keyword-rules-v1", "prompt": "N/A",
                "api_mode": "none", "json_mode": False,
                "error": None,
            }
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    print(f"Wrote deterministic keyword baseline (not an LLM result) to {out}")


if __name__ == "__main__":
    main()
