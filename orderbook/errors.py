"""What can go wrong in the order book (provided, do not modify).

The order book raises these exceptions; it never knows about HTTP. Each API decides what a
client sees: the legacy endpoint turns every one of them into ``{"ok": false, "error": ...}``
with status 200, the REST facade into a status code and ``{"detail": str(exc)}``.
"""


class NotFound(LookupError):
    """Base class: the vendor, the order or the note does not exist *for this vendor*."""

    kind = "Resource"

    def __init__(self, identifier: object) -> None:
        super().__init__(f"{self.kind} with id {identifier} not found")
        self.identifier = str(identifier)


class VendorNotFound(NotFound):
    """No vendor has this id."""

    kind = "Vendor"


class OrderNotFound(NotFound):
    """No order has this id, or the order holds none of this vendor's products."""

    kind = "Order"


class NoteNotFound(NotFound):
    """This vendor wrote no note with this id on this order."""

    kind = "Note"


class IllegalTransition(Exception):
    """The order's current status does not allow the vendor's action (state machine)."""

    def __init__(self, action: str, status: str, allowed_from: list[str]) -> None:
        super().__init__(f"Cannot {action} an order in status {status} "
                         f"(allowed from: {', '.join(allowed_from)})")
        self.action, self.status, self.allowed_from = action, status, allowed_from


class InvalidText(ValueError):
    """A note's text or a rejection reason is not a string of 1 to 140 characters."""
