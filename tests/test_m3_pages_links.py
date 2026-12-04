"""M3 -- limit/offset, filtering by status, and the _links of every representation."""
import pytest

from tests.conftest import (ACCEPT, ARNAUD_O2, CLARISSE_O1, CLARISSE_O6, CONTRACT, DISPATCH,
                            FIRST_NOTE, KEVIN_O4, NDOLE_PALACE, NOTE, NOTES, ORDER, ORDERS, SUZANNE,
                            VENDOR, ids, openapi_operations, path)

pytestmark = pytest.mark.m3

SUZANNE_ORDERS = path(ORDERS, vendor_id=SUZANNE)


def test_the_status_filter(api):
    response = api.get(ORDERS, vendor_id=SUZANNE, params={"status": "dispatched"})
    assert ids(response) == [KEVIN_O4]
    assert response.json()["total"] == 1
    empty = api.get(ORDERS, vendor_id=SUZANNE, params={"status": "paid"}).json()
    assert (empty["orders"], empty["total"]) == ([], 0)


def test_limit_offset_and_total(api):
    response = api.get(ORDERS, vendor_id=SUZANNE, params={"limit": 2})
    assert ids(response) == [KEVIN_O4, CLARISSE_O1]
    assert response.json()["total"] == 3
    assert ids(api.get(ORDERS, vendor_id=SUZANNE, params={"limit": 2, "offset": 2})) == [CLARISSE_O6]
    assert ids(api.get(ORDERS, vendor_id=SUZANNE, params={"offset": 3})) == []


def test_page_links_say_where_the_neighbours_are(api):
    links = api.get(ORDERS, vendor_id=SUZANNE, params={"limit": 1, "offset": 1}).json()["_links"]
    assert links == {"self": {"href": f"{SUZANNE_ORDERS}?limit=1&offset=1"},
                     "vendor": {"href": path(VENDOR, vendor_id=SUZANNE)},
                     "prev": {"href": f"{SUZANNE_ORDERS}?limit=1&offset=0"},
                     "next": {"href": f"{SUZANNE_ORDERS}?limit=1&offset=2"}}
    first = api.get(ORDERS, vendor_id=SUZANNE, params={"status": "created"}).json()["_links"]
    assert first == {"self": {"href": f"{SUZANNE_ORDERS}?status=created&limit=10&offset=0"},
                     "vendor": {"href": path(VENDOR, vendor_id=SUZANNE)}}


def test_order_links_follow_the_state_machine(api):
    def actions(order: dict) -> dict:
        return {rel: link for rel, link in order["_links"].items() if rel not in ("self", "notes")}

    url = path(ORDER, vendor_id=NDOLE_PALACE, order_id=ARNAUD_O2)
    paid = api.get(ORDER, vendor_id=NDOLE_PALACE, order_id=ARNAUD_O2).json()
    assert paid["_links"]["self"] == {"href": url}
    assert paid["_links"]["notes"] == {"href": f"{url}/notes"}
    assert actions(paid) == {"accept": {"href": f"{url}/accept", "method": "POST"},
                             "reject": {"href": f"{url}/reject", "method": "POST"}}
    progress = api.post(ACCEPT, vendor_id=NDOLE_PALACE, order_id=ARNAUD_O2).json()
    assert set(actions(progress)) == {"dispatch", "reject"}
    dispatched = api.post(DISPATCH, vendor_id=NDOLE_PALACE, order_id=ARNAUD_O2).json()
    assert actions(dispatched) == {}
    created = api.get(ORDER, vendor_id=SUZANNE, order_id=CLARISSE_O1).json()
    assert set(actions(created)) == {"reject"}


def test_vendor_and_note_links(api):
    vendor = api.get(VENDOR, vendor_id=SUZANNE).json()
    assert vendor["_links"] == {"self": {"href": path(VENDOR, vendor_id=SUZANNE)},
                                "orders": {"href": SUZANNE_ORDERS}}
    note = api.post(NOTES, vendor_id=SUZANNE, order_id=CLARISSE_O1, json={"text": "Rappeler à 11 h."}).json()
    order_url = path(ORDER, vendor_id=SUZANNE, order_id=CLARISSE_O1)
    assert note["_links"] == {"self": {"href": path(NOTE, vendor_id=SUZANNE, order_id=CLARISSE_O1,
                                                    note_id=FIRST_NOTE)},
                              "order": {"href": order_url}}
    page = api.get(NOTES, vendor_id=SUZANNE, order_id=CLARISSE_O1).json()
    assert page["_links"] == {"self": {"href": f"{order_url}/notes?limit=10&offset=0"},
                              "order": {"href": order_url}}


def test_invalid_query_parameters_are_422(api):
    for params in ({"limit": 0}, {"limit": 101}, {"offset": -1}, {"status": "PAID"}):
        response = api.get(ORDERS, vendor_id=SUZANNE, params=params)
        assert response.status_code == 422, params
        assert response.json()["detail"][0]["loc"] == ["query", next(iter(params))]


def test_the_query_parameters_are_declared(app):
    operations = openapi_operations(app)
    for template, block in (("/vendors/{vendor_id}/orders", "orders"),
                            ("/vendors/{vendor_id}/orders/{order_id}/notes", "notes")):
        declared = {p["name"]: p for p in operations[("GET", template)]["parameters"]
                    if p["in"] == "query"}
        assert set(declared) == set(CONTRACT["query"][block]), template
        for name in ("limit", "offset"):
            schema = declared[name]["schema"]
            expected = CONTRACT["query"][block][name]
            assert (schema.get("minimum"), schema.get("maximum"), schema.get("default")) == \
                   (expected.get("minimum"), expected.get("maximum"), expected["default"]), (template, name)
