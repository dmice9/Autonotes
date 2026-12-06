"""Prepare the selected Ollama model before starting the worker."""

import json
import os
import time

import httpx


def main():
    base = os.environ["OLLAMA_BASE_URL"].rstrip("/")
    model = os.environ.get("OLLAMA_MODEL", "qwen2.5vl:3b")
    budget = int(os.environ.get("MODEL_PREPARE_TIMEOUT_SEC", "1800"))
    deadline = time.monotonic() + budget
    with httpx.Client(base_url=base, trust_env=False, timeout=30) as client:
        while True:
            try:
                response = client.get("/api/tags")
                response.raise_for_status()
                names = {m["name"] for m in response.json().get("models", [])}
                break
            except httpx.HTTPError:
                if time.monotonic() >= deadline:
                    raise TimeoutError("Ollama did not become ready")
                print("Waiting for Ollama...", flush=True)
                time.sleep(3)
        if model not in names:
            print(f"Downloading {model}; weights are saved in the Ollama volume.", flush=True)
            with client.stream("POST", "/api/pull", json={"name": model, "stream": True}, timeout=120) as stream:
                stream.raise_for_status()
                last_status = None
                last_progress = -1
                for line in stream.iter_lines():
                    if time.monotonic() >= deadline:
                        raise TimeoutError("Model download exceeded preparation time budget")
                    if not line:
                        continue
                    event = json.loads(line)
                    if event.get("error"):
                        raise RuntimeError(event["error"])
                    status = event.get("status")
                    if status != last_status:
                        print(status, flush=True)
                        last_status = status
                    if event.get("total") and event.get("completed"):
                        progress = int(10 * event["completed"] / event["total"])
                        if progress != last_progress:
                            print(f"Download: {min(progress * 10, 100)}%", flush=True)
                            last_progress = progress
        response = client.get("/api/tags")
        response.raise_for_status()
        if model not in {m["name"] for m in response.json().get("models", [])}:
            raise RuntimeError(f"Model {model} is missing after preparation")
        print(f"Model ready: {model}", flush=True)


if __name__ == "__main__":
    main()
