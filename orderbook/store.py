"""The order book: everything the vendor desk knows, in memory (provided, do not modify).

ONE OrderBook object serves BOTH APIs of this lab: the legacy endpoint
``POST /api/doOrderAction`` (package legacy_rpc) and the REST facade (package rest_api).
Whatever one API changes, the other sees at once.

What it holds (loaded from data/*.json, copied from the platform's shared seed):
  * the customers' orders, as in data/orders.json;
  * the products (to know which vendor sells what, and at what price) and the vendors
    with their markets;
  * the notes vendors write on orders (none at start).

A vendor sees an order only if the order holds at least one of the vendor's products, and
then sees only those lines: the *vendor view*. Clarisse's order a81e1a66 holds a line of
Chez Maman Suzanne (two Ndolè plantain) and a line of Ets. Kameni (a bunch of plantains):
each vendor sees its own line, and both see the one status of the order.

Every method returns JSON-ready dicts (copies) and raises the exceptions of
orderbook.errors; nothing here knows about HTTP. Absent optional fields are omitted, never
None. Everything is lost when the process stops; the seed comes back.
"""
from __future__ import annotations

import copy
import itertools
import json
import uuid
from collections.abc import Callable, Iterable
from datetime import datetime, timezone
from pathlib import Path

from orderbook.clock import new_note_id, utc_now
from orderbook.errors import InvalidText, NoteNotFound, OrderNotFound, VendorNotFound
from orderbook.states import Status, next_status

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
TIMESTAMP_FORMAT = "%Y-%m-%dT%H:%M:%SZ"
MAX_TEXT = 140


def check_text(value: object) -> str:
    """A note's text or a rejection reason: a string of 1 to 140 characters, else InvalidText."""
    if not isinstance(value, str) or not 1 <= len(value) <= MAX_TEXT:
        raise InvalidText(f"expected a string of 1 to {MAX_TEXT} characters")
    return value


