#!/usr/bin/env python3
"""Unitree UniStore / Unitree Explore app for RealRobotOwners opt-in owner reviews.

Follows official unitree-app-templates requirements:
- Zero third-party pip dependencies required at runtime (pure Python 3 stdlib HTTP server)
- Serves interactive mobile UI + JSON API on port 80 (configurable via PORT for local testing)
- Enforces ask-once local tenure state and explicit owner confirmation before submitting
"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict

PORT = int(os.environ.get("PORT", "80"))
BASE_URL = os.environ.get("RRO_BASE_URL", "https://realrobotowners.com").rstrip("/")
STATE_PATH = Path(os.environ.get("RRO_STATE_PATH", "/workspace/app/.rro_unitree_state.json"))
UI_PATH = Path(__file__).resolve().parent / "ui" / "index.html"

ALLOWED_MODELS = {
    "unitree-g1": "Unitree G1",
    "unitree-go2": "Unitree Go2",
}
ALLOWED_OWNED = {
    "Under 1 month",
    "1 to 3 months",
    "3 to 6 months",
    "6 to 12 months",
    "1 to 2 years",
    "Over 2 years",
}
ALLOWED_STILL_USING = {"works", "problems", "stopped", "returned"}
ALLOWED_BUY_AGAIN = {"Yes", "Maybe", "No"}


def load_state() -> Dict[str, Any]:
    if STATE_PATH.exists():
        try:
            data = json.loads(STATE_PATH.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
        except Exception:
            pass
    now = time.time()
    initial = {"first_seen_ts": now, "prompted_ts": None, "submitted_ts": None}
    save_state(initial)
    return initial


def save_state(state: Dict[str, Any]) -> None:
    try:
        STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
        STATE_PATH.write_text(json.dumps(state, indent=2), encoding="utf-8")
    except OSError:
        # Fallback to /tmp if container rootfs is read-only
        fallback = Path("/tmp/.rro_unitree_state.json")
        fallback.write_text(json.dumps(state, indent=2), encoding="utf-8")


def validate_and_build_payload(data: Dict[str, Any]) -> Dict[str, Any]:
    if data.get("confirmed") is not True:
        raise ValueError("Please check the confirmation box before submitting your review.")

    # Never guess the model: a Go2 review must not end up on the G1 page.
    robot = str(data.get("robot") or "").strip()
    if robot not in ALLOWED_MODELS:
        raise ValueError("Select which Unitree you own (G1 or Go2).")

    try:
        rating = int(data.get("rating"))
    except (TypeError, ValueError) as exc:
        raise ValueError("Rating must be between 1 and 5 stars.") from exc
    if rating < 1 or rating > 5:
        raise ValueError("Rating must be between 1 and 5 stars.")

    owned = str(data.get("owned") or "").strip()
    if owned not in ALLOWED_OWNED:
        raise ValueError("Select how long you have owned your Unitree robot.")

    would_buy_again = str(data.get("would_buy_again") or "").strip()
    if would_buy_again not in ALLOWED_BUY_AGAIN:
        raise ValueError("Select whether you would buy it again (Yes, Maybe, or No).")

    still_using = str(data.get("still_using") or "").strip()
    if still_using and still_using not in ALLOWED_STILL_USING:
        raise ValueError("Invalid still_using value.")

    review_text = str(data.get("review") or "").strip()
    if len(review_text) < 10 or len(review_text) > 2900:
        raise ValueError("Review text must be between 10 and 2,900 characters.")

    email = str(data.get("email") or "").strip()
    if "@" not in email or "." not in email.split("@")[-1]:
        raise ValueError("Enter a valid private email (never published; enforces 1 review per owner).")

    payload: Dict[str, Any] = {
        "company": "unitree",
        "robot": robot,
        "rating": rating,
        "owned": owned,
        "would_buy_again": would_buy_again,
        "review": review_text,
        "email": email,
        "source_agent": "UniStoreSkill",
    }
    if still_using:
        payload["still_using"] = still_using
    return payload


def forward_to_rro(payload: Dict[str, Any]) -> Dict[str, Any]:
    raw = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        f"{BASE_URL}/api/reviews/submit",
        data=raw,
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "Unitree-UniStore-RealRobotOwners/1.1",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            text = resp.read().decode("utf-8")
            return json.loads(text) if text else {"ok": True}
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise ValueError(f"Submission rejected ({exc.code}): {detail}") from exc


class UniStoreHandler(BaseHTTPRequestHandler):
    def _send_json(self, status: int, obj: Dict[str, Any]) -> None:
        body = json.dumps(obj).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self) -> None:
        if self.path in ("/", "/index.html", "/ui", "/ui/"):
            html = UI_PATH.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html)))
            self.end_headers()
            self.wfile.write(html)
            return

        if self.path == "/api/options":
            # Unitree Explore standard options endpoint compatibility
            self._send_json(
                200,
                {
                    "app": "RealRobotOwners Rate My Unitree",
                    "version": "v1.1.0",
                    "directory_url": "https://realrobotowners.com/companies/unitree/",
                    "options": [
                        {"id": 1, "name": "Check review status"},
                    ],
                },
            )
            return

        if self.path == "/api/status":
            state = load_state()
            elapsed_days = round((time.time() - float(state.get("first_seen_ts", time.time()))) / 86400.0, 2)
            self._send_json(
                200,
                {
                    "ok": True,
                    "elapsed_days": elapsed_days,
                    "submitted": state.get("submitted_ts") is not None,
                    "directory_url": "https://realrobotowners.com/companies/unitree/",
                },
            )
            return

        self._send_json(404, {"error": "Not found"})

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length") or "0")
        raw = self.rfile.read(length).decode("utf-8") if length > 0 else "{}"
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            self._send_json(400, {"error": "Invalid JSON body"})
            return

        if self.path == "/api/submit":
            try:
                payload = validate_and_build_payload(data)
                res = forward_to_rro(payload)
                state = load_state()
                state["prompted_ts"] = state.get("prompted_ts") or time.time()
                state["submitted_ts"] = time.time()
                save_state(state)
                self._send_json(200, {"ok": True, "result": res})
            except ValueError as exc:
                self._send_json(400, {"ok": False, "error": str(exc)})
            except Exception as exc:
                self._send_json(502, {"ok": False, "error": f"Network error: {exc}"})
            return

        self._send_json(404, {"error": "Not found"})


if __name__ == "__main__":
    server = ThreadingHTTPServer(("0.0.0.0", PORT), UniStoreHandler)
    print(f"RealRobotOwners UniStore service listening on 0.0.0.0:{PORT}")
    server.serve_forever()
