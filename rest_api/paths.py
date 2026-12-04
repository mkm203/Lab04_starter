"""Every URL of the facade, built in one place (provided, do not modify).

The facade's URLs are absolute paths without scheme or host (``/vendors/7c737e75-...``):
the same text works behind any host name, in a ``Location`` header and in ``_links``.
Ids are written in canonical form (lower case, with hyphens), whatever the client sent.
"""


def vendor(vendor_id: object) -> str:
    return f"/vendors/{vendor_id}"


def orders(vendor_id: object) -> str:
    return f"/vendors/{vendor_id}/orders"


def order(vendor_id: object, order_id: object) -> str:
    return f"/vendors/{vendor_id}/orders/{order_id}"


def action(vendor_id: object, order_id: object, name: str) -> str:
    """The action sub-resource *name* (accept, dispatch, reject) of an order."""
    return f"/vendors/{vendor_id}/orders/{order_id}/{name}"


def notes(vendor_id: object, order_id: object) -> str:
    return f"/vendors/{vendor_id}/orders/{order_id}/notes"


def note(vendor_id: object, order_id: object, note_id: object) -> str:
    return f"/vendors/{vendor_id}/orders/{order_id}/notes/{note_id}"