class OrderBook:
    """Orders, products, vendors, markets and notes, with the operations both APIs need."""

    def __init__(self, orders: Iterable[dict], products: Iterable[dict],
                 vendors: Iterable[dict], markets: Iterable[dict], *,
                 clock: Callable[[], datetime] = utc_now,
                 new_id: Callable[[], uuid.UUID] = new_note_id) -> None:
        self._orders: dict[str, dict] = {o["id"]: copy.deepcopy(o) for o in orders}
        self._products = {p["id"]: copy.deepcopy(p) for p in products}
        self._vendors = {v["id"]: copy.deepcopy(v) for v in vendors}
        self._markets = {m["id"]: copy.deepcopy(m) for m in markets}
        self._notes: list[dict] = []
        self._sequence = itertools.count(1)
        self.clock = clock
        self.new_id = new_id

    @classmethod
    def from_seed(cls, data_dir: Path = DATA_DIR, **kwargs) -> OrderBook:
        """A book holding the seed files of *data_dir* (default: data/)."""
        def load(name: str) -> list[dict]:
            with (data_dir / f"{name}.json").open(encoding="utf-8") as fh:
                return json.load(fh)
        return cls(load("orders"), load("products"), load("vendors"), load("markets"), **kwargs)

    # ------------------------------------------------------------------ vendors
    def _vendor_id(self, vendor_id: object) -> str:
        """The canonical id of an existing vendor; VendorNotFound otherwise."""
        wanted = str(vendor_id)
        if wanted not in self._vendors:
            raise VendorNotFound(vendor_id)
        return wanted

    def vendor(self, vendor_id: object) -> dict:
        """The vendor: id, name and the name of its market."""
        vendor = self._vendors[self._vendor_id(vendor_id)]
        return {"id": vendor["id"], "name": vendor["name"],
                "market": self._markets[vendor["market_id"]]["name"]}

    # ------------------------------------------------------------------ orders
    def _lines(self, vendor_id: str, order: dict) -> list[dict]:
        """The lines of *order* that are products of *vendor_id*, with name and unit price."""
        lines = []
        for item in order["items"]:
            product = self._products.get(item["product_id"])
            if product is None or product["vendor_id"] != vendor_id:
                continue
            line = {"product_id": item["product_id"], "name": product["name"],
                    "quantity": item["quantity"], "price_fcfa": product["priceFcfa"]}
            if item.get("note") is not None:
                line["note"] = item["note"]
            lines.append(line)
        return lines

    def _view(self, vendor_id: str, order: dict) -> dict:
        """What *vendor_id* sees of *order* (a new dict)."""
        lines = self._lines(vendor_id, order)
        view = {"id": order["id"], "created": order["created"], "status": order["status"],
                "items": lines,
                "total_fcfa": sum(line["price_fcfa"] * line["quantity"] for line in lines)}
        if order.get("reject_reason") is not None:
            view["reject_reason"] = order["reject_reason"]
        return view

    def _record(self, vendor_id: str, order_id: object) -> dict:
        """The stored order (not a copy) if it holds a line of *vendor_id*; OrderNotFound otherwise."""
        order = self._orders.get(str(order_id))
        if order is None or not self._lines(vendor_id, order):
            raise OrderNotFound(order_id)
        return order

    def orders(self, vendor_id: object, status: str | None = None) -> list[dict]:
        """Every order of the vendor, most recent first (``created`` descending), optionally
        only those in *status*. No pagination: callers slice the list."""
        vid = self._vendor_id(vendor_id)
        views = [self._view(vid, order) for order in self._orders.values()
                 if self._lines(vid, order)]
        if status is not None:
            views = [view for view in views if view["status"] == str(status)]
        return sorted(views, key=lambda view: view["created"], reverse=True)

    def order(self, vendor_id: object, order_id: object) -> dict:
        """The vendor view of one order; VendorNotFound or OrderNotFound."""
        vid = self._vendor_id(vendor_id)
        return self._view(vid, self._record(vid, order_id))

    def act(self, vendor_id: object, order_id: object, action: str,
            reason: object = None) -> dict:
        """Apply the vendor's *action* (accept, dispatch, reject) and return the new view.

        reject needs a *reason* (1 to 140 characters), which the order keeps as
        ``reject_reason``. Raises VendorNotFound, OrderNotFound, IllegalTransition (the
        order is left unchanged) or InvalidText.
        """
        vid = self._vendor_id(vendor_id)
        order = self._record(vid, order_id)
        target = next_status(order["status"], action)
        if action == "reject":
            order["reject_reason"] = check_text(reason)
        order["status"] = target.value
        return self._view(vid, order)

    # ------------------------------------------------------------------ notes
    @staticmethod
    def _public(note: dict) -> dict:
        return {"id": note["id"], "created": note["created"], "text": note["text"]}

    def _mine(self, vid: str, order: dict) -> list[dict]:
        return [n for n in self._notes if n["order_id"] == order["id"] and n["vendor_id"] == vid]

    def notes(self, vendor_id: object, order_id: object) -> list[dict]:
        """The vendor's notes on the order, most recent first (each vendor sees only its own)."""
        vid = self._vendor_id(vendor_id)
        mine = self._mine(vid, self._record(vid, order_id))
        newest_first = sorted(mine, key=lambda n: (n["created"], n["seq"]), reverse=True)
        return [self._public(note) for note in newest_first]

    def note(self, vendor_id: object, order_id: object, note_id: object) -> dict:
        """One of the vendor's notes on the order; NoteNotFound when there is none with that id."""
        vid = self._vendor_id(vendor_id)
        for note in self._mine(vid, self._record(vid, order_id)):
            if note["id"] == str(note_id):
                return self._public(note)
        raise NoteNotFound(note_id)

    def add_note(self, vendor_id: object, order_id: object, text: object) -> dict:
        """Store a new note (id from self.new_id, created from self.clock); return it.

        Everything is checked before an id or a time is taken, so a refused note consumes
        neither (the deterministic ids of the tests depend on it).
        """
        vid = self._vendor_id(vendor_id)
        order = self._record(vid, order_id)
        text = check_text(text)
        note = {"id": str(self.new_id()),
                "created": self.clock().astimezone(timezone.utc).strftime(TIMESTAMP_FORMAT),
                "text": text, "order_id": order["id"], "vendor_id": vid,
                "seq": next(self._sequence)}
        self._notes.append(note)
        return self._public(note)

    def delete_note(self, vendor_id: object, order_id: object, note_id: object) -> None:
        """Remove one of the vendor's notes; NoteNotFound when there is none with that id."""
        self.note(vendor_id, order_id, note_id)
        self._notes = [n for n in self._notes if n["id"] != str(note_id)]

    # ------------------------------------------------------------------ outside actors
    # Customers pay and riders deliver through other applications. In this lab their moves
    # reach the book only through these two methods, used by test fixtures and examples.
    def put_order(self, order: dict) -> None:
        """Add (or replace) a customer order, shaped like a record of data/orders.json."""
        self._orders[order["id"]] = copy.deepcopy(order)

    def set_status(self, order_id: object, status: str) -> None:
        """Give an order any of the six statuses, without the state machine."""
        self._orders[str(order_id)]["status"] = Status(status).value
