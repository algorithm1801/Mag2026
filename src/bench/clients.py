from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from urllib.parse import urlencode
from dataclasses import dataclass


@dataclass
class Response:
    text: str
    provider_model: str
    usage: dict
    elapsed_ms: float


def _post(url: str, payload: dict, headers: dict[str, str]) -> tuple[dict, float]:
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", **headers},
        method="POST",
    )
    started = time.perf_counter()
    try:
        with urllib.request.urlopen(request, timeout=180) as response:
            body = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        details = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {exc.code}: {details[:1200]}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Could not reach model endpoint: {exc.reason}") from exc
    return body, (time.perf_counter() - started) * 1000


def call_model(provider: str, model: str, prompt: str, json_mode: bool = False, api_mode: str = "native") -> Response:
    if provider == "local":
        base = os.getenv("LOCAL_BASE_URL", "http://localhost:11434").rstrip("/")
        if api_mode == "native":
            payload = {
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
                "stream": False,
                "options": {
                    "temperature": float(os.getenv("TEMPERATURE", "0")),
                    "seed": int(os.getenv("SEED", "42")),
                    "num_ctx": int(os.getenv("LOCAL_NUM_CTX", "16384")),
                },
            }
            if json_mode:
                payload["format"] = "json"
            body, elapsed = _post(base + "/api/chat", payload, {})
            message = body.get("message", {})
            usage = {k: body[k] for k in ("prompt_eval_count", "eval_count", "prompt_eval_duration", "eval_duration") if k in body}
            return Response(message.get("content", ""), body.get("model", model), usage, elapsed)
        if api_mode == "openai":
            payload = {
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": float(os.getenv("TEMPERATURE", "0")),
                "seed": int(os.getenv("SEED", "42")),
                "stream": False,
            }
            if json_mode:
                payload["response_format"] = {"type": "json_object"}
            body, elapsed = _post(base + "/v1/chat/completions", payload, {})
            choice = body.get("choices", [{}])[0]
            return Response(choice.get("message", {}).get("content", ""), body.get("model", model), body.get("usage", {}), elapsed)
        raise ValueError("api_mode must be native or openai")

    if provider == "gemini":
        api_key = os.getenv("GEMINI_API_KEY", "")
        if not api_key:
            raise RuntimeError("GEMINI_API_KEY is missing; set it in your ignored .env file")
        if api_mode == "native":
            base = os.getenv("GEMINI_NATIVE_BASE_URL", "https://generativelanguage.googleapis.com/v1beta").rstrip("/")
            payload = {
                "contents": [{"role": "user", "parts": [{"text": prompt}]}],
                "generationConfig": {"temperature": float(os.getenv("TEMPERATURE", "0"))},
            }
            if json_mode:
                payload["generationConfig"].update({"responseMimeType": "application/json"})
            url = f"{base}/models/{model}:generateContent?{urlencode({'key': api_key})}"
            body, elapsed = _post(url, payload, {})
            candidates = body.get("candidates", [])
            parts = candidates[0].get("content", {}).get("parts", []) if candidates else []
            text = "".join(p.get("text", "") for p in parts)
            return Response(text, body.get("modelVersion", model), body.get("usageMetadata", {}), elapsed)
        if api_mode != "openai":
            raise ValueError("api_mode must be native or openai")
        base = os.getenv("GEMINI_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai").rstrip("/")
        payload = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": float(os.getenv("TEMPERATURE", "0")),
            "stream": False,
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}
        body, elapsed = _post(base + "/chat/completions", payload, {"Authorization": f"Bearer {api_key}"})
        choice = body.get("choices", [{}])[0]
        return Response(
            choice.get("message", {}).get("content", ""),
            body.get("model", model),
            body.get("usage", {}),
            elapsed,
        )

    raise ValueError("provider must be 'local' or 'gemini'")
