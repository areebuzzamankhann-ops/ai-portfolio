import json
import os
import time
import urllib.error
import urllib.request

import psycopg
import uvicorn

from docanswer.ingest import ingest


def wait_for_db() -> None:
    url = os.environ["DATABASE_URL"]
    for _ in range(60):
        try:
            with psycopg.connect(url) as conn:
                conn.execute("SELECT 1")
            return
        except psycopg.Error:
            time.sleep(2)
    raise RuntimeError("Postgres did not start")


def ollama_root() -> str:
    base = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434/v1")
    return base.removesuffix("/v1")


def wait_for_ollama() -> None:
    root = ollama_root()
    for _ in range(60):
        try:
            urllib.request.urlopen(f"{root}/api/tags", timeout=5)
            return
        except (urllib.error.URLError, TimeoutError):
            time.sleep(2)
    raise RuntimeError("Ollama did not start")


def pull_model(name: str) -> None:
    root = ollama_root()
    payload = json.dumps({"name": name, "stream": False}).encode()
    request = urllib.request.Request(
        f"{root}/api/pull",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    print(f"pulling {name}", flush=True)
    with urllib.request.urlopen(request, timeout=1800) as response:
        response.read()
    print(f"ready {name}", flush=True)


def main() -> None:
    wait_for_db()
    wait_for_ollama()
    pull_model(os.environ.get("EMBED_MODEL", "nomic-embed-text"))
    pull_model(os.environ.get("CHAT_MODEL", "llama3.2"))
    print(f"stored {ingest()} chunks", flush=True)
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000)


if __name__ == "__main__":
    main()
