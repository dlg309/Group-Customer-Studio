from contextlib import closing

import pytest

from harbor_helpers import create_app


@pytest.mark.parametrize(
    ("status", "explanation", "current_step"),
    [
        ("pending", "No place is reserved", "Pending review"),
        ("approved", "You have a place", "Confirmed"),
        ("rejected", "No place was reserved", "Declined"),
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
    assert f'class="status {status}">{current_step}</strong>' in html
    assert explanation in html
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


def test_receipt_without_events_does_not_invent_history(app, store):
    with closing(store.connect()) as db, db:
        db.execute("DELETE FROM request_status_history WHERE request_id = 1")

    receipt = app.test_client().get("/shifts/requests/1")
    assert receipt.status_code == 200
    assert b"No status events are recorded" in receipt.data
    assert b"<time " not in receipt.data


@pytest.mark.parametrize("request_id", ["999", "-1", "unknown", "9223372036854775808"])
def test_invalid_receipt_link_returns_helpful_404(app, request_id):
    response = app.test_client().get(f"/shifts/requests/{request_id}")
    assert response.status_code == 404
    assert b"<h1>Request not found</h1>" in response.data
    assert b'href="/shifts/">Back to request a shift</a>' in response.data
