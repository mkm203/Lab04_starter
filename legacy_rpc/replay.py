"""Replay a tablet's request log against the legacy desk (provided, do not modify).

    python3 -m legacy_rpc.replay [LOG]          (default: data/tablet_log.json)

Each entry of the log is ``{"at": "<UTC time, ending in Z>", "body": {...}}``: when a tablet
sent a request and the JSON body it sent. The replay builds a fresh order book from the seed
(its clock reads the time of the entry being replayed; note ids come from the deterministic
factory, as in the tests), sends every body to ``POST /api/doOrderAction`` in-process, and
prints what was sent and what came back. Exit status 0, or 2 (with a one-line message on
stderr) when the log cannot be read or an entry is malformed.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

from fastapi.testclient import TestClient

from legacy_rpc.app import create_app
from orderbook.clock import FROZEN_START, sequential_ids
from orderbook.errors import NotFound
from orderbook.store import DATA_DIR, OrderBook

DEFAULT_LOG = DATA_DIR / "tablet_log.json"


class LogClock:
    """The clock of a replay: it returns the time of the entry being replayed."""

    def __init__(self, now: datetime = FROZEN_START) -> None:
        self.now = now

    def __call__(self) -> datetime:
        return self.now


def parse_time(text: object) -> datetime:
    """An ISO 8601 UTC time ending in Z, else ValueError."""
    if not isinstance(text, str) or not text.endswith("Z"):
        raise ValueError(f"expected a UTC time ending in Z, got {text!r}")
    return datetime.fromisoformat(text)


def load_log(path: Path) -> list[dict]:
    """The entries of the log at *path*, checked; ValueError with a readable message otherwise."""
    try:
        entries = json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise ValueError(f"cannot read {path}: {exc.strerror}") from None
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise ValueError(f"{path} is not a JSON file ({exc})") from None
    if not isinstance(entries, list):
        raise ValueError(f"{path}: expected a JSON array of entries")
    for number, entry in enumerate(entries, 1):
        if not isinstance(entry, dict) or set(entry) != {"at", "body"}:
            raise ValueError(f'{path}: entry {number}: expected {{"at": ..., "body": ...}}')
        try:
            parse_time(entry["at"])
        except ValueError as exc:
            raise ValueError(f"{path}: entry {number}: {exc}") from None
    return entries


def replay(entries: list[dict], out=None) -> None:
    """Send every body to a fresh legacy desk and print the exchanges (on *out*, default stdout)."""
    out = sys.stdout if out is None else out
    clock = LogClock()
    book = OrderBook.from_seed(clock=clock, new_id=sequential_ids())
    client = TestClient(create_app(book))
    for entry in entries:
        clock.now = parse_time(entry["at"])
        body = entry["body"]
        try:
            who = book.vendor(body.get("vendor_id"))["name"] if isinstance(body, dict) else "?"
        except NotFound:
            who = "unknown vendor"
        response = client.post("/api/doOrderAction", json=body)
        print(f"{entry['at'][11:19]}  {who}", file=out)
        print(f"  sent      POST /api/doOrderAction {json.dumps(body, ensure_ascii=False)}", file=out)
        print(f"  received  {response.status_code} {json.dumps(response.json(), ensure_ascii=False)}",
              file=out)


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) > 1:
        print("usage: python3 -m legacy_rpc.replay [LOG]", file=sys.stderr)
        return 2
    try:
        entries = load_log(Path(args[0]) if args else DEFAULT_LOG)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    replay(entries)
    return 0


if __name__ == "__main__":
    sys.exit(main())
