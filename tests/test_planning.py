from harbor_helpers.planning import recommend, split_point


def test_available_hours_goal_coverage_and_split():
    slot = {
        "id": 1,
        "date": "2026-12-12",
        "start": "09:00",
        "end": "12:00",
        "open": 2,
        "shortage": 2,
    }
    other = {**slot, "id": 2, "start": "10:00", "end": "12:00", "shortage": 0}
    assert recommend(
        [slot, other], [(slot["date"], "08:00", "12:00")], [], 180, []
    ) == [1]
    assert recommend(
        [slot, other], [(slot["date"], "10:00", "12:00")], [], 180, []
    ) == [2]
    assert (
        recommend([slot, other], [(slot["date"], "08:00", "12:00")], [], 180, [1]) == []
    )
    assert (
        split_point(
            slot,
            [
                ("a", slot["date"], "09:00", "10:30"),
                ("b", slot["date"], "10:30", "12:00"),
            ],
        )
        == 630
    )
    assert (
        split_point(
            slot,
            [
                ("a", slot["date"], "09:00", "10:30"),
                ("a", slot["date"], "10:30", "12:00"),
            ],
        )
        is None
    )


def test_preview_supports_two_windows_without_committing_preferences(app, store):
    client = app.test_client()
    assert client.get("/planning/volunteer/").status_code == 200
    with client.session_transaction() as session:
        csrf = session["csrf"]
    preview = client.post(
        "/planning/preview/",
        data={
            "csrf": csrf,
            "day": "2026-12-12",
            "extra-day": "2026-12-12",
            "start-2026-12-12": "08:00",
            "end-2026-12-12": "09:00",
            "extra-start-2026-12-12": "09:00",
            "extra-end-2026-12-12": "12:00",
            "activity": "2",
            "goal": "3",
        },
    )
    assert preview.json == {"suggested": [2], "compatible": [2]}
    assert "Choose availability to see compatible shifts." in client.get(
        "/planning/volunteer/"
    ).get_data(as_text=True)
    assert len(store.dashboard("all")[1]) == 4


def test_batch_proposal_response_and_capacity_are_persisted(app, store):
    volunteer = app.test_client()
    coordinator = app.test_client()
    stranger = app.test_client()

    def send(client, view, data, expected=303):
        url = f"/planning/{view}/"
        assert client.get(url).status_code == 200
        with client.session_transaction() as session:
            csrf = session["csrf"]
        response = client.post(url, data={**data, "csrf": csrf})
        assert response.status_code == expected, response.get_data(as_text=True)
        return response

    send(
        volunteer,
        "volunteer",
        {
            "action": "preferences",
            "day": ["2026-12-12", "2026-12-13"],
            "start-2026-12-12": "08:00",
            "end-2026-12-12": "12:00",
            "start-2026-12-13": "13:00",
            "end-2026-12-13": "16:00",
            "goal": "6",
        },
    )
    assert (
        volunteer.get("/planning/volunteer/")
        .get_data(as_text=True)
        .count("<span data-recommendation >")
        == 2
    )
    send(
        volunteer,
        "volunteer",
        {"action": "submit", "label": "Sparrow", "shift_ids": ["2", "3"]},
    )
    send(
        volunteer,
        "volunteer",
        {"action": "submit", "label": "Sparrow", "shift_ids": ["1", "2"]},
        409,
    )
    assert len(store.dashboard("all")[1]) == 6
    send(
        coordinator,
        "coordinator",
        {
            "action": "staff",
            "shift": "2",
            "coverage": "1",
            "capacity": "1",
            "priority": "oldest",
        },
    )
    send(
        coordinator,
        "coordinator",
        {"action": "propose", "request_id": "5", "shift": "1"},
    )
    assert "Proposed shift" in volunteer.get("/planning/volunteer/").get_data(
        as_text=True
    )
    proposal = volunteer.get("/shifts/requests/5").get_data(as_text=True)
    assert "Sat, Dec 12 · 9:00 AM – 12:00 PM Eastern time" in proposal
    assert (
        "<strong>Pantry packing</strong> · Tue, Dec 15 · 10:00 AM – 1:00 PM Eastern time"
        in proposal
    )
    assert "Awaiting your response" in proposal
    assert "Sparrow" not in stranger.get("/planning/volunteer/").get_data(as_text=True)
    send(
        stranger,
        "volunteer",
        {"action": "accept", "request_id": "5", "shift": "1"},
        403,
    )
    send(
        volunteer,
        "volunteer",
        {"action": "accept", "request_id": "5", "shift": "3"},
        409,
    )
    send(volunteer, "volunteer", {"action": "accept", "request_id": "5", "shift": "1"})
    assert store.receipt(5)["status"] == "rejected"
    assert store.receipt(7)["status"] == "pending"
    original = volunteer.get("/shifts/requests/5").get_data(as_text=True)
    assert "Proposed alternate shift" not in original
    assert "Accepted proposal" in original
    assert 'href="/shifts/requests/7">View replacement request #7</a>' in original
    replacement = volunteer.get("/shifts/requests/7").get_data(as_text=True)
    assert "Pending review · Current" in replacement
    assert "Harbor Community Pantry" in replacement
    send(coordinator, "coordinator", {"action": "approved", "request_id": "7"})
    assert store.receipt_with_history(7)[1][-1]["to_status"] == "approved"
    send(volunteer, "volunteer", {"action": "withdraw", "request_id": "7"})
    assert store.receipt(7)["status"] == "rejected"
    receipt = volunteer.get("/shifts/requests/7").get_data(as_text=True)
    assert "Withdrawn" in receipt and "Withdrew request" in receipt
    assert "No place is currently reserved." in receipt
    assert store.dashboard("all")[0][0]["approved"] == 0
    page = volunteer.get("/planning/volunteer/").get_data(as_text=True)
    assert (
        "Accepted proposal" in page
        and "Withdrew request" in page
        and "Replaced by request #7" in page
    )
