"""The pydantic models of the facade: what it answers (provided) and what it accepts (M1).

Response models (provided): Link, Vendor, OrderLine, VendorOrder, OrdersPage, Note,
NotesPage and Error, the representations of data/vendor-api.yaml. Declare them on your path
operations with ``response_model=...`` and ``response_model_exclude_none=True`` on every
operation that answers with a body: an absent optional field (a line's ``note``, an order's
``reject_reason``, a link's ``method``) is omitted, never sent as ``null``.

A pydantic field may not start with an underscore (``_links`` would be a private attribute),
so the models name the field ``links`` and give it the alias ``"_links"``: FastAPI reads the
alias from the dicts you return and writes it in the JSON it sends.

NOT_FOUND and CONFLICT are ready-made ``responses=`` entries: they document an operation's
404 or 409 answer (and its body, Error) in the generated OpenAPI document.

Request models (M1, yours): NoteIn and RejectIn.
"""
from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

from orderbook.states import Status


class Link(BaseModel):
    """One entry of ``_links``: an absolute path, and the method when it is not GET."""

    href: str
    method: Literal["POST"] | None = None


Links = dict[str, Link]


class Vendor(BaseModel):
    """GET /vendors/{vendor_id}: the entry point of a tablet."""

    id: UUID
    name: str
    market: str
    links: Links = Field(alias="_links")


class OrderLine(BaseModel):
    """One line of an order that belongs to this vendor, with the product's name and unit price."""

    product_id: UUID
    name: str
    quantity: int
    price_fcfa: int
    note: str | None = None


class VendorOrder(BaseModel):
    """An order as one vendor sees it: only that vendor's lines, the order's one status."""

    id: UUID
    created: datetime
    status: Status
    items: list[OrderLine]
    total_fcfa: int
    reject_reason: str | None = None
    links: Links = Field(alias="_links")


class OrdersPage(BaseModel):
    """GET /vendors/{vendor_id}/orders: one page of orders and the number of matching orders."""

    orders: list[VendorOrder]
    total: int
    links: Links = Field(alias="_links")


class Note(BaseModel):
    """A note a vendor wrote on an order."""

    id: UUID
    created: datetime
    text: str
    links: Links = Field(alias="_links")


class NotesPage(BaseModel):
    """GET .../notes: one page of the vendor's notes on an order."""

    notes: list[Note]
    total: int
    links: Links = Field(alias="_links")


class Error(BaseModel):
    """The body of every 404, 405 and 409 answer of the facade."""

    detail: str


NOT_FOUND = {404: {"model": Error, "description": "No such vendor, order or note for this vendor"}}
CONFLICT = {409: {"model": Error, "description": "The order's status does not allow this action"}}


# ---------------------------------------------------------------------- M1: request bodies
class NoteIn(BaseModel):
    """The body of POST .../notes."""

    # TODO M1: text: a string of 1 to 140 characters, required (Field(min_length=..., max_length=...));
    #          unknown fields are ignored (pydantic's default)


class RejectIn(BaseModel):
    """The body of POST .../reject: why the vendor cannot serve the order."""

    # TODO M1: reason: a string of 1 to 140 characters, required
