"""The application factory of the vendor desk (provided, do not modify).

``create_app(book)`` builds ONE FastAPI application over ONE order book. It serves:
  * the REST facade: the path operations of ``rest_api.api`` (yours), added with
    ``app.include_router``;
  * the legacy endpoint ``POST /api/doOrderAction``, the very function of ``legacy_rpc``,
    marked deprecated: the old tablets keep working while the new app moves to the facade;
  * the generated documentation: /docs, /redoc, /openapi.json.
It registers the error handlers of ``rest_api.errors`` (yours). The tests read the
operations from ``app.openapi()["paths"]``.

One handler is provided here rather than in errors.py, because it is framework plumbing,
not a decision of the contract: FastAPI answers 400 to a body it cannot even decode (bytes
that are not UTF-8, arrays nested deeper than its JSON parser goes), and the contract
documents 422 for every malformed request. ``unreadable_body`` turns exactly that 400 into
the facade's 422 and hands every other HTTP error to your ``errors.http_error``.
"""
from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from starlette.exceptions import HTTPException as StarletteHTTPException

from legacy_rpc import api as legacy_api
from orderbook.errors import IllegalTransition, NotFound
from orderbook.store import OrderBook
from rest_api import api, errors

DESCRIPTION = ("MboaChop vendor orders API: the tablets of the market vendors read their orders, "
               "accept, dispatch or reject them and write notes (fictional platform; in-memory "
               "implementation of Lab 4). The legacy endpoint stays until every tablet has moved.")


async def unreadable_body(request: Request, exc: StarletteHTTPException) -> Response:
    """A body FastAPI could not decode -> 422 json_invalid at ["body"]; anything else -> errors.http_error.

    FastAPI raises that 400 *from* the decoding error (``exc.__cause__`` is set); a 400 raised
    by your own code has no cause and still reaches the client as 400.
    """
    if exc.status_code == status.HTTP_400_BAD_REQUEST and exc.__cause__ is not None:
        return JSONResponse(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, content={"detail": [
            {"loc": ["body"], "msg": str(exc.detail), "type": "json_invalid"}]})
    return await errors.http_error(request, exc)


def create_app(book: OrderBook | None = None) -> FastAPI:
    """Build the application; *book* defaults to the seed data of data/."""
    app = FastAPI(title="MboaChop Vendor Orders API", version="1.0.0", description=DESCRIPTION,
                  swagger_ui_oauth2_redirect_url=None)
    app.include_router(api.router)
    app.add_api_route("/api/doOrderAction", legacy_api.do_order_action, methods=["POST"],
                      deprecated=True, tags=["legacy"],
                      summary="Legacy level-0 endpoint of the old tablets (always 200)")
    app.state.book = book if book is not None else OrderBook.from_seed()
    app.add_exception_handler(NotFound, errors.not_found)
    app.add_exception_handler(IllegalTransition, errors.conflict)
    app.add_exception_handler(RequestValidationError, errors.validation_error)
    app.add_exception_handler(StarletteHTTPException, unreadable_body)
    return app
