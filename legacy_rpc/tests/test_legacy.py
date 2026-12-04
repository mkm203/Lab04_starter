"""The legacy desk works, at level 0: every action, every failure, always status 200."""
import json
import subprocess
import sys
from pathlib import Path

from legacy_rpc.replay import load_log, main
from legacy_rpc.tests.conftest import (ARNAUD_O2, CLARISSE_O1, CLARISSE_O6, FADIMATOU_O3,
                                       FIRST_NOTE, GARBA, KAMENI, KEVIN_O4, NDOLE_PALACE,
                                       SECOND_NOTE, SUZANNE)
from orderbook.errors import IllegalTransition
from orderbook.states import next_status

ROOT = Path(__file__).resolve().parents[2]


def test_reads(desk):
    assert desk(action="getVendor", vendor_id=SUZANNE) == {
        "ok": True, "vendor": {"id": SUZANNE, "name": "Chez Maman Suzanne", "market": "Marché de Mboppi"}}
    orders = desk(action="listOrders", vendor_id=SUZANNE)["orders"]
    assert [o["id"] for o in orders] == [KEVIN_O4, CLARISSE_O1, CLARISSE_O6]
    assert [o["id"] for o in desk(action="listOrders", vendor_id=KAMENI, status="progress")["orders"]] \
        == [FADIMATOU_O3]
    assert desk(action="listOrders", vendor_id=GARBA) == {"ok": True, "orders": []}
    order = desk(action="getOrder", vendor_id=KAMENI, order_id=CLARISSE_O1)["order"]
    assert order["items"] == [{"product_id": "a0f14a51-3836-513c-9ff8-6a4d2a0ca5d0",
                               "name": "Régime de plantain", "quantity": 1, "price_fcfa": 2500}]
    assert (order["total_fcfa"], order["notes"]) == (2500, [])


def test_actions_and_notes(desk):
    assert desk(action="acceptOrder", vendor_id=NDOLE_PALACE, order_id=ARNAUD_O2)["order"]["status"] == "progress"
    assert desk(action="dispatchOrder", vendor_id=NDOLE_PALACE, order_id=ARNAUD_O2)["order"]["status"] == "dispatched"
    rejected = desk(action="rejectOrder", vendor_id=SUZANNE, order_id=CLARISSE_O1, reason="Plus de ndolè.")
    assert (rejected["order"]["status"], rejected["order"]["reject_reason"]) == ("cancelled", "Plus de ndolè.")
    assert desk(action="addNote", vendor_id=KAMENI, order_id=FADIMATOU_O3, text="Piment épuisé.") == \
        {"ok": True, "note_id": FIRST_NOTE}
    assert desk(action="addNote", vendor_id=KAMENI, order_id=FADIMATOU_O3, text="Remplacé.") == \
        {"ok": True, "note_id": SECOND_NOTE}
    notes = desk(action="listNotes", vendor_id=KAMENI, order_id=FADIMATOU_O3)["notes"]
    assert [(n["id"], n["created"]) for n in notes] == \
        [(SECOND_NOTE, "2026-10-05T09:01:00Z"), (FIRST_NOTE, "2026-10-05T09:00:00Z")]
    assert desk(action="deleteNote", vendor_id=KAMENI, order_id=FADIMATOU_O3, note_id=FIRST_NOTE) == {"ok": True}
    assert len(desk(action="getOrder", vendor_id=KAMENI, order_id=FADIMATOU_O3)["order"]["notes"]) == 1


