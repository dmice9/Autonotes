"""Repeat real Lab 5 checks; reports must be explicitly placed outside the repository.

Run with the project's Python environment. No mock results or semantic auto-grading:
review saved summary texts against expectedFacts after a successful structural check.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys
import time
import uuid

import httpx

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def request(client, method, path, expected=200, **kwargs):
    response = client.request(method, path, **kwargs)
    if response.status_code != expected:
        # Do not print authentication payloads or tokens on failure.
        raise RuntimeError(f"{method} {path}: expected {expected}, got {response.status_code}")
    return response.json() if response.content else None


def check_api(args, report):
    with httpx.Client(base_url=args.base_url, timeout=40, trust_env=False) as client:
        name = "lab5_" + uuid.uuid4().hex[:12]
        password = uuid.uuid4().hex + "!Aa9"
        auth = request(client, "POST", "/api/v1/auth/register", 201,
                       json={"username": name, "email": name + "@example.test", "password": password})
        auth = request(client, "POST", "/api/v1/auth/login",
                       json={"username": name, "password": password})
        client.headers["Authorization"] = "Bearer " + auth["token"]
        for index in range(args.runs):
            with (ROOT / "tests/fixtures/lecture.png").open("rb") as image:
                accepted = request(client, "POST", "/api/v1/notes", 201,
                                   data={"title": f"Lab 5 {args.mode} {index + 1}"},
                                   files={"files": ("lecture.png", image, "image/png")})
            started = time.monotonic()
            entry = {"run": index + 1, "accepted": accepted}
            report["runs"].append(entry)
            path = f'/api/v1/notes/{accepted["id"]}'
            while True:
                detail = request(client, "GET", path)
                if detail["status"] != "PROCESSING":
                    break
                if time.monotonic() - started > args.timeout:
                    raise TimeoutError(f"Note {accepted['id']} still PROCESSING")
                time.sleep(2)
            entry.update(seconds=round(time.monotonic() - started, 2), detail=detail)
            again = request(client, "GET", path)
            entry["repeatedGet"] = again
            if detail != again:
                raise AssertionError("Final note changed between GET requests")
            if args.mode == "failure":
                assert detail["status"] == "FAILED", detail["status"]
                assert detail["summaryText"].startswith("Processing failed: ")
                assert any(message in detail["summaryText"] for message in (
                    "Ollama unavailable", "Failed to connect to Ollama",
                ))
                assert detail["recognizedText"] is None
            else:
                assert detail["status"] == "COMPLETED", detail["status"]
                assert detail["recognizedText"] and detail["summaryText"]
                assert entry["seconds"] <= args.timeout
                # Structural guard only. A person still checks all six meanings.
                for term in ("Atomicity", "Consistency", "Isolation", "Durability", "COMMIT", "ROLLBACK"):
                    assert term.casefold() in detail["recognizedText"].casefold(), f"OCR missing {term}"
                    assert term.casefold() in detail["summaryText"].casefold(), f"Summary missing {term}"
                from ml.pipeline.note_processor import NoteProcessor
                assert not NoteProcessor._looks_like_copied_ocr(detail["summaryText"], detail["recognizedText"])
            print(f'{args.mode} {index + 1}: {detail["status"]}, {entry["seconds"]} s', flush=True)


def check_texts(args, report):
    from ml.pipeline.note_processor import NoteProcessor
    from ml.llm.ollama_client import OllamaClient
    from ml.settings import Settings

    settings = Settings(OLLAMA_BASE_URL=args.ollama_url, OLLAMA_MODEL=args.model,
                        OLLAMA_ENABLE_SUMMARY=True, OLLAMA_TIMEOUT_SEC=args.timeout)
    # S3 is unused: these are summary-stage checks, not image processing.
    class RecordingOllama(OllamaClient):
        def chat_text(self, *call_args, **kwargs):
            call = {}
            report["runs"][-1].setdefault("modelCalls", []).append(call)
            try:
                result = super().chat_text(*call_args, **kwargs)
                call["response"] = result
                return result
            except Exception as exc:
                call["error"] = str(exc)
                raise

    processor = NoteProcessor(s3_client=object(), ollama_client=RecordingOllama(settings), settings=settings)
    cases = json.loads((ROOT / "tests/fixtures/summary-cases.json").read_text(encoding="utf-8"))
    report["cases"] = cases
    for case in cases:
        for index in range(args.runs):
            started = time.monotonic()
            entry = {"case": case["id"], "run": index + 1}
            report["runs"].append(entry)
            summary = processor._summarize(case["text"])
            entry.update(seconds=round(time.monotonic() - started, 2), summaryText=summary)
            print(f'texts {case["id"]} {index + 1}: generated; semantic review required', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("e2e", "texts", "failure"))
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--timeout", type=int, default=600)
    parser.add_argument("--base-url", default="http://localhost:8090")
    parser.add_argument("--ollama-url", default="http://localhost:11434")
    parser.add_argument("--model", default="qwen2.5vl:3b")
    args = parser.parse_args()
    output = args.report.resolve()
    if output.is_relative_to(ROOT):
        parser.error("Place generated reports outside the repository (for example in TEMP).")
    if args.runs < 1:
        parser.error("--runs must be positive")
    sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    dirty = bool(subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT, text=True).strip())
    report = {"startedAt": datetime.now(timezone.utc).isoformat(), "sha": sha,
              "workingTreeDirty": dirty, "mode": args.mode, "model": args.model,
              "automaticChecksPassed": False, "semanticReview": "required" if args.mode != "failure" else "not applicable",
              "runs": []}
    try:
        (check_texts if args.mode == "texts" else check_api)(args, report)
        report["automaticChecksPassed"] = True
    except Exception as exc:
        report["error"] = str(exc)
        raise
    finally:
        report["finishedAt"] = datetime.now(timezone.utc).isoformat()
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
