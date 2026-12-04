"""The ``_links`` of every representation (M3): level 3 of the maturity model.

Shape (data/vendor-api.yaml, schema Link): ``_links`` is an object whose keys are relation
names and whose values are ``{"href": "<absolute path>"}``; a link that is not followed
with GET also says ``"method": "POST"``. The relations of this API:

    vendor       self, orders
    order        self, notes, and accept / dispatch / reject: only those its status allows
    note         self, order
    orders page  self, vendor, prev (unless offset is 0), next (if orders remain)
    notes page   self, order, prev, next (same rules)

Page links always carry limit and offset (and status, when the request filtered on it), in
this order: ``?status=paid&limit=10&offset=0``.
"""
from urllib.parse import urlencode

from orderbook.states import VENDOR_ACTIONS
from rest_api import paths
from rest_api.pages import PageQuery


def vendor_links(vendor_id: object) -> dict:
    """The links of a vendor: self and orders."""
    # TODO M3: self and orders (the table at the top of this module).
    #          Until then representations go out with "_links": {}.
    return {}


def order_links(vendor_id: object, order: dict) -> dict:
    """The links of an order: self, notes, then the actions its status allows (POST)."""
    # TODO M3: self, notes, then accept / dispatch / reject (method POST), only those that
    #          VENDOR_ACTIONS allows from order["status"], in the order of VENDOR_ACTIONS.
    return {}


def note_links(vendor_id: object, order_id: object, note: dict) -> dict:
    """The links of a note: self and the order it is written on."""
    # TODO M3: self and order.
    return {}


def page_links(path: str, query: PageQuery, total: int, parent: tuple[str, str]) -> dict:
    """self, the parent resource, prev when offset > 0, next when items remain after the page."""
    raise NotImplementedError("TODO M3: page_links -- self, the parent, prev (offset > 0: offset - limit, never below 0), next (when offset + limit < total); hrefs ?status=...&limit=...&offset=...")


def orders_page_links(vendor_id: object, query: PageQuery, total: int) -> dict:
    """The links of a page of orders."""
    # TODO M3: page_links(...) with the parent ("vendor", the vendor's path).
    return {}


def notes_page_links(vendor_id: object, order_id: object, query: PageQuery, total: int) -> dict:
    """The links of a page of notes."""
    # TODO M3: page_links(...) with the parent ("order", the order's path).
    return {}
