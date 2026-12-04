"""The REST facade: ten path operations over the order book (M1).

Each function is one row of the resource table (manual section 3.1, data/vendor-api.yaml);
its operationId-like name is the first word of the docstring, and the legacy action it
replaces is named after it. The decorator carries the promises of the operation (method,
path, success status code, response model, documented errors); the parameters carry its
inputs (path ids typed UUID, query parameters through pages.OrdersQuery / NotesQuery, the
request body); the body is one or two calls to the order book. Failures are not handled
here: the book raises NotFound or IllegalTransition and the handlers of errors.py answer.
"""
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Request, Response, status

from orderbook.store import OrderBook
from rest_api import links, pages, paths
from rest_api.pages import NotesQuery, OrdersQuery
from rest_api.schemas import (CONFLICT, NOT_FOUND, Note, NoteIn, NotesPage, OrdersPage,
                              RejectIn, Vendor, VendorOrder)

router = APIRouter()


def get_book(request: Request) -> OrderBook:
    """The order book of the application serving *request* (tests build one per test)."""
    return request.app.state.book


# Declare ``book: Book`` in a path operation and FastAPI passes the application's book.
Book = Annotated[OrderBook, Depends(get_book)]


def order_out(vendor_id: UUID, order: dict) -> dict:
    """An order of the book, ready to send: the vendor view plus its ``_links``."""
    return {**order, "_links": links.order_links(vendor_id, order)}


def note_out(vendor_id: UUID, order_id: UUID, note: dict) -> dict:
    """A note of the book, ready to send: the note plus its ``_links``."""
    return {**note, "_links": links.note_links(vendor_id, order_id, note)}


# ---------------------------------------------------------------------- the vendor
# TODO M1: give this function its route: the method and path of the resource table
#          (manual section 3.1), its parameters, status code, response model and errors
def get_vendor():
    """getVendor: the vendor and the link to its orders (legacy: getVendor)."""
    raise NotImplementedError("TODO M1: get_vendor -- the vendor plus its _links (links.vendor_links)")


# ---------------------------------------------------------------------- orders
# TODO M1: give this function its route: the method and path of the resource table
#          (manual section 3.1), its parameters, status code, response model and errors
def list_orders():
    """listOrders: one page of the vendor's orders, most recent first (legacy: listOrders)."""
    raise NotImplementedError("TODO M1: list_orders -- book.orders(vendor_id, status=query.status); orders (pages.page, order_out), total, _links")


# TODO M1: give this function its route: the method and path of the resource table
#          (manual section 3.1), its parameters, status code, response model and errors
def get_order():
    """getOrder: one order as the vendor sees it (legacy: getOrder)."""
    raise NotImplementedError("TODO M1: get_order -- order_out(vendor_id, book.order(...))")


# TODO M1: give this function its route: the method and path of the resource table
#          (manual section 3.1), its parameters, status code, response model and errors
def accept_order():
    """acceptOrder: paid -> progress (legacy: acceptOrder)."""
    raise NotImplementedError("TODO M1: accept_order -- book.act(vendor_id, order_id, 'accept')")


# TODO M1: give this function its route: the method and path of the resource table
#          (manual section 3.1), its parameters, status code, response model and errors
def dispatch_order():
    """dispatchOrder: progress -> dispatched, the rider has the bag (legacy: dispatchOrder)."""
    raise NotImplementedError("TODO M1: dispatch_order -- book.act(vendor_id, order_id, 'dispatch')")


# TODO M1: give this function its route: the method and path of the resource table
#          (manual section 3.1), its parameters, status code, response model and errors
def reject_order():
    """rejectOrder: created, paid or progress -> cancelled, with a reason (legacy: rejectOrder)."""
    raise NotImplementedError("TODO M1: reject_order -- a RejectIn body; book.act(..., 'reject', payload.reason)")


# ---------------------------------------------------------------------- notes
# TODO M1: give this function its route: the method and path of the resource table
#          (manual section 3.1), its parameters, status code, response model and errors
def list_notes():
    """listNotes: one page of the vendor's notes on the order, most recent first (legacy: listNotes)."""
    raise NotImplementedError("TODO M1: list_notes -- book.notes(...); notes (pages.page, note_out), total, _links")


# TODO M1: give this function its route: the method and path of the resource table
#          (manual section 3.1), its parameters, status code, response model and errors
def add_note():
    """addNote: 201, the new note, and its URL in the Location header (legacy: addNote)."""
    raise NotImplementedError("TODO M1: add_note -- 201, a NoteIn body, Location: paths.note(...)")


# TODO M1: give this function its route: the method and path of the resource table
#          (manual section 3.1), its parameters, status code, response model and errors
def get_note():
    """getNote: one note, where Location points (no legacy action)."""
    raise NotImplementedError("TODO M1: get_note -- note_out(..., book.note(...))")


# TODO M1: give this function its route: the method and path of the resource table
#          (manual section 3.1), its parameters, status code, response model and errors
def delete_note():
    """deleteNote: 204 and an empty body (legacy: deleteNote)."""
    raise NotImplementedError("TODO M1: delete_note -- 204 and nothing else")
