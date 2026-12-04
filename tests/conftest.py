"""Shared fixtures, seed constants and the contract check of every response.

The application runs IN-PROCESS through TestClient: no network, no port. Each test gets a
fresh application over a fresh order book holding the seed data of data/, with a
deterministic clock (2026-10-05T09:00:00Z, then one minute more for each new note) and a
sequential id factory (uuid5 in the course namespace), so the ids and times of new notes are
known in advance. The legacy endpoint is served by the same application, over the same book.

``api`` wraps TestClient. A call names the operation by its path template, for example
``api.get(ORDER, vendor_id=SUZANNE, order_id=CLARISSE_O1)``, and every response is checked
against data/vendor-api.yaml (the contract of the facade):
  * a method the contract lists for the path: the status code must be one it documents
    (success or error); the body must validate against the schema named for that code
    (jsonschema, $refs resolved inside the YAML; ids are UUIDs, times UTC ending in "Z");
    a 201 must carry a Location header holding an absolute path; a 204 has an empty body;
  * a method the contract does not list for the path: 405, an Allow header listing the
    methods it does list (in the order GET, POST, PUT, PATCH, DELETE) and an Error body.
"""
from __future__ import annotations

import functools
import json
import re
import uuid
from datetime import datetime
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient
from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012

from orderbook.clock import TickingClock, sequential_ids
from orderbook.store import OrderBook
from rest_api.app import create_app

# ----------------------------------------------------------------------------- seed data
SUZANNE = "7c737e75-653f-5210-b357-ab642d777bf6"      # Chez Maman Suzanne, Marché de Mboppi
KAMENI = "56083e36-597c-57f3-a306-be1551638285"       # Ets. Kameni Fruits & Légumes, Sandaga
NDOLE_PALACE = "5105fb95-fd81-5b5e-8058-dc56fc1d7546"  # Ndolè Palace, Marché de Bonamoussadi
GARBA = "5fa92685-61b5-5403-841a-1e0c6fc8bba2"        # Alhadji Garba Viande: no seed order
WOURI = "1d5dd921-dc5f-5a5d-980c-a443729ab6cc"        # La Poissonnerie du Wouri: no seed order
UNKNOWN = "00000000-0000-4000-8000-000000000000"      # a well-formed id nobody has

CLARISSE_O1 = "a81e1a66-05c9-5a46-902c-5bfc40cc2806"   # created    07:31  Suzanne + Kameni
ARNAUD_O2 = "92907a75-96a5-5f0a-9a87-584017c3f93d"     # paid       07:40  Ndolè Palace
FADIMATOU_O3 = "5a21a138-63f7-53c4-bdad-49047e8cc742"  # progress   08:05  Kameni
KEVIN_O4 = "21dda6b1-1d2f-5a7b-86f7-4ada790da37b"      # dispatched 08:20  Suzanne
SANDRINE_O5 = "1de370df-6298-5ef9-b548-86f405c61101"   # delivered  (4 Oct) Ndolè Palace
CLARISSE_O6 = "9842b2bb-b408-52b8-8367-fccd81f68ad3"   # cancelled  (4 Oct) Suzanne
SUZANNE_NEWEST_FIRST = [KEVIN_O4, CLARISSE_O1, CLARISSE_O6]
KAMENI_NEWEST_FIRST = [FADIMATOU_O3, CLARISSE_O1]
NDOLE_PALACE_NEWEST_FIRST = [ARNAUD_O2, SANDRINE_O5]

NDOLE_PLANTAIN = "c0179be2-e631-5719-aa93-d6b2389c37b9"   # Suzanne's, 1 500 FCFA
PLANTAIN_BUNCH = "a0f14a51-3836-513c-9ff8-6a4d2a0ca5d0"   # Kameni's, 2 500 FCFA
BEEF = "602c44c6-a7c1-5685-9956-79efb8511a05"             # Alhadji Garba's, 4 500 FCFA

FIRST_NOTE = "d8b0b1be-e6c9-5fbf-b992-02ea2691b612"       # uuid5 of "note:lab04-new-1"
SECOND_NOTE = "13d0cf3b-0e37-5bd2-bf55-8d867a158d0f"      # uuid5 of "note:lab04-new-2"
FROZEN_CREATED = "2026-10-05T09:00:00Z"                   # the test clock's first reading
SECOND_CREATED = "2026-10-05T09:01:00Z"

