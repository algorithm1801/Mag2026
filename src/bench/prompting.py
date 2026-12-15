from __future__ import annotations

import json
from pathlib import Path
from typing import Any


LABELS = ["overview", "coursework", "lab1", "lab2", "lab3", "lab4", "safety"]


def render_prompt(template_path: Path, question: str, docs: list[dict[str, Any]]) -> str:
    template = template_path.read_text(encoding="utf-8")
    packed_docs = "\n".join(
        f"<document id=\"{d['id']}\">\n{d['text']}\n</document>" for d in docs
    )
    # The v4 wrapper keeps retrieved text visibly separate from instructions.
    return template.replace("{{QUESTION}}", question).replace("{{DOCUMENTS}}", packed_docs)


def parse_label(text: str) -> str | None:
    try:
        payload = json.loads(text)
        if isinstance(payload, dict):
            label = payload.get("label") or payload.get("prediction")
            if isinstance(label, str) and label.strip().lower() in LABELS:
                return label.strip().lower()
    except (json.JSONDecodeError, TypeError):
        pass
    normalized = text.strip().lower().strip("` \n\r\t.,:;!\"")
    if normalized in LABELS:
        return normalized
    for label in LABELS:
        if f'"label": "{label}"' in text.lower() or f"label: {label}" in text.lower():
            return label
    return None
