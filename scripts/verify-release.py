"""API acceptance checks on isolated technical accounts; run with Compose verify.

private-state.json is local test data for the restart check, never publish it.
Semantic quality is reviewed separately against the saved real responses.
"""

import argparse
from datetime import datetime, timezone
import io
import json
import os
from pathlib import Path
import time
import uuid

import httpx
from PIL import Image


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--persistence", action="store_true")
    parser.add_argument("--processing-only", action="store_true")
    args = parser.parse_args()
    output = Path("/reports")
    output.mkdir(parents=True, exist_ok=True)
    report = {"sha": os.environ.get("RELEASE_SHA"), "startedAt": datetime.now(timezone.utc).isoformat(),
              "passed": False, "checks": [], "notes": [], "semanticReview": "required"}
    name = "persistence.json" if args.persistence else ("processing.json" if args.processing_only else "acceptance.json")
    client = httpx.Client(base_url="http://nginx-lb", timeout=60, trust_env=False)

    def request(method, path, expected=200, token=None, **kwargs):
        headers = {"Authorization": "Bearer " + token} if token else {}
        response = client.request(method, "/api/v1" + path, headers=headers, **kwargs)
        assert response.status_code == expected, f"{method} {path}: expected {expected}, got {response.status_code}"
        return response.json() if response.content else None

    def passed(check, actual):
        report["checks"].append({"check": check, "actual": actual, "passed": True})
        print("PASS", check, flush=True)

    def upload(token, title, pages):
        return request("POST", "/notes", 201, token, data={"title": title}, files=[
            ("files", (f"page-{i + 1}.png", data, "image/png")) for i, data in enumerate(pages)
        ])

    def wait(note, token, expected="COMPLETED"):
        started = time.monotonic()
        while True:
            detail = request("GET", f'/notes/{note["id"]}', token=token)
            if detail["status"] != "PROCESSING":
                break
            assert time.monotonic() - started < 600, "Processing exceeded 600 seconds"
            time.sleep(2)
        elapsed = round(time.monotonic() - started, 2)
        report["notes"].append({"detail": detail, "seconds": elapsed})
        assert detail["status"] == expected, f'Note {note["id"]}: {detail["status"]}, expected {expected}'
        return detail

    try:
        if args.persistence:
            state = json.loads((output / "private-state.json").read_text())
            token = request("POST", "/auth/login", json={"username": state["username"], "password": state["password"]})["token"]
            current = request("GET", f'/notes/{state["detail"]["id"]}', token=token)
            assert current == state["detail"], "Saved note changed after restart"
            passed("NFR-3", {"noteId": current["id"], "unchanged": True, "login": True})
            report["semanticReview"] = "not applicable"
        else:
            suffix = uuid.uuid4().hex[:12]
            username = "release_" + suffix
            password = uuid.uuid4().hex + "!Aa9"
            credentials = {"username": username, "email": username + "@example.test", "password": password}
            owner = request("POST", "/auth/register", 201, json=credentials)["token"]
            duplicate = request("POST", "/auth/register", 409, json=credentials)
            passed("FR-1/US-1", {"created": 201, "duplicate": duplicate["status"]})
            owner = request("POST", "/auth/login", json={"username": username, "password": password})["token"]
            invalid = request("POST", "/auth/login", 401, json={"username": username, "password": "wrong-password"})
            assert "token" not in invalid
            passed("FR-2/US-2", {"login": 200, "wrongPassword": 401, "noTokenOnFailure": True})
            other_credentials = {"username": "other_" + suffix, "email": "other_" + suffix + "@example.test", "password": password}
            other = request("POST", "/auth/register", 201, json=other_credentials)["token"]
            image = Path("/fixtures/lecture.png").read_bytes()
            original = None
            count = 1 if args.processing_only else 3
            for index in range(count):
                created = upload(owner, f"Release ACID {index + 1}", [image])
                assert created["status"] == "PROCESSING"
                assert len(created["images"]) == 1
                detail = wait(created, owner)
                assert detail["recognizedText"] and detail["summaryText"]
                for term in ("Atomicity", "Consistency", "Isolation", "Durability", "COMMIT", "ROLLBACK"):
                    assert term.casefold() in detail["recognizedText"].casefold(), f"OCR missing {term}"
                    assert term.casefold() in detail["summaryText"].casefold(), f"Summary missing {term}"
                original = original or detail
            passed("FR-4/US-4", {"completed": count, "termPresence": True, "semanticReview": "required"})
            if args.processing_only:
                report["passed"] = True
                return
            multiple = upload(owner, "Release two images", [image, image])
            assert [i["orderIndex"] for i in multiple["images"]] == [0, 1]
            assert len(multiple["images"]) == 2
            wait(multiple, owner)
            before = request("GET", "/notes", token=owner)
            request("POST", "/notes", 400, owner, files={"title": (None, "No files")})
            request("POST", "/notes", 415, owner, data={"title": "No files"})
            after = request("GET", "/notes", token=owner)
            assert after["totalElements"] == before["totalElements"]
            passed("FR-3/US-3", {"singleImage": True, "twoImagesInOrder": True, "missingFiles": 400, "unsupportedContentType": 415, "noExtraNote": True})
            foreign = upload(other, "Other owner's note", [image])
            wait(foreign, other)
            listed = request("GET", "/notes", token=owner)
            ids = {n["id"] for n in listed["content"]}
            assert original["id"] in ids and multiple["id"] in ids and foreign["id"] not in ids
            passed("FR-5/US-5", {"ownNotesPresent": True, "foreignNoteAbsent": True})
            own = request("GET", f'/notes/{original["id"]}', token=owner)
            assert own == original
            request("GET", f'/notes/{original["id"]}', 401)
            rejected = request("GET", f'/notes/{original["id"]}', 404, other)
            assert set(rejected) == {"status", "message", "timestamp"}
            request("DELETE", f'/notes/{original["id"]}', 404, other)
            assert request("GET", f'/notes/{original["id"]}', token=owner) == original
            passed("FR-6/US-6/NFR-2", {"owner": 200, "anonymous": 401, "otherRead": 404, "otherDelete": 404, "unchanged": True})
            request("DELETE", f'/notes/{multiple["id"]}', 204, owner)
            request("GET", f'/notes/{multiple["id"]}', 404, owner)
            ids = {n["id"] for n in request("GET", "/notes", token=owner)["content"]}
            assert multiple["id"] not in ids and original["id"] in ids
            passed("FR-7/US-7", {"deleted": 204, "deletedGet": 404, "absentFromList": True, "otherOwnNotePreserved": True})
            blank = io.BytesIO()
            Image.new("RGB", (640, 480), "white").save(blank, format="PNG")
            failure = wait(upload(owner, "Unreadable white image", [blank.getvalue()]), owner, "FAILED")
            assert failure["summaryText"] and failure["recognizedText"] is None
            assert request("GET", f'/notes/{failure["id"]}', token=owner) == failure
            passed("FR-4/error", {"status": "FAILED", "errorSaved": True, "get": 200})
            state = {"username": username, "password": password, "detail": original}
            (output / "private-state.json").write_text(json.dumps(state), encoding="utf-8")
        report["passed"] = True
    except Exception as exc:
        report["error"] = str(exc)
        raise
    finally:
        report["finishedAt"] = datetime.now(timezone.utc).isoformat()
        (output / name).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        client.close()


if __name__ == "__main__":
    main()
