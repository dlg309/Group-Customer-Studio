from contextlib import closing
from itertools import pairwise

import pytest
from test_coordinator import form

from harbor_helpers import create_app
from harbor_helpers.presentation import SHIFT_DETAILS


@pytest.mark.parametrize(
    ("status", "explanation", "current_step"),
    [
        ("pending", "No place is reserved", "Pending review"),
        ("approved", "A place is reserved for you", "Confirmed"),
        ("rejected", "No place is currently reserved", "Declined"),
    ],
)
def test_receipt_shows_saved_request_and_outcome(
    app, store, status, explanation, current_step
):
    request_id = store.submit("Osprey", 3)
    if status != "pending":
        store.transition(request_id, status)

    response = app.test_client().get(f"/shifts/requests/{request_id}")
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert f"<h1>Request #{request_id}</h1>" in html
    assert "<dt>Volunteer label</dt><dd>Osprey</dd>" in html
    assert "<dt>Selected shift</dt><dd>Supply sorting</dd>" in html
    assert "Sun, Dec 13 · 1:00 PM – 4:00 PM Eastern time" in html
    assert "<dt>Location</dt><dd>Harbor Donation Center</dd>" in html
    assert f'class="status {status}">{current_step}</strong>' in html
    assert explanation in html
    assert "Print / Save as PDF" in html
    assert html.count('aria-current="step"') == 1
    assert f"{current_step} · Current" in html
    assert ("Confirmed or Declined." in html) == (status == "pending")
    assert html.count("<time ") == (1 if status == "pending" else 2)


def test_receipt_history_matches_stored_events_after_reopen(app, store):
    store.transition(1, "approved")
    store.transition(2, "rejected")
    with closing(store.connect()) as db, db:
        # Distinct clock values let us check both isolation and insertion order.
        db.executemany(
            "UPDATE request_status_history SET changed_at = ? WHERE request_id = ? AND to_status = ?",
            [
                ("2026-12-06 15:23:04", 1, "pending"),
                ("2026-12-06 14:07:00", 1, "approved"),
                ("2026-12-06 18:00:00", 2, "rejected"),
            ],
        )

    path = "/shifts/requests/1"
    original = app.test_client().get(path)
    reopened = create_app({"DATABASE": app.config["DATABASE"], "TESTING": True})
    client = reopened.test_client()
    receipt = client.get(path)
    assert original.status_code == receipt.status_code == 200
    assert original.data == receipt.data
    html = receipt.get_data(as_text=True)
    assert html.index("Request submitted · Pending review") < html.index(
        "Pending review → Confirmed"
    )
    submitted_time = 'datetime="2026-12-06T15:23:04Z">2026-12-06 15:23:04 UTC'
    decided_time = 'datetime="2026-12-06T14:07:00Z">2026-12-06 14:07:00 UTC'
    assert html.index(submitted_time) < html.index(decided_time)
    assert "2026-12-06 18:00:00" not in html
    dashboard = client.get("/coordinator/?status=approved").get_data(as_text=True)
    assert "Finch" in dashboard and 'datetime="2026-12-06T14:07:00Z"' in dashboard


