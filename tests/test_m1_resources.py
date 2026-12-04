"""M1 -- resource URLs and methods: the ten operations, 201 with Location, 204, one book."""
import pytest

from tests.conftest import (ACCEPT, ARNAUD_O2, CLARISSE_O1, DISPATCH, FADIMATOU_O3, FIRST_NOTE,
                            FROZEN_CREATED, KAMENI, KAMENI_NEWEST_FIRST, NDOLE_PALACE, NDOLE_PLANTAIN,
                            NOTE, NOTES, ORDER, ORDERS, PLANTAIN_BUNCH, REJECT, RESOURCES,
                            SUZANNE, SUZANNE_NEWEST_FIRST, VENDOR, ids, openapi_operations, path,
                            schema_ref)

pytestmark = pytest.mark.m1


def test_a_vendor_is_a_resource(api):
    response = api.get(VENDOR, vendor_id=SUZANNE)
    assert response.status_code == 200
    vendor = response.json()
    assert (vendor["id"], vendor["name"], vendor["market"]) == \
           (SUZANNE, "Chez Maman Suzanne", "Marché de Mboppi")


def test_a_vendor_lists_its_own_orders_newest_first(api):
    response = api.get(ORDERS, vendor_id=SUZANNE)
    assert response.status_code == 200
    assert ids(response) == SUZANNE_NEWEST_FIRST
    assert response.json()["total"] == 3
    clarisse = response.json()["orders"][1]
    assert clarisse["items"] == [{"product_id": NDOLE_PLANTAIN, "name": "Ndolè plantain",
                                  "quantity": 2, "price_fcfa": 1500, "note": "sans piment"}]
    assert clarisse["total_fcfa"] == 3000
    assert ids(api.get(ORDERS, vendor_id=KAMENI)) == KAMENI_NEWEST_FIRST


def test_each_vendor_sees_only_its_lines_of_a_shared_order(api):
    kameni = api.get(ORDER, vendor_id=KAMENI, order_id=CLARISSE_O1).json()
    assert kameni["items"] == [{"product_id": PLANTAIN_BUNCH, "name": "Régime de plantain",
                                "quantity": 1, "price_fcfa": 2500}]
    assert (kameni["status"], kameni["total_fcfa"]) == ("created", 2500)
    suzanne = api.get(ORDER, vendor_id=SUZANNE, order_id=CLARISSE_O1).json()
    assert [line["name"] for line in suzanne["items"]] == ["Ndolè plantain"]


def test_the_three_actions_move_the_order(api):
    accepted = api.post(ACCEPT, vendor_id=NDOLE_PALACE, order_id=ARNAUD_O2)
    assert accepted.status_code == 200
    assert accepted.json()["status"] == "progress"
    dispatched = api.post(DISPATCH, vendor_id=NDOLE_PALACE, order_id=ARNAUD_O2)
    assert dispatched.status_code == 200
    assert dispatched.json()["status"] == "dispatched"
    rejected = api.post(REJECT, vendor_id=KAMENI, order_id=CLARISSE_O1,
                        json={"reason": "Plus de régimes mûrs avant jeudi."})
    assert rejected.status_code == 200
    assert (rejected.json()["status"], rejected.json()["reject_reason"]) == \
           ("cancelled", "Plus de régimes mûrs avant jeudi.")
    assert api.get(ORDER, vendor_id=SUZANNE, order_id=CLARISSE_O1).json()["status"] == "cancelled"


def test_a_new_note_answers_201_and_its_location(api):
    response = api.post(NOTES, vendor_id=SUZANNE, order_id=CLARISSE_O1,
                        json={"text": "Plus de ndolè avant 11 h."})
    assert response.status_code == 201
    expected = path(NOTE, vendor_id=SUZANNE, order_id=CLARISSE_O1, note_id=FIRST_NOTE)
    assert response.headers["location"] == expected
    note = response.json()
    assert (note["id"], note["created"], note["text"]) == \
           (FIRST_NOTE, FROZEN_CREATED, "Plus de ndolè avant 11 h.")
    followed = api.get(NOTE, vendor_id=SUZANNE, order_id=CLARISSE_O1, note_id=FIRST_NOTE)
    assert followed.status_code == 200
    assert followed.json() == note


def test_deleting_a_note_answers_204_with_an_empty_body(api):
    api.post(NOTES, vendor_id=KAMENI, order_id=FADIMATOU_O3, json={"text": "Piment de Penja épuisé."})
    response = api.delete(NOTE, vendor_id=KAMENI, order_id=FADIMATOU_O3, note_id=FIRST_NOTE)
    assert response.status_code == 204
    assert response.content == b""
    assert api.get(NOTES, vendor_id=KAMENI, order_id=FADIMATOU_O3).json()["notes"] == []


def test_both_apis_share_one_order_book(api):
    added = api.legacy(action="addNote", vendor_id=SUZANNE, order_id=CLARISSE_O1, text="Cliente rappelée.")
    assert added == {"ok": True, "note_id": FIRST_NOTE}
    assert ids(api.get(NOTES, vendor_id=SUZANNE, order_id=CLARISSE_O1)) == [FIRST_NOTE]
    api.post(ACCEPT, vendor_id=NDOLE_PALACE, order_id=ARNAUD_O2)
    seen = api.legacy(action="getOrder", vendor_id=NDOLE_PALACE, order_id=ARNAUD_O2)
    assert seen["order"]["status"] == "progress"
    api.legacy(action="dispatchOrder", vendor_id=NDOLE_PALACE, order_id=ARNAUD_O2)
    assert api.get(ORDER, vendor_id=NDOLE_PALACE, order_id=ARNAUD_O2).json()["status"] == "dispatched"


def test_the_application_serves_exactly_the_resource_table(app):
    operations = openapi_operations(app)
    assert set(operations) == set(RESOURCES), \
        f"missing: {sorted(set(RESOURCES) - set(operations))}; extra: {sorted(set(operations) - set(RESOURCES))}"
    for key, resource in sorted(RESOURCES.items()):
        documented = {str(resource["success"]), *map(str, resource["errors"])}
        assert set(operations[key]["responses"]) == documented, key
        if resource["body"] and key[1] != "/api/doOrderAction":
            assert schema_ref(operations[key], resource["success"]) == resource["body"], \
                f"{key}: response_model={resource['body']} expected"
    assert operations[("POST", "/api/doOrderAction")].get("deprecated") is True
