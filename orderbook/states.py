"""The order state machine, as the vendors' tablets move it (provided, do not modify).

Binding machine (course map 6.5): created --pay--> paid --fulfilment starts--> progress
--rider collects--> dispatched --> delivered; cancel leads to cancelled from created, paid
and progress. A vendor moves an order along three of these arrows and no other:

    accept    paid                       -> progress    (the vendor starts preparing)
    dispatch  progress                   -> dispatched  (the rider has collected the bag)
    reject    created, paid, progress    -> cancelled   (the vendor cannot serve it)

Paying belongs to the customer and delivering to the rider; neither is a vendor action.
Any other (status, action) pair is an illegal transition: the order book raises
IllegalTransition, which the REST facade answers with 409 Conflict.
"""
from enum import StrEnum

from orderbook.errors import IllegalTransition


class Status(StrEnum):
    """The six statuses of an order (the same as in the Orders API)."""

    CREATED = "created"
    PAID = "paid"
    PROGRESS = "progress"
    DISPATCHED = "dispatched"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"


# action -> (the statuses it is allowed from, the status it leads to); this order is the
# order in which the facade lists the action links of an order.
VENDOR_ACTIONS: dict[str, tuple[tuple[Status, ...], Status]] = {
    "accept": ((Status.PAID,), Status.PROGRESS),
    "dispatch": ((Status.PROGRESS,), Status.DISPATCHED),
    "reject": ((Status.CREATED, Status.PAID, Status.PROGRESS), Status.CANCELLED),
}


def next_status(current: str, action: str) -> Status:
    """The status an order in status *current* reaches through the vendor's *action*.

    Raises IllegalTransition when the action is not allowed from *current*, and ValueError
    when *current* is not one of the six statuses or *action* is not a vendor action (a bug
    in the caller, never a client error).
    """
    status = Status(current)
    if action not in VENDOR_ACTIONS:
        raise ValueError(f"unknown action {action!r}: expected one of {list(VENDOR_ACTIONS)}")
    sources, target = VENDOR_ACTIONS[action]
    if status not in sources:
        raise IllegalTransition(action, status.value, [s.value for s in sources])
    return target
