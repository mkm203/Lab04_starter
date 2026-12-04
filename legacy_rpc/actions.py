"""The legacy vendor desk: one function per action of the tablets (provided, do not modify).

The tablets of the Marché de Mboppi and the Marché Sandaga send every request to one URL,
``POST /api/doOrderAction``, with a JSON body naming an *action* and its parameters:

    {"action": "acceptOrder", "vendor_id": "7c737e75-...", "order_id": "a81e1a66-..."}

``dispatch`` runs the action on the order book and ALWAYS returns a dict that the endpoint
sends with status 200: ``{"ok": true, ...}`` on success, ``{"ok": false, "error": "..."}``
on failure. The error is one of seven short texts; nothing says which parameter was wrong,
what the limit is, or whether trying again could help. This is Richardson's level 0: HTTP
is only a tunnel.
"""
from __future__ import annotations

from collections.abc import Callable

from orderbook.errors import IllegalTransition, InvalidText, NotFound
from orderbook.store import OrderBook


class MissingParameter(Exception):
    """A parameter the action needs is absent from the body (or null)."""


def _param(body: dict, name: str) -> object:
    value = body.get(name)
    if value is None:
        raise MissingParameter(name)
    return value


def get_vendor(book: OrderBook, body: dict) -> dict:
    return {"vendor": book.vendor(_param(body, "vendor_id"))}


def list_orders(book: OrderBook, body: dict) -> dict:
    # every order of the vendor, unpaginated; a status nobody has (a typo) matches nothing
    return {"orders": book.orders(_param(body, "vendor_id"), status=body.get("status"))}


def get_order(book: OrderBook, body: dict) -> dict:
    vendor_id, order_id = _param(body, "vendor_id"), _param(body, "order_id")
    return {"order": {**book.order(vendor_id, order_id), "notes": book.notes(vendor_id, order_id)}}


def accept_order(book: OrderBook, body: dict) -> dict:
    return {"order": book.act(_param(body, "vendor_id"), _param(body, "order_id"), "accept")}


def dispatch_order(book: OrderBook, body: dict) -> dict:
    return {"order": book.act(_param(body, "vendor_id"), _param(body, "order_id"), "dispatch")}


def reject_order(book: OrderBook, body: dict) -> dict:
    vendor_id, order_id = _param(body, "vendor_id"), _param(body, "order_id")
    return {"order": book.act(vendor_id, order_id, "reject", _param(body, "reason"))}


def list_notes(book: OrderBook, body: dict) -> dict:
    return {"notes": book.notes(_param(body, "vendor_id"), _param(body, "order_id"))}


def add_note(book: OrderBook, body: dict) -> dict:
    vendor_id, order_id = _param(body, "vendor_id"), _param(body, "order_id")
    note = book.add_note(vendor_id, order_id, _param(body, "text"))
    return {"note_id": note["id"]}            # the id only: the tablet asks again for the rest


def delete_note(book: OrderBook, body: dict) -> dict:
    book.delete_note(_param(body, "vendor_id"), _param(body, "order_id"), _param(body, "note_id"))
    return {}


ACTIONS: dict[str, Callable[[OrderBook, dict], dict]] = {
    "getVendor": get_vendor,
    "listOrders": list_orders,
    "getOrder": get_order,
    "acceptOrder": accept_order,
    "dispatchOrder": dispatch_order,
    "rejectOrder": reject_order,
    "listNotes": list_notes,
    "addNote": add_note,
    "deleteNote": delete_note,
}

# exception -> the text the tablet receives (checked in this order)
FAILURES: tuple[tuple[type[Exception], str], ...] = (
    (MissingParameter, "missing parameter"),
    (NotFound, "not found"),
    (IllegalTransition, "invalid state"),
    (InvalidText, "invalid text"),
)


def dispatch(book: OrderBook, body: object) -> dict:
    """Run the action named in *body*; return the answer the endpoint sends with status 200."""
    if not isinstance(body, dict):
        return {"ok": False, "error": "bad request"}
    action = body.get("action")
    if not isinstance(action, str) or action not in ACTIONS:
        return {"ok": False, "error": "unknown action"}
    try:
        answer = ACTIONS[action](book, body)
    except Exception as exc:                  # the legacy desk swallows everything
        for kind, text in FAILURES:
            if isinstance(exc, kind):
                return {"ok": False, "error": text}
        return {"ok": False, "error": "internal error"}
    return {"ok": True, **answer}
