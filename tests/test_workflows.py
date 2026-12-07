from contextlib import closing

import pytest
from test_coordinator import form
from test_decisions import state

from harbor_helpers import create_app
from harbor_helpers.demo import polish_samples
from harbor_helpers.store import DecisionError


@pytest.mark.parametrize("decision", ["approved", "rejected"])
def test_move_to_pending_is_durable_and_updates_capacity(app, store, decision):
    store.transition(1, decision)
    client = app.test_client()
    payload = {**form(client, "pending"), "expected_status": decision}
    response = client.post("/coordinator/requests/1/transition", data=payload)
    assert response.status_code == 303
    reopened = create_app({"DATABASE": app.config["DATABASE"]}).extensions[
        "coordinator_store"
    ]
    assert reopened.receipt(1)["status"] == "pending"
    shifts, _ = reopened.dashboard("all")
    assert shifts[0]["approved"] == 0
    with closing(store.connect()) as db:
        assert tuple(
            db.execute(
                "SELECT from_status, to_status FROM request_status_history WHERE request_id=1 ORDER BY id DESC LIMIT 1"
            ).fetchone()
        ) == (decision, "pending")


def test_undo_refuses_duplicate_active_request_including_unicode(store):
    request_id = store.submit("Élodie Martin", 3)
    store.transition(request_id, "rejected")
    store.submit("éLODIE MARTIN", 3)
    before = state(store)
    with pytest.raises(DecisionError, match="already has an active request"):
        store.transition(request_id, "pending")
    assert state(store) == before


def test_stale_undo_cannot_change_newer_decision(store):
    store.transition(1, "approved")
    store.transition(1, "pending", expected_status="approved")
    store.transition(1, "rejected", expected_status="pending")
    before = state(store)
    with pytest.raises(DecisionError, match="changed since"):
        store.transition(1, "pending", expected_status="approved")
    assert state(store) == before


def test_overbooking_requires_explicit_second_step(app, store):
    store.transition(1, "approved")
    store.transition(2, "approved")
    client = app.test_client()
    path = "/coordinator/requests/3/transition"
    prompt = client.post(
        path, data={**form(client, "overbook"), "expected_status": "pending"}
    )
    assert prompt.status_code == 200
    assert b"Confirm overbooking" in prompt.data
    assert store.receipt(3)["status"] == "pending"
    assert client.post(path, data=form(client, "approved")).status_code == 409
    assert (
        client.post(
            path,
            data={
                **form(client, "overbook"),
                "capacity_override": "yes",
                "expected_status": "pending",
            },
        ).status_code
        == 303
    )
    assert store.dashboard("all")[0][0]["approved"] == 3


def test_sample_seed_is_realistic_and_preserves_existing_decisions(tmp_path):
    app = create_app({"DATABASE": tmp_path / "samples.sqlite3", "TESTING": True})
    runner = app.test_cli_runner()
    assert runner.invoke(args=["init-demo"]).exit_code == 0
    store = app.extensions["coordinator_store"]
    shifts, requests = store.dashboard("all")
    assert [row["status"] for row in requests] == [
        "approved",
        "approved",
        "pending",
        "approved",
        "rejected",
    ]
    assert [(shift["approved"], shift["pending"]) for shift in shifts] == [
        (2, 1),
        (1, 0),
        (0, 0),
    ]
    before = state(store)
    assert runner.invoke(args=["init-demo"]).exit_code == 0
    polish_samples(store)
    polish_samples(store)
    assert state(store) == before
    response = app.test_client().get("/coordinator/?status=all")
    for label in [b"All (5)", b"Pending review (1)", b"Confirmed (3)", b"Declined (1)"]:
        assert label in response.data
