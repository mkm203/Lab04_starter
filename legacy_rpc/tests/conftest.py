"""Fixtures of the legacy desk's tests: a fresh book (test clock, sequential note ids) and the
legacy application on its own, called in-process through TestClient."""
import pytest
from fastapi.testclient import TestClient

from legacy_rpc.app import create_app
from orderbook.clock import TickingClock, sequential_ids
from orderbook.store import OrderBook

SUZANNE = "7c737e75-653f-5210-b357-ab642d777bf6"
KAMENI = "56083e36-597c-57f3-a306-be1551638285"
NDOLE_PALACE = "5105fb95-fd81-5b5e-8058-dc56fc1d7546"
GARBA = "5fa92685-61b5-5403-841a-1e0c6fc8bba2"
CLARISSE_O1 = "a81e1a66-05c9-5a46-902c-5bfc40cc2806"
ARNAUD_O2 = "92907a75-96a5-5f0a-9a87-584017c3f93d"
FADIMATOU_O3 = "5a21a138-63f7-53c4-bdad-49047e8cc742"
KEVIN_O4 = "21dda6b1-1d2f-5a7b-86f7-4ada790da37b"
CLARISSE_O6 = "9842b2bb-b408-52b8-8367-fccd81f68ad3"
FIRST_NOTE = "d8b0b1be-e6c9-5fbf-b992-02ea2691b612"
SECOND_NOTE = "13d0cf3b-0e37-5bd2-bf55-8d867a158d0f"


@pytest.fixture
def book() -> OrderBook:
    return OrderBook.from_seed(clock=TickingClock(), new_id=sequential_ids())


@pytest.fixture
def desk(book):
    """call(**body) -> the legacy answer; asserts the status is 200, as it always is."""
    client = TestClient(create_app(book))

    def call(body=None, **fields):
        response = client.post("/api/doOrderAction", json=fields if body is None else body)
        assert response.status_code == 200
        return response.json()

    call.client = client
    return call
