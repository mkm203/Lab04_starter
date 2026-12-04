"""Query parameters and pages of the two lists (M3).

A list operation receives its query parameters through a dependency that returns a
PageQuery: ``query: OrdersQuery`` in ``list_orders`` and ``query: NotesQuery`` in
``list_notes``. Declaring the parameters in these two functions (with their bounds) makes
FastAPI validate them (422) and document them in /openapi.json. ``page`` cuts one page out
of a whole list.
"""
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Query

from orderbook.states import Status


@dataclass(frozen=True)
class PageQuery:
    """What a list request asks for: a page (limit, offset) and, for orders, a status."""

    limit: int = 10
    offset: int = 0
    status: Status | None = None


# TODO M3: declare the query parameters of GET .../orders: status (one of the six statuses,
#          optional), limit (1-100, default 10), offset (>= 0, default 0), with Query(...)
#          bounds, and return them in a PageQuery. Until then the list takes no parameter.
def orders_query() -> PageQuery:
    """The query parameters of GET /vendors/{vendor_id}/orders: status, limit, offset."""
    return PageQuery()


# TODO M3: declare limit (1-100, default 10) and offset (>= 0, default 0), as for orders.
def notes_query() -> PageQuery:
    """The query parameters of GET .../notes: limit, offset."""
    return PageQuery()


OrdersQuery = Annotated[PageQuery, Depends(orders_query)]
NotesQuery = Annotated[PageQuery, Depends(notes_query)]


def page(items: list[dict], query: PageQuery) -> list[dict]:
    """The page of *items* (already filtered and sorted) that *query* asks for."""
    # TODO M3: the page that query asks for: skip query.offset items, keep at most query.limit.
    #          Until then every list comes whole, in one page.
    return items