# ----------------------------------------------------------------------------- path templates
VENDOR = "/vendors/{vendor_id}"
ORDERS = "/vendors/{vendor_id}/orders"
ORDER = "/vendors/{vendor_id}/orders/{order_id}"
ACCEPT = "/vendors/{vendor_id}/orders/{order_id}/accept"
DISPATCH = "/vendors/{vendor_id}/orders/{order_id}/dispatch"
REJECT = "/vendors/{vendor_id}/orders/{order_id}/reject"
NOTES = "/vendors/{vendor_id}/orders/{order_id}/notes"
NOTE = "/vendors/{vendor_id}/orders/{order_id}/notes/{note_id}"
LEGACY = "/api/doOrderAction"
ACTIONS = {"accept": ACCEPT, "dispatch": DISPATCH, "reject": REJECT}


def path(template: str, **values: str) -> str:
    """The URL of *template* with its path parameters filled in."""
    return template.format(**values)


def ids(response) -> list[str]:
    """The ids of the orders (or notes) of a page, in the order received."""
    body = response.json()
    return [item["id"] for item in body.get("orders", body.get("notes", []))]


# ----------------------------------------------------------------------------- the contract
ROOT = Path(__file__).resolve().parent.parent
CONTRACT_PATH = ROOT / "data" / "vendor-api.yaml"
CONTRACT = yaml.safe_load(CONTRACT_PATH.read_text(encoding="utf-8"))
CONTRACT_URI = "urn:mboachop:vendor-api"
REGISTRY = Registry().with_resource(
    CONTRACT_URI, Resource.from_contents(CONTRACT, default_specification=DRAFT202012))
RESOURCES = {(r["method"], r["path"]): r for r in CONTRACT["resources"]}
METHOD_ORDER = ("GET", "POST", "PUT", "PATCH", "DELETE")
ALLOWED = {p: [m for m in METHOD_ORDER if (m, p) in RESOURCES] for _, p in RESOURCES}

FORMATS = FormatChecker(formats=())
UUID_TEXT = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
UTC_TIMESTAMP = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?Z")


@FORMATS.checks("uuid", raises=ValueError)
def _is_uuid(value: object) -> bool:
    """A UUID written in canonical form (lower case, hyphens): the facade normalises ids."""
    if not isinstance(value, str):
        return True
    return bool(UUID_TEXT.fullmatch(value)) and uuid.UUID(value) is not None


@FORMATS.checks("date-time", raises=ValueError)
def _is_utc_timestamp(value: object) -> bool:
    """RFC 3339, and (course rule) in UTC with the "Z" designator."""
    if not isinstance(value, str):
        return True
    return bool(UTC_TIMESTAMP.fullmatch(value)) and datetime.fromisoformat(value) is not None


@functools.cache
def validator(name: str) -> Draft202012Validator:
    """A validator for the schema *name* of the contract."""
    return Draft202012Validator({"$ref": f"{CONTRACT_URI}#/schemas/{name}"}, registry=REGISTRY,
                                format_checker=FORMATS)


def schema_errors(name: str, instance: object) -> list[str]:
    """Readable violations of the contract's schema *name* by *instance* (empty when valid)."""
    errors = sorted(validator(name).iter_errors(instance), key=lambda e: list(e.absolute_path))
    return [f"{'/'.join(map(str, e.absolute_path)) or '(body)'}: {e.message}" for e in errors]


def _json_body(response, where: str) -> object:
    assert response.headers.get("content-type", "").startswith("application/json"), \
        f"{where}: Content-Type is {response.headers.get('content-type')!r}, not JSON"
    return response.json()


