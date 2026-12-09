from contextlib import closing

import pytest
from test_coordinator import form


def submit(client, label, shift_id=1, **extra):
    client.get("/shifts/")
    with client.session_transaction() as session:
        csrf = session["csrf"]
    return client.post(
        "/shifts/",
        data={"volunteer_label": label, "shift_id": shift_id, "csrf": csrf, **extra},
    )


@pytest.mark.parametrize(
    ("label", "shift_id"), [("", 1), ("   ", 1), ("a" * 41, 1), ("Lark", 999)]
)
def test_invalid_intake_creates_no_request_or_history(app, store, label, shift_id):
    response = submit(app.test_client(), label, shift_id)
    assert response.status_code == 400
    assert b'id="intake-error"' in response.data
    assert b"View request status" not in response.data
    if shift_id == 999:
        assert b"Choose a shift from the list." in response.data
        assert response.data.count(b'aria-invalid="true"') == 3
    else:
        assert b'aria-describedby="intake-error"' in response.data
    with closing(store.connect()) as db:
        assert db.execute("SELECT count(*) FROM volunteer_requests").fetchone()[0] == 4
        assert (
            db.execute("SELECT count(*) FROM request_status_history").fetchone()[0] == 4
        )


@pytest.mark.parametrize("length", [1, 40])
def test_intake_accepts_label_boundaries(app, store, length):
    label = "a" * length
    response = submit(app.test_client(), label)
    assert response.status_code == 303
    request_id = store.dashboard("all")[1][-1]["id"]
    assert store.receipt(request_id)["volunteer_label"] == label


def test_submission_notice_links_only_to_the_request_just_saved(app, store):
    client = app.test_client()
    for label, shift_id, shift in [
        ("Lark", 2, "Garden crew"),
        ("Wren", 3, "Supply sorting"),
    ]:
        response = submit(client, label, shift_id)
        assert response.status_code == 303
        assert response.location == "/shifts/"
        request_id = next(
            row["id"]
            for row in store.dashboard("all")[1]
            if row["volunteer_label"] == label
        )
        intake = client.get(response.location).get_data(as_text=True)
        path = f"/shifts/requests/{request_id}"
        assert f"Request #{request_id} submitted for {shift}." in intake
        assert intake.count("View request status") == 1
        assert f'href="{path}">View request status</a>' in intake
        assert b"View request status" not in client.get(response.location).data

        receipt = client.get(path)
        assert receipt.status_code == 200
        assert f"<h1>Request #{request_id}</h1>".encode() in receipt.data
        assert f"<dd>{label}</dd>".encode() in receipt.data
        assert f"<dd>{shift}</dd>".encode() in receipt.data
        assert b"awaiting a coordinator decision" in receipt.data


def test_coordinator_notice_remains_plain_text_and_one_time(app):
    client = app.test_client()
    response = client.post(
        "/coordinator/requests/1/transition", data=form(client, "approved")
    )
    assert response.status_code == 303
    notice = client.get(response.location)
    assert b"Request #1 confirmed." in notice.data
    assert b"View request status" not in notice.data
    assert b'aria-label="Dismiss confirmation"' in notice.data
    assert b"Request #1 confirmed." not in client.get(response.location).data


def test_intake_availability_counts_only_confirmed_requests(app, store):
    client = app.test_client()
    assert client.get("/shifts/").data.count(b"2 of 2") == 3
    store.transition(1, "approved")
    assert b"1 of 2" in client.get("/shifts/").data
    assert submit(client, "Lark").status_code == 303
    assert b"1 of 2" in client.get("/shifts/").data
    store.transition(2, "approved")
    assert b"0 of 2" in client.get("/shifts/").data
    assert submit(client, "Wren").status_code == 303
    assert submit(client, "  LARK  ").status_code == 409


def test_intake_always_pending_and_active_duplicate_rule(app, store):
    client = app.test_client()
    invalid_csrf = client.post(
        "/shifts/", data={"volunteer_label": "Lark", "shift_id": 1}
    )
    assert invalid_csrf.status_code == 400
    assert b"Refresh the form and submit your request again." in invalid_csrf.data
    assert b"View request status" not in invalid_csrf.data
    assert len(store.dashboard("all")[1]) == 4
    with closing(store.connect()) as db:
        assert (
            db.execute("SELECT count(*) FROM request_status_history").fetchone()[0] == 4
        )
    response = submit(client, "  Lark  ", status="approved")
    assert response.status_code == 303
    request_id = store.dashboard("all")[1][-1]["id"]
    assert store.receipt(request_id)["status"] == "pending"
    assert store.receipt(request_id)["volunteer_label"] == "Lark"
    assert b"No place is reserved" in client.get(f"/shifts/requests/{request_id}").data
    duplicate = submit(client, "lArk")
    assert duplicate.status_code == 409
    assert b"View request status" not in duplicate.data
    assert b'aria-describedby="intake-error"' in duplicate.data
    assert b"shift-availability-1 intake-error" in duplicate.data
    with closing(store.connect()) as db:
        assert db.execute("SELECT count(*) FROM volunteer_requests").fetchone()[0] == 5
        assert (
            db.execute("SELECT count(*) FROM request_status_history").fetchone()[0] == 5
        )
    store.transition(request_id, "rejected")
    assert submit(client, "lark").status_code == 303
    with closing(store.connect()) as db:
        assert [
            r[0]
            for r in db.execute(
                "SELECT to_status FROM request_status_history WHERE request_id=? ORDER BY id",
                (request_id,),
            )
        ] == ["pending", "rejected"]
