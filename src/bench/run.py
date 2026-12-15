from __future__ import annotations

import argparse
import json
import os
import time
from pathlib import Path

from bench.clients import call_model
from bench.data import ROOT, load_docs, load_examples
from bench.prompting import parse_label, render_prompt


def load_env_file() -> None:
    path = ROOT / ".env"
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


def main() -> None:
    parser = argparse.ArgumentParser(description="Run one real model over a selected benchmark split.")
    parser.add_argument("--prompt", required=True, help="Prompt markdown file, e.g. prompts/v4.md")
    parser.add_argument("--model", choices=["local", "gemini"], required=True)
    parser.add_argument("--split", choices=["dev", "test"], default="dev")
    parser.add_argument("--tag", help="Optional exact tag filter, such as q15")
    parser.add_argument("--id", action="append", dest="ids", help="Run only this example ID; may be repeated")
    parser.add_argument("--limit", type=int)
    parser.add_argument("--out", type=Path, help="JSONL output path; defaults to results/<timestamp>.jsonl")
    parser.add_argument("--resume", action="store_true", help="Skip IDs already present in --out")
    parser.add_argument("--json-mode", action="store_true", help="Request structured JSON from the provider")
    parser.add_argument("--api-mode", choices=["native", "openai"], default="native", help="Native provider API or OpenAI-compatible endpoint")
    parser.add_argument("--confirm-test", help="Required for the protected test split: --confirm-test LOCKED")
    args = parser.parse_args()
    load_env_file()

    if args.split == "test" and args.confirm_test != "LOCKED":
        parser.error("test data is protected; freeze prompts/rules first, then pass --confirm-test LOCKED")
    prompt_path = (ROOT / args.prompt).resolve()
    if not prompt_path.is_file() or ROOT not in prompt_path.parents:
        parser.error("--prompt must point to a file inside this project")
    model = os.getenv("LOCAL_MODEL", "qwen3:4b") if args.model == "local" else os.getenv("GEMINI_MODEL", "")
    if not model:
        parser.error("Set GEMINI_MODEL in .env before selecting --model gemini")
    out = args.out or ROOT / "results" / f"run_{time.strftime('%Y%m%d_%H%M%S')}_{args.model}.jsonl"
    if not out.is_absolute():
        out = ROOT / out
    out.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if args.resume and out.exists():
        for line in out.read_text(encoding="utf-8").splitlines():
            try:
                done.add(json.loads(line)["id"])
            except (json.JSONDecodeError, KeyError):
                continue

    rows = [r for r in load_examples() if r["split"] == args.split]
    if args.tag:
        rows = [r for r in rows if args.tag in r.get("tags", [])]
    if args.ids:
        requested = set(args.ids)
        rows = [r for r in rows if r["id"] in requested]
        found = {r["id"] for r in rows}
        missing = requested - found
        if missing:
            parser.error(f"IDs not found in selected split/tag: {sorted(missing)}")
    if args.limit is not None:
        rows = rows[:args.limit]
    docs = load_docs()
    with out.open("a", encoding="utf-8") as handle:
        for row in rows:
            if row["id"] in done:
                continue
            started = time.time()
            record = {
                "id": row["id"], "split": row["split"], "tags": row.get("tags", []),
                "expected": row["expected"], "provider": args.model, "requested_model": model,
                "prompt": str(prompt_path.relative_to(ROOT)), "prompt_sha256": __import__("hashlib").sha256(prompt_path.read_bytes()).hexdigest(),
                "json_mode": args.json_mode, "api_mode": args.api_mode, "started_at_unix": started,
            }
            try:
                response = call_model(args.model, model, render_prompt(prompt_path, row["input"], docs), args.json_mode, args.api_mode)
                prediction = parse_label(response.text)
                record.update({
                    "provider_model": response.provider_model,
                    "raw_response": response.text,
                    "prediction": prediction,
                    "correct": prediction == row["expected"],
                    "latency_ms": response.elapsed_ms,
                    "usage": response.usage,
                    "error": None,
                })
            except Exception as exc:  # Each failed request is also preserved in the run log.
                record.update({"raw_response": None, "prediction": None, "correct": False, "error": str(exc)})
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
            handle.flush()
            status = "OK" if record["correct"] else "WRONG" if not record.get("error") else "ERROR"
            print(f"{row['id']}: {status} → {record.get('prediction') or record.get('error')}")
    print(f"Saved actual call records to {out}")


if __name__ == "__main__":
    main()