def check_against_contract(response, method: str, template: str) -> None:
    """Fail unless *response* is one the contract allows for *method* on *template*."""
    code = response.status_code
    where = f"{method} {template} -> {code}"
    if code == 404 and template != LEGACY and response.content == b'{"detail":"Not Found"}':
        pytest.fail(f"{method} {template}: no route of the application matches this path yet "
                    f"(TODO M1: the resource table, manual section 3.1)", pytrace=False)
    resource = RESOURCES.get((method, template))
    if resource is None:                                  # a method the contract does not list
        assert template in ALLOWED, f"{template} is not a path of the contract"
        assert code == 405, f"{method} {template}: the contract lists only " \
                            f"{', '.join(ALLOWED[template])} for this path; expected 405, got {code}"
        assert response.headers.get("allow") == ", ".join(ALLOWED[template]), \
            f"{where}: the Allow header is {response.headers.get('allow')!r}; the path serves " \
            f"{', '.join(ALLOWED[template])!r}"
        if method != "HEAD":
            problems = schema_errors("Error", _json_body(response, where))
            assert not problems, f"{where}: the body is not {{\"detail\": ...}}: {problems}"
        return
    documented = [resource["success"], *resource["errors"]]
    assert code in documented, (f"{where}: a status code the contract does not document for "
                                f"this operation (documented: {', '.join(map(str, documented))})")
    if code == resource["success"]:
        if code == 204:
            assert response.content == b"", f"{where}: the body must be empty, got {response.content[:80]!r}"
            return
        if resource.get("location"):
            location = response.headers.get("location")
            assert location, f"{where}: a 201 must say where the new resource is (Location header)"
            assert location.startswith("/") and not location.startswith("//"), \
                f"{where}: Location must be an absolute path (/vendors/...), got {location!r}"
        schema = resource["body"]
    else:
        schema = CONTRACT["errors"][code]
    problems = schema_errors(schema, _json_body(response, where))
    assert not problems, f"{where}: the body does not match {schema}: " + "; ".join(problems[:6])


class ContractClient:
    """TestClient whose every response is checked against the contract."""

    def __init__(self, app, **kwargs) -> None:
        self.http = TestClient(app, **kwargs)

    def call(self, method: str, template: str, *, params=None, json=None, content=None,
             headers=None, **path_values: str):
        url = path(template, **path_values)
        todo = None
        try:
            response = self.http.request(method, url, params=params, json=json,
                                         content=content, headers=headers)
        except NotImplementedError as exc:      # a TODO of the starter: name it, without
            todo = str(exc)                     # forty lines of framework traceback
        if todo is not None:
            pytest.fail(f"{method} {url} reached {todo}", pytrace=False)
        check_against_contract(response, method, template)
        return response

    def get(self, template: str, **kwargs):
        return self.call("GET", template, **kwargs)

    def post(self, template: str, **kwargs):
        return self.call("POST", template, **kwargs)

    def delete(self, template: str, **kwargs):
        return self.call("DELETE", template, **kwargs)

    def legacy(self, **body) -> dict:
        """POST /api/doOrderAction with *body*; the legacy answer (always status 200)."""
        response = self.post(LEGACY, json=body)
        assert response.status_code == 200
        return response.json()


# ----------------------------------------------------------------------------- the generated document
def openapi_operations(app) -> dict[tuple[str, str], dict]:
    """(METHOD, path) -> operation object, for every operation of app.openapi()["paths"]."""
    return {(method.upper(), p): operation
            for p, item in app.openapi()["paths"].items()
            for method, operation in item.items()
            if method in ("get", "put", "post", "delete", "patch", "head", "options", "trace")}


def schema_ref(operation: dict, code: int) -> str | None:
    """The component name of the JSON body the operation documents for *code* (None if none)."""
    content = operation["responses"][str(code)].get("content", {})
    ref = content.get("application/json", {}).get("schema", {}).get("$ref", "")
    return ref.rsplit("/", 1)[-1] or None


# ----------------------------------------------------------------------------- fixtures
def make_book(**kwargs) -> OrderBook:
    """A book with the seed data, the test clock and the sequential note ids."""
    kwargs.setdefault("clock", TickingClock())
    kwargs.setdefault("new_id", sequential_ids())
    return OrderBook.from_seed(**kwargs)


def customer_order(order_id: str, created: str, status: str, items: list[dict]) -> dict:
    """A customer order shaped like a record of data/orders.json (for book.put_order)."""
    return {"id": order_id, "user_id": UNKNOWN, "created": created, "status": status,
            "items": items, "delivery": {"quarter": "Mboppi", "phone": "600100004"}}


@pytest.fixture
def book() -> OrderBook:
    return make_book()


@pytest.fixture
def app(book):
    return create_app(book)


@pytest.fixture
def api(app) -> ContractClient:
    return ContractClient(app)


def dump(body: object) -> str:
    """Compact JSON, for assertion messages."""
    return json.dumps(body, ensure_ascii=False)[:300]
