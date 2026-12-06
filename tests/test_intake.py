from contextlib import closing

import pytest


def submit(client, label, shift_id=1, **extra):
    client.get("/shifts/")
    with client.session_transaction() as session:
        csrf = session["csrf"]
    return client.post(
        "/shifts/",
        data={"volunteer_label": label, "shift_id": shift_id, "csrf": csrf, **extra},
    )


@pytest.mark.parametrize(
    ("label", "shift_id"), [("   ", 1), ("a" * 41, 1), ("Lark", 999)]
)
def test_invalid_intake_creates_no_request_or_history(app, store, label, shift_id):
    assert submit(app.test_client(), label, shift_id).status_code == 400
    with closing(store.connect()) as db:
        assert db.execute("SELECT count(*) FROM volunteer_requests").fetchone()[0] == 4
        assert (
            db.execute("SELECT count(*) FROM request_status_history").fetchone()[0] == 4
        )


def test_intake_always_pending_and_active_duplicate_rule(app, store):
    client = app.test_client()
    assert (
        client.post(
            "/shifts/", data={"volunteer_label": "Lark", "shift_id": 1}
        ).status_code
        == 400
    )
    response = submit(client, "  Lark  ", status="approved")
    assert response.status_code == 303
    request_id = int(response.location.split("/")[-1])
    assert store.receipt(request_id)["status"] == "pending"
    assert store.receipt(request_id)["volunteer_label"] == "Lark"
    assert b"No place is reserved" in client.get(response.location).data
    assert submit(client, "lArk").status_code == 409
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