@pytest.mark.parametrize("first_outcome", ["approved", "rejected"])
def test_receipt_tracks_repeated_reopening_and_decisions(app, store, first_outcome):
    client = app.test_client()
    other_outcome = "rejected" if first_outcome == "approved" else "approved"
    outcomes = {
        "approved": ("Confirmed", b"A place is reserved for you on this shift"),
        "rejected": ("Declined", b"No place is currently reserved"),
        "pending": ("Pending review", b"awaiting another decision"),
    }
    states = [
        "pending",
        first_outcome,
        "pending",
        other_outcome,
        "pending",
        first_outcome,
    ]
    events = ["Request submitted · Pending review"]
    for previous, target in pairwise(states):
        payload = {**form(client, target), "expected_status": previous}
        response = client.post("/coordinator/requests/1/transition", data=payload)
        assert response.status_code == 303
        caption, explanation = outcomes[target]
        receipt = client.get("/shifts/requests/1")
        assert receipt.data.count(b'aria-current="step"') == 1
        assert f"{caption} · Current".encode() in receipt.data
        assert explanation in receipt.data
        assert store.dashboard("all")[0][0]["approved"] == (target == "approved")
        event = f"{outcomes[previous][0]} → {caption}"
        if target == "pending":
            assert b"Request reopened." in receipt.data
            assert b"No place is currently reserved" in receipt.data
            event = f"Request reopened · {event}"
        else:
            assert b"Decision recorded." in receipt.data
            assert b"awaiting another decision" not in receipt.data
        events.append(event)
        assert receipt.data.count(b"<time ") == len(events)

    stale = {**form(client, "pending"), "expected_status": other_outcome}
    assert (
        client.post("/coordinator/requests/1/transition", data=stale).status_code == 409
    )
    with closing(store.connect()) as db, db:
        history_ids = db.execute(
            "SELECT id FROM request_status_history WHERE request_id = 1 ORDER BY id"
        ).fetchall()
        assert len(history_ids) == len(events)
        timestamps = [f"2026-12-08 12:00:0{index}" for index in range(len(events))]
        db.executemany(
            "UPDATE request_status_history SET changed_at = ? WHERE id = ?",
            [(stamp, row["id"]) for stamp, row in zip(timestamps, history_ids)],
        )

    restarted = create_app({"DATABASE": app.config["DATABASE"], "TESTING": True})
    fresh_client = restarted.test_client()
    path = "/shifts/requests/1"
    receipt = fresh_client.get(path)
    assert receipt.status_code == 200
    assert receipt.data == client.get(path).data
    html = receipt.get_data(as_text=True)
    position = 0
    for event, timestamp in zip(events, timestamps):
        position = html.index(event, position)
        position = html.index(
            f'{timestamp.replace(" ", "T")}Z">{timestamp} UTC', position
        )
    dashboard = fresh_client.get(f"/coordinator/?status={first_outcome}")
    assert b"Finch" in dashboard.data
    assert f'{timestamps[-1].replace(" ", "T")}Z"'.encode() in dashboard.data


def test_new_request_after_decline_is_not_a_reopening(app, store):
    old_id = store.submit("Osprey", 3)
    store.transition(old_id, "rejected")
    new_id = store.submit("Osprey", 3)
    client = app.test_client()
    assert old_id != new_id
    new_receipt = client.get(f"/shifts/requests/{new_id}")
    assert "Request submitted · Pending review" in new_receipt.get_data(as_text=True)
    assert b"reopened" not in new_receipt.data
    assert new_receipt.data.count(b"<time ") == 1
    assert b"Declined" in client.get(f"/shifts/requests/{old_id}").data


def test_receipt_without_events_does_not_invent_history(app, store):
    with closing(store.connect()) as db, db:
        db.execute("DELETE FROM request_status_history WHERE request_id = 1")

    receipt = app.test_client().get("/shifts/requests/1")
    assert receipt.status_code == 200
    assert b"No status events are recorded" in receipt.data
    assert b"reopened" not in receipt.data
    assert b"<time " not in receipt.data


@pytest.mark.parametrize("metadata", [{}, {"location": "Existing location"}])
def test_receipt_preserves_available_fields_when_schedule_is_missing(
    app, monkeypatch, metadata
):
    monkeypatch.setitem(SHIFT_DETAILS, "Pantry packing", metadata)
    html = app.test_client().get("/shifts/requests/1").get_data(as_text=True)
    assert "<dt>Selected shift</dt><dd>Pantry packing</dd>" in html
    assert "Schedule details unavailable." in html
    assert ("<dd>Existing location</dd>" in html) == bool(metadata)


@pytest.mark.parametrize("request_id", ["999", "-1", "unknown", "9223372036854775808"])
def test_invalid_receipt_link_returns_helpful_404(app, request_id):
    response = app.test_client().get(f"/shifts/requests/{request_id}")
    assert response.status_code == 404
    assert b"<h1>Request not found</h1>" in response.data
    assert b'href="/shifts/">Back to request a shift</a>' in response.data
