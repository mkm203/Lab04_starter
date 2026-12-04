"""The legacy vendor desk on its own (provided, do not modify).

``create_app(book)`` serves only ``POST /api/doOrderAction`` (plus the generated docs) over
*book*. The REST facade's own ``create_app`` serves the same endpoint next to the new
resources, over the same book; ``python3 -m rest_api`` runs that combined application.
"""
from fastapi import FastAPI

from legacy_rpc import api
from orderbook.store import OrderBook


def create_app(book: OrderBook | None = None) -> FastAPI:
    """The legacy application; *book* defaults to the seed data of data/."""
    app = FastAPI(title="MboaChop vendor desk (legacy)", version="0.9.0",
                  description="The tablets' level-0 endpoint (fictional platform).",
                  swagger_ui_oauth2_redirect_url=None)
    app.include_router(api.router)
    app.state.book = book if book is not None else OrderBook.from_seed()
    return app
