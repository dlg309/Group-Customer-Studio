import pytest


def form(client, target):
    client.get("/coordinator/")
    with client.session_transaction() as session:
        return {"csrf": session["csrf"], "target_status": target}


def test_direct_decision_at_capacity(app, store):
    store.transition(1, "approved")
    store.transition(2, "approved")
    client = app.test_client()
    path = "/coordinator/requests/3/transition?status=pending"
    response = client.post(path, data=form(client, "approved"))
    assert response.status_code == 409
    assert b"Shift full. Request #3 is still pending review." in response.data
    response = client.post(path, data=form(client, "rejected"))
    assert response.status_code == 303
    queue = client.get(response.location)
    assert b"Request #3 declined." in queue.data
    shifts, rejected = store.dashboard("rejected")
    assert [row["id"] for row in rejected] == [3]
    assert (shifts[0]["approved"], shifts[0]["pending"]) == (2, 0)


@pytest.mark.parametrize(
    ("request_id", "target", "expected"),
    [
        (1, "pending", 400),
        (1, "unknown", 400),
        (999, "approved", 404),
        (9223372036854775808, "approved", 404),
    ],
)
def test_invalid_decision(app, store, request_id, target, expected):
    client = app.test_client()
    response = client.post(
        f"/coordinator/requests/{request_id}/transition", data=form(client, target)
    )
    assert response.status_code == expected
    assert len(store.dashboard("pending")[1]) == 4


def test_read_only_navigation_and_form_protection(app, store):
    client = app.test_client()
    path = "/coordinator/requests/1/transition"
    assert client.get(path).status_code == 405
    assert client.post(path, data={"target_status": "approved"}).status_code == 400
    assert client.get("/coordinator/?status=unknown").status_code == 400
    assert len(store.dashboard("pending")[1]) == 4
