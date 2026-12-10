"""Shared schedule copy and UTC timestamp formatting for both views."""

from datetime import UTC, datetime

SHIFT_DETAILS = {
    "Garden crew": {
        "schedule": "Sat, Dec 12 · 9:00 AM – 12:00 PM",
        "date": "Sat, Dec 12",
        "iso_date": "2026-12-12",
        "start": "09:00",
        "end": "12:00",
        "location": "Harbor Community Garden",
        "note": "Plant, weed, and grow together outdoors.",
    },
    "Supply sorting": {
        "schedule": "Sun, Dec 13 · 1:00 PM – 4:00 PM",
        "date": "Sun, Dec 13",
        "iso_date": "2026-12-13",
        "start": "13:00",
        "end": "16:00",
        "location": "Harbor Donation Center",
        "note": "Organize everyday essentials for local families.",
    },
    "Pantry packing": {
        "schedule": "Tue, Dec 15 · 10:00 AM – 1:00 PM",
        "date": "Tue, Dec 15",
        "iso_date": "2026-12-15",
        "start": "10:00",
        "end": "13:00",
        "location": "Harbor Community Pantry",
        "note": "Pack grocery boxes with the pantry team.",
    },
}


def clock12(value):
    hours, minutes = map(int, value.split(":"))
    return f"{hours % 12 or 12}:{minutes:02d} {'AM' if hours < 12 else 'PM'}"


def utc_datetime(value):
    if not value:
        return None
    date = datetime.fromisoformat(value)
    return date.replace(tzinfo=UTC) if date.tzinfo is None else date.astimezone(UTC)


def relative_time(value):
    date = utc_datetime(value)
    if not date:
        return "just now"
    seconds = max(0, int((datetime.now(UTC) - date).total_seconds()))
    if seconds < 60:
        return "just now"
    if seconds < 3600:
        count, unit = seconds // 60, "min"
    elif seconds < 86400:
        count, unit = seconds // 3600, "hour"
    else:
        count, unit = seconds // 86400, "day"
    return f"{count} {unit}{'s' if count != 1 else ''} ago"


def exact_utc(value):
    date = utc_datetime(value)
    return date.strftime("%Y-%m-%d %H:%M:%S UTC") if date else ""


def schedule_order(shifts):
    order = {label: i for i, label in enumerate(SHIFT_DETAILS)}
    return sorted(shifts, key=lambda shift: order.get(shift["label"], len(order)))
