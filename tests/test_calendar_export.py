from datetime import UTC, datetime

import pytest

from harbor_helpers.calendar_export import eastern_instant
from harbor_helpers.presentation import SHIFT_DETAILS


@pytest.mark.parametrize(
    ("date", "time", "expected"),
    [
        ("2026-01-09", "09:00", datetime(2026, 1, 9, 14, tzinfo=UTC)),
        ("2026-07-09", "09:00", datetime(2026, 7, 9, 13, tzinfo=UTC)),
        ("2026-03-08", "02:30", None),
        ("2026-11-01", "01:30", None),
        ("2026-02-30", "09:00", None),
    ],
)
def test_eastern_schedule_conversion(date, time, expected):
    assert eastern_instant(date, time) == expected


def test_flask_calendar_download_rechecks_status_and_uses_saved_shift(app, store):
    request_id = store.submit("Private volunteer label", 3)
    receipt = f"/shifts/requests/{request_id}"
    download = f"{receipt}/calendar.ics"
    client = app.test_client()
    assert client.get(download).status_code == 404
    assert b"Download shift (.ics)" not in client.get(receipt).data

    store.transition(request_id, "approved")
    html = client.get(receipt).get_data(as_text=True)
    assert f'href="{download}"' in html
    assert "Later request changes do not update imported events." in html
    response = client.get(download)
    assert response.status_code == 200
    assert response.mimetype == "text/calendar"
    assert response.headers["Cache-Control"] == "no-store"
    assert (
        f"harbor-helpers-request-{request_id}.ics"
        in response.headers["Content-Disposition"]
    )
    assert response.data.count(b"BEGIN:VEVENT\r\n") == 1
    assert (
        f"UID:flask-{request_id}@harbor-helpers.example\r\n".encode() in response.data
    )
    assert b"DTSTART:20261213T180000Z\r\nDTEND:20261213T210000Z\r\n" in response.data
    assert (
        b"SUMMARY:Supply sorting\r\nLOCATION:Harbor Donation Center\r\n"
        in response.data
    )
    assert b"Private volunteer label" not in response.data

    store.transition(request_id, "pending")
    assert client.get(download).status_code == 404
    store.transition(request_id, "rejected")
    assert client.get(download).status_code == 404
    assert (
        client.get("/shifts/requests/9223372036854775808/calendar.ics").status_code
        == 404
    )


def test_flask_calendar_escapes_text_and_omits_invalid_schedules(
    app, store, monkeypatch
):
    client = app.test_client()
    store.transition(1, "approved")
    receipt = "/shifts/requests/1"
    download = f"{receipt}/calendar.ics"
    monkeypatch.setitem(
        SHIFT_DETAILS,
        "Pantry packing",
        {
            "iso_date": "2026-07-09",
            "start": "09:00",
            "end": "10:00",
            "location": "Café, East; " + "é" * 40 + "\r\nRoom\\B",
        },
    )
    data = client.get(download).data
    assert all(len(line) <= 75 for line in data.split(b"\r\n"))
    unfolded = data.replace(b"\r\n ", b"").decode()
    assert "LOCATION:Café\\, East\\; " + "é" * 40 + "\\nRoom\\\\B" in unfolded

    monkeypatch.setitem(
        SHIFT_DETAILS,
        "Pantry packing",
        {"iso_date": "2026-03-08", "start": "02:30", "end": "04:00"},
    )
    assert client.get(download).status_code == 404
    assert b"Download shift (.ics)" not in client.get(receipt).data
