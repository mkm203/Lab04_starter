"""M2 -- the error answers: 404, 405 with Allow, 409, 422, always {"detail": ...}."""
import pytest

from tests.conftest import (ACCEPT, ARNAUD_O2, CLARISSE_O1, DISPATCH, FIRST_NOTE, KAMENI,
                            KEVIN_O4, LEGACY, NDOLE_PALACE, NOTE, NOTES, ORDER, ORDERS, REJECT,
                            SUZANNE, UNKNOWN, VENDOR)

pytestmark = pytest.mark.m2


def test_unknown_vendor_order_and_note_are_404(api):
    response = api.get(VENDOR, vendor_id=UNKNOWN)
    assert response.status_code == 404
    assert response.json() == {"detail": f"Vendor with id {UNKNOWN} not found"}
    response = api.get(ORDER, vendor_id=SUZANNE, order_id=UNKNOWN)
    assert response.json() == {"detail": f"Order with id {UNKNOWN} not found"}
    response = api.get(NOTE, vendor_id=SUZANNE, order_id=CLARISSE_O1, note_id=UNKNOWN)
    assert (response.status_code, response.json()) == \
           (404, {"detail": f"Note with id {UNKNOWN} not found"})


def test_another_vendors_order_or_note_is_404_like_an_unknown_one(api):
    response = api.get(ORDER, vendor_id=SUZANNE, order_id=ARNAUD_O2)       # Ndolè Palace's
    assert (response.status_code, response.json()) == \
           (404, {"detail": f"Order with id {ARNAUD_O2} not found"})
    api.post(NOTES, vendor_id=SUZANNE, order_id=CLARISSE_O1, json={"text": "Sans piment, rappelé."})
    response = api.get(NOTE, vendor_id=KAMENI, order_id=CLARISSE_O1, note_id=FIRST_NOTE)
    assert (response.status_code, response.json()) == \
           (404, {"detail": f"Note with id {FIRST_NOTE} not found"})


def test_illegal_transitions_are_409_and_change_nothing(api):
    response = api.post(ACCEPT, vendor_id=SUZANNE, order_id=CLARISSE_O1)    # created: not paid
    assert response.status_code == 409
    assert response.json() == {"detail": "Cannot accept an order in status created (allowed from: paid)"}
    response = api.post(DISPATCH, vendor_id=NDOLE_PALACE, order_id=ARNAUD_O2)   # paid
    assert response.json() == {"detail": "Cannot dispatch an order in status paid (allowed from: progress)"}
    response = api.post(REJECT, vendor_id=SUZANNE, order_id=KEVIN_O4, json={"reason": "Trop tard."})
    assert (response.status_code, response.json()) == (409, {
        "detail": "Cannot reject an order in status dispatched (allowed from: created, paid, progress)"})
    assert api.get(ORDER, vendor_id=SUZANNE, order_id=CLARISSE_O1).json()["status"] == "created"
    assert api.get(ORDER, vendor_id=NDOLE_PALACE, order_id=ARNAUD_O2).json()["status"] == "paid"


def test_405_lists_every_method_the_path_serves(api):
    calls = [("PUT", NOTE, "GET, DELETE"), ("PATCH", NOTE, "GET, DELETE"),
             ("DELETE", NOTES, "GET, POST"), ("GET", ACCEPT, "POST"),
             ("DELETE", ORDER, "GET"), ("POST", ORDERS, "GET"), ("GET", LEGACY, "POST")]
    for method, template, allow in calls:
        response = api.call(method, template, vendor_id=SUZANNE, order_id=CLARISSE_O1,
                            note_id=FIRST_NOTE)
        assert response.status_code == 405, (method, template)
        assert response.headers["allow"] == allow, (method, template)
        assert response.json() == {"detail": "Method Not Allowed"}


def test_malformed_ids_are_422_before_any_lookup(api):
    for template, values, name in [
            (VENDOR, {"vendor_id": "maman-suzanne"}, "vendor_id"),
            (ORDER, {"vendor_id": SUZANNE, "order_id": "a81e1a66"}, "order_id"),
            (NOTE, {"vendor_id": SUZANNE, "order_id": CLARISSE_O1, "note_id": "12"}, "note_id")]:
        response = api.get(template, **values)
        assert response.status_code == 422, template
        error = response.json()["detail"][0]
        assert (error["loc"], error["type"]) == (["path", name], "uuid_parsing")


def test_invalid_note_bodies_are_422_and_store_nothing(api):
    cases = [({"text": None}, ["body", "text"], "string_type"),
             ({}, ["body", "text"], "missing"),
             ({"text": ""}, ["body", "text"], "string_too_short"),
             ({"text": "x" * 141}, ["body", "text"], "string_too_long"),
             ({"text": 140}, ["body", "text"], "string_type"),
             (["Plus de ndolè"], ["body"], "model_attributes_type")]
    for body, loc, kind in cases:
        response = api.post(NOTES, vendor_id=SUZANNE, order_id=CLARISSE_O1, json=body)
        assert response.status_code == 422, body
        assert response.json() == {"detail": [{"loc": loc, "msg": response.json()["detail"][0]["msg"],
                                               "type": kind}]}, body
    assert api.get(NOTES, vendor_id=SUZANNE, order_id=CLARISSE_O1).json()["notes"] == []


def test_a_reject_without_a_valid_reason_is_422(api):
    for body, kind in [({}, "missing"), ({"reason": None}, "string_type"),
                       ({"reason": "r" * 141}, "string_too_long")]:
        response = api.post(REJECT, vendor_id=NDOLE_PALACE, order_id=ARNAUD_O2, json=body)
        assert response.status_code == 422, body
        assert [(e["loc"], e["type"]) for e in response.json()["detail"]] == [(["body", "reason"], kind)]
    assert api.get(ORDER, vendor_id=NDOLE_PALACE, order_id=ARNAUD_O2).json()["status"] == "paid"
