from __future__ import annotations

import os
import shutil
import sys
import urllib.error
import urllib.request


def load_env_file() -> None:
    from pathlib import Path

    path = Path(__file__).resolve().parents[1] / ".env"
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


def main() -> None:
    load_env_file()
    print(f"Python: {sys.version.split()[0]} (project requires >=3.13)")
    for command in ("git", "uv", "ollama"):
        print(f"{command}: {'found' if shutil.which(command) else 'not found on PATH'}")
    try:
        with urllib.request.urlopen(os.getenv("LOCAL_BASE_URL", "http://localhost:11434").rstrip("/") + "/api/tags", timeout=3) as response:
            print(f"Ollama API: reachable (HTTP {response.status}); model inventory was not printed")
    except (urllib.error.URLError, TimeoutError, OSError):
        print("Ollama API: not reachable at localhost:11434")
    print(f"GEMINI_API_KEY: {'set' if os.getenv('GEMINI_API_KEY') else 'not set'} (value hidden)")


if __name__ == "__main__":
    main()
