import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from bench.data import load_examples, load_docs  # noqa: E402
from bench.prompting import parse_label, render_prompt  # noqa: E402
from bench.tools import execute_tool  # noqa: E402
from report import wilson  # noqa: E402


def test_golden_structure_counts():
    rows = load_examples(ROOT / "data" / "golden.jsonl")
    assert len(rows) == 33
    assert sum(row["split"] == "dev" for row in rows) == 8
    assert sum("q15" in row["tags"] for row in rows) == 15


def test_parses_plain_and_json_labels():
    assert parse_label("lab3") == "lab3"
    assert parse_label('{"label":"safety","confidence":"high"}') == "safety"
    assert parse_label('{"label":"wrong"}') is None


def test_prompt_interpolates_question_and_course_docs():
    text = render_prompt(ROOT / "prompts" / "v4.md", "Яка тема?", load_docs(ROOT / "data" / "source_docs.jsonl"))
    assert "Яка тема?" in text
    assert "coursework" in text
    assert "{{QUESTION}}" not in text


def test_tool_allowlist_and_argument_validation():
    docs = load_docs(ROOT / "data" / "source_docs.jsonl")
    assert "results" in execute_tool("search_course_docs", {"query": "курсова", "top_k": 2}, docs)
    assert "url" in execute_tool("get_course_page", {"page_id": "lab1"}, docs)
    assert "error" in execute_tool("shell", {"command": "whoami"}, docs)
    assert "error" in execute_tool("search_course_docs", {"query": "x", "top_k": 100}, docs)


def test_wilson_interval_contains_observed_rate():
    lo, hi = wilson(7, 10)
    assert lo < 0.7 < hi
    assert all(math.isnan(value) for value in wilson(0, 0))
