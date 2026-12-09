"""Constraint-based planning for the dated shifts in the local application."""

from datetime import date, time
from itertools import combinations


def minutes(value):
    parsed = time.fromisoformat(value)
    return parsed.hour * 60 + parsed.minute


def overlaps(a, b):
    return a["date"] == b["date"] and a["start"] < b["end"] and b["start"] < a["end"]


def recommend(slots, availability, activities, goal, active):
    """Choose a compatible set, minimizing unmet minutes before staffing ties."""
    current = [slot for slot in slots if slot["id"] in active]
    candidates = [
        slot
        for slot in slots
        if slot["open"] > 0
        and slot["id"] not in active
        and (not activities or slot["id"] in activities)
        and any(
            day == slot["date"] and start <= slot["start"] < slot["end"] <= end
            for day, start, end in availability
        )
        and not any(overlaps(slot, other) for other in current)
    ]
    plans = [()]
    for count in range(1, len(candidates) + 1):
        for plan in combinations(candidates, count):
            if not any(overlaps(a, b) for a, b in combinations(plan, 2)):
                plans.append(plan)

    def score(plan):
        weekly = {}
        for slot in [*current, *plan]:
            week = date.fromisoformat(slot["date"]).isocalendar()[:2]
            weekly[week] = (
                weekly.get(week, 0) + minutes(slot["end"]) - minutes(slot["start"])
            )
        planned_weeks = {
            date.fromisoformat(slot["date"]).isocalendar()[:2] for slot in plan
        }
        if any(weekly[week] > goal for week in planned_weeks):
            return (-1, -1, -1)
        return (
            sum(min(goal, value) for value in weekly.values()),
            sum(slot["shortage"] > 0 for slot in plan),
            sum(slot["open"] for slot in plan),
        )

    return [slot["id"] for slot in max(plans, key=score)]


def request_conflict(row, other, slots):
    if row["id"] == other["id"] or other["shift_id"] not in slots:
        return False
    same_volunteer = (
        row["owner"] == other["owner"]
        if row["owner"]
        else row["volunteer_label"].casefold() == other["volunteer_label"].casefold()
    )
    return same_volunteer and overlaps(slots[row["shift_id"]], slots[other["shift_id"]])


def staffing(slot, requests, availability=(), excluded=()):
    """Return coverage, a capacity-bounded shortlist, and low-coverage intervals."""
    pending = [
        row
        for row in requests
        if row["shift_id"] == slot["id"] and row["status"] == "pending"
    ]
    eligible = [
        row
        for row in pending
        if row["id"] not in excluded and not row["proposed_shift"]
    ]
    shortlist = eligible[: min(slot["shortage"], slot["open"])]
    return {
        "shortage": slot["shortage"],
        "overflow": max(0, len(pending) - slot["open"]),
        "shortlist": [row["id"] for row in shortlist],
        "split": split_point(slot, availability)
        if slot["shortage"] > len(shortlist)
        else None,
    }


def split_point(slot, availability):
    """Find a handoff that two different volunteers could cover in parts."""
    start, end = minutes(slot["start"]), minutes(slot["end"])
    windows = [
        (owner, minutes(left), minutes(right))
        for owner, day, left, right in availability
        if day == slot["date"]
    ]
    boundaries = sorted({edge for _, left, right in windows for edge in (left, right)})
    for cut in boundaries:
        if not start + 60 <= cut <= end - 60:
            continue
        early = {
            owner
            for owner, left, right in windows
            if left <= start and cut <= right < end
        }
        late = {
            owner
            for owner, left, right in windows
            if start < left <= cut and end <= right
        }
        if any(first != second for first in early for second in late):
            return cut
    return None
