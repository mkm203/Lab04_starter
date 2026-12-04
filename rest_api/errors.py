"""The error answers of the facade (M2): one status code per kind of failure, one body shape.

create_app (provided) registers the handlers below (http_error through app.py's
unreadable_body, which first turns a body FastAPI could not decode into a 422). Every error
the facade sends is ``{"detail": ...}``:

    404  {"detail": "Order with id <id> not found"}      the book raised NotFound
    405  {"detail": "Method Not Allowed"} + Allow header  the path exists, the method does not
    409  {"detail": "Cannot accept an order in status created (allowed from: paid)"}
    422  {"detail": [{"loc": [...], "msg": "...", "type": "..."}, ...]}

The 422 keeps three keys of each pydantic error and drops the others (``input`` would echo
the client's data back, ``ctx`` and ``url`` change with the library's version).
"""
from fastapi import Request, status
from fastapi.exception_handlers import http_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.routing import compile_path

from orderbook.errors import IllegalTransition, NotFound

# The order in which an Allow header lists methods (the order of the course's method table).
METHOD_ORDER = ("GET", "POST", "PUT", "PATCH", "DELETE")


def not_found(request: Request, exc: NotFound) -> JSONResponse:
    """NotFound (vendor, order or note) -> 404 {"detail": str(exc)}."""
    raise NotImplementedError("TODO M2: not_found -- a JSONResponse: status 404, body {'detail': str(exc)}")


def conflict(request: Request, exc: IllegalTransition) -> JSONResponse:
    """IllegalTransition -> 409 {"detail": str(exc)}; the order is unchanged."""
    raise NotImplementedError("TODO M2: conflict -- a JSONResponse: status 409, body {'detail': str(exc)}")


def validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
    """A request that breaks a declaration -> 422, each error reduced to loc, msg and type."""
    raise NotImplementedError("TODO M2: validation_error -- a JSONResponse: status 422, body {'detail': [...]} with loc (a list), msg and type of each error of exc.errors(), nothing else")


def allowed_methods(request: Request) -> list[str]:
    """Every method the application documents for the path of *request*, in METHOD_ORDER.

    The application's OpenAPI document (``request.app.openapi()["paths"]``) lists each path
    template with its methods; a template matches the requested path when the regular
    expression Starlette compiles from it (``compile_path``) matches. Several operations can
    share one path (GET and DELETE of a note), so the methods of every matching template count.
    """
    raise NotImplementedError("TODO M2: allowed_methods -- the methods of every path template of request.app.openapi()['paths'] whose compile_path(template) regex matches request.url.path, upper case, in METHOD_ORDER")


async def http_error(request: Request, exc: StarletteHTTPException) -> Response:
    """405 -> {"detail": "Method Not Allowed"} with an Allow header listing EVERY method the
    document lists for the path; any other HTTP error (404 for an unknown path, a 405 on an
    undocumented route such as /docs) -> FastAPI's usual answer."""
    # TODO M2: a 405 must list EVERY method of the path in its Allow header (allowed_methods),
    #          with the body {"detail": "Method Not Allowed"}; other errors keep FastAPI's answer.
    #          Until then FastAPI answers alone, and its Allow names the methods of ONE route only.
    return await http_exception_handler(request, exc)
