"""The legacy endpoint itself (provided, do not modify): one URL, one method, always 200.

The body is parsed by hand, as the legacy desk always did: a body that is not JSON is not a
422, it is ``{"ok": false, "error": "bad request"}`` with status 200 like everything else.
The REST facade serves this same function at the same path, marked deprecated, so that the
old tablets keep working while the new app is written against the facade.
"""
import json

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from legacy_rpc.actions import dispatch

router = APIRouter()


@router.post("/api/doOrderAction", summary="The tablets' only endpoint (level 0)")
async def do_order_action(request: Request) -> JSONResponse:
    """doOrderAction: {"action": ..., "vendor_id": ..., ...} in, status 200 out, whatever happens."""
    try:
        body = json.loads(await request.body())
    except ValueError:                        # not JSON, or not UTF-8
        body = None
    return JSONResponse(dispatch(request.app.state.book, body))
