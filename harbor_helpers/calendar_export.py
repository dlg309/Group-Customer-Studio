"""Native calendar exports from the schedule shown on a Flask receipt."""

from datetime import UTC, datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from .presentation import SHIFT_DETAILS

try:
    EASTERN = ZoneInfo("America/New_York")
except ZoneInfoNotFoundError:
    EASTERN = None


def eastern_instant(date, time):
    if EASTERN is None:
        return None
    wall_text = f"{date}T{time}"
    try:
        wall = datetime.fromisoformat(wall_text)
    except ValueError:
        return None
    if wall.tzinfo is not None or wall.isoformat(timespec="minutes") != wall_text:
        return None
    matches = set()
    for fold in (0, 1):
        utc = wall.replace(tzinfo=EASTERN, fold=fold).astimezone(UTC)
        if utc.astimezone(EASTERN).replace(tzinfo=None) == wall:
            matches.add(utc)
    return matches.pop() if len(matches) == 1 else None


def receipt_event(row):
    if row is None or row["status"] != "approved" or dict(row).get("withdrawn"):
        return None
    details = SHIFT_DETAILS.get(row["shift_label"], {})
    start = eastern_instant(details.get("iso_date"), details.get("start"))
    end = eastern_instant(details.get("iso_date"), details.get("end"))
    if start is None or end is None or end <= start:
        return None
    return start, end, details.get("location")


def calendar_text(value):
    return (
        value.replace("\\", "\\\\")
        .replace("\r\n", "\n")
        .replace("\r", "\n")
        .replace("\n", "\\n")
        .replace(";", "\\;")
        .replace(",", "\\,")
    )


def fold_line(line):
    pieces = []
    width = 0
    for character in line:
        size = len(character.encode("utf-8"))
        if width + size > 75:
            pieces.append("\r\n ")
            width = 1
        pieces.append(character)
        width += size
    return "".join(pieces)


def calendar_file(row, event, exported_at):
    start, end, location = event
    stamp = "%Y%m%dT%H%M%SZ"
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Harbor Helpers//Volunteer shifts//EN",
        "BEGIN:VEVENT",
        f"UID:flask-{row['id']}@harbor-helpers.example",
        f"DTSTAMP:{exported_at.strftime(stamp)}",
        f"DTSTART:{start.strftime(stamp)}",
        f"DTEND:{end.strftime(stamp)}",
        f"SUMMARY:{calendar_text(row['shift_label'])}",
    ]
    if location:
        lines.append(f"LOCATION:{calendar_text(location)}")
    lines.extend(["END:VEVENT", "END:VCALENDAR"])
    return "\r\n".join(map(fold_line, lines)) + "\r\n"
