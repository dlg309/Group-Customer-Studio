import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from threading import Barrier

import pytest

from harbor_helpers import create_app
from harbor_helpers.store import DecisionError


def state(store):
    with closing(store.connect()) as db:
        return [
            [tuple(row) for row in db.execute(query)]
            for query in (
                "SELECT id, status FROM volunteer_requests ORDER BY id",
                "SELECT request_id, from_status, to_status FROM request_status_history ORDER BY id",
            )
        ]


@pytest.mark.parametrize("target", ["approved", "rejected"])
def test_decision_and_history_survive_reopen(app, store, target):
    store.transition(1, target)
    records, history = state(store)
    assert records == [(1, target), (2, "pending"), (3, "pending"), (4, "pending")]
    assert history == [(i, None, "pending") for i in range(1, 5)] + [
        (1, "pending", target)
    ]
    reopened = create_app({"DATABASE": app.config["DATABASE"]})
    result = reopened.test_cli_runner().invoke(args=["init-demo"])
    assert result.exit_code == 0 and "preserved" in result.output
    fresh_store = reopened.extensions["coordinator_store"]
    assert state(fresh_store) == [records, history]
    shifts, queue = fresh_store.dashboard(target)
    assert (shifts[0]["approved"], shifts[0]["pending"]) == (
        int(target == "approved"),
        2,
    )
    assert [row["id"] for row in queue] == [1]


@pytest.mark.parametrize("first", ["approved", "rejected"])
@pytest.mark.parametrize("second", ["approved", "rejected", "pending"])
def test_terminal_decision_preserves_all_rows(store, first, second):
    store.transition(1, first)
    before = state(store)
    with pytest.raises(DecisionError):
        store.transition(1, second)
    assert state(store) == before


def test_history_failure_rolls_back_decision(store):
    with closing(store.connect()) as db, db:
        db.execute("""CREATE TRIGGER fail_history BEFORE INSERT ON request_status_history
                   BEGIN SELECT RAISE(ABORT, 'history unavailable'); END""")
    before = state(store)
    with pytest.raises(sqlite3.IntegrityError, match="history unavailable"):
        store.transition(1, "approved")
    assert state(store) == before


def test_last_spot_race(store):
    store.transition(1, "approved")
    gate = Barrier(2)

    def decide(request_id):
        gate.wait(timeout=10)
        try:
            store.transition(request_id, "approved")
        except DecisionError as exc:
            assert exc.http_status == 409 and "full" in str(exc)
            return "pending"
        return "approved"

    with ThreadPoolExecutor(max_workers=2) as workers:
        outcomes = list(workers.map(decide, (2, 3)))
    assert sorted(outcomes) == ["approved", "pending"]
    records, history = state(store)
    assert records[1:3] == list(zip((2, 3), outcomes))
    assert [change for change in history if change[1]] == [
        (1, "pending", "approved"),
        (2 + outcomes.index("approved"), "pending", "approved"),
    ]
    shifts, _ = store.dashboard("all")
    assert (
        shifts[0]["maximum_capacity"],
        shifts[0]["approved"],
        shifts[0]["pending"],
    ) == (2, 2, 1)