def test_every_failure_is_200_with_one_of_seven_texts(desk, book, monkeypatch):
    cases = [
        ([1, 2], "bad request"),
        ({"vendor_id": SUZANNE}, "unknown action"),
        ({"action": "markReady", "vendor_id": KAMENI, "order_id": FADIMATOU_O3}, "unknown action"),
        ({"action": ["getOrder"]}, "unknown action"),
        ({"action": "getOrder", "vendor_id": SUZANNE}, "missing parameter"),
        ({"action": "rejectOrder", "vendor_id": KAMENI, "order_id": CLARISSE_O1}, "missing parameter"),
        ({"action": "getVendor", "vendor_id": "00000000-0000-4000-8000-000000000000"}, "not found"),
        ({"action": "getOrder", "vendor_id": SUZANNE, "order_id": ARNAUD_O2}, "not found"),
        ({"action": "getOrder", "vendor_id": SUZANNE.upper(), "order_id": CLARISSE_O1}, "not found"),
        ({"action": "acceptOrder", "vendor_id": SUZANNE, "order_id": CLARISSE_O1}, "invalid state"),
        ({"action": "addNote", "vendor_id": SUZANNE, "order_id": CLARISSE_O1, "text": "x" * 141}, "invalid text"),
        ({"action": "addNote", "vendor_id": SUZANNE, "order_id": CLARISSE_O1, "text": 42}, "invalid text"),
    ]
    for body, error in cases:
        assert desk(body) == {"ok": False, "error": error}, body
    response = desk.client.post("/api/doOrderAction", content=b"{not json",
                                headers={"content-type": "application/json"})
    assert (response.status_code, response.json()) == (200, {"ok": False, "error": "bad request"})

    def broken(*args, **kwargs):
        raise RuntimeError("disk full")
    monkeypatch.setattr(book, "orders", broken)
    assert desk(action="listOrders", vendor_id=SUZANNE) == {"ok": False, "error": "internal error"}


def test_a_typo_in_the_status_filter_silently_matches_nothing(desk):
    assert desk(action="listOrders", vendor_id=NDOLE_PALACE, status="PAID") == {"ok": True, "orders": []}


def test_a_refused_note_consumes_no_id_and_no_time(desk):
    assert desk(action="addNote", vendor_id=SUZANNE, order_id=CLARISSE_O1, text="")["ok"] is False
    assert desk(action="addNote", vendor_id=SUZANNE, order_id=CLARISSE_O1, text="ok")["note_id"] == FIRST_NOTE


def test_the_state_machine_of_the_vendors():
    legal = {("paid", "accept"): "progress", ("progress", "dispatch"): "dispatched",
             ("created", "reject"): "cancelled", ("paid", "reject"): "cancelled",
             ("progress", "reject"): "cancelled"}
    for status in ("created", "paid", "progress", "dispatched", "delivered", "cancelled"):
        for action in ("accept", "dispatch", "reject"):
            if (status, action) in legal:
                assert next_status(status, action) == legal[(status, action)]
            else:
                try:
                    next_status(status, action)
                except IllegalTransition:
                    continue
                raise AssertionError(f"{action} from {status} must be illegal")


def test_the_replay_prints_every_exchange(capsys):
    assert main([]) == 0
    out = capsys.readouterr().out.splitlines()
    assert len(out) == 30                                   # ten entries, three lines each
    assert out[0] == "09:02:14  Chez Maman Suzanne"
    assert out[2] == '  received  200 {"ok": true, "orders": []}'
    assert out[14] == f'  received  200 {{"ok": true, "note_id": "{FIRST_NOTE}"}}'
    assert sum(line.startswith("  received  200 {\"ok\": false") for line in out) == 6


def test_the_replay_refuses_a_bad_log_without_a_traceback(tmp_path):
    bad = {"missing.json": None, "text.json": "not json", "object.json": '{"at": 1}',
           "entry.json": '[{"at": "2026-10-05T09:00:00Z"}]',
           "time.json": '[{"at": "2026-10-05 09:00", "body": {}}]'}
    for name, content in bad.items():
        log = tmp_path / name
        if content is not None:
            log.write_text(content, encoding="utf-8")
        proc = subprocess.run([sys.executable, "-m", "legacy_rpc.replay", str(log)], cwd=ROOT,
                              capture_output=True, text=True)
        assert proc.returncode == 2, name
        assert proc.stderr.startswith("error: ") and "Traceback" not in proc.stderr, proc.stderr
    assert len(load_log(ROOT / "data" / "tablet_log.json")) == 10
    assert json.loads((ROOT / "data" / "tablet_log.json").read_text(encoding="utf-8"))[0]["body"]["status"] == "PAID"
