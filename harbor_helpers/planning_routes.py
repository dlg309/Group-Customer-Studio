"""Local SQLite-backed planning and negotiation views."""

import json
from contextlib import closing
from datetime import date
from itertools import combinations
from pathlib import Path
from secrets import token_urlsafe

from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from .forms import valid_csrf
from .planning import minutes, overlaps, recommend, request_conflict, staffing
from .presentation import SHIFT_DETAILS
from .store import STATUS_LABELS, DecisionError

planning = Blueprint("planning", __name__, url_prefix="/planning")
SCHEMA = Path(__file__).with_name("planning_schema.sql").read_text(encoding="utf-8")


def snapshot(db):
    shifts = db.execute(
        """SELECT s.*, COALESCE(p.required_coverage, s.maximum_capacity) AS coverage,
                  COALESCE(p.priority, 'oldest') AS priority
           FROM shifts s LEFT JOIN staffing_preferences p ON p.shift_id = s.id ORDER BY s.id"""
    ).fetchall()
    rows = [
        dict(row)
        for row in db.execute(
            """SELECT r.*, p.owner, p.proposed_shift, p.withdrawn, p.replacement,
                      (SELECT MIN(changed_at) FROM request_status_history h WHERE h.request_id = r.id) AS submitted_at,
                      (SELECT changed_at FROM request_status_history h WHERE h.request_id = r.id ORDER BY h.id DESC LIMIT 1) AS last_status_at
           FROM volunteer_requests r LEFT JOIN planning_requests p ON p.request_id = r.id
           ORDER BY r.id"""
        )
    ]
    slots = {}
    for shift in shifts:
        details = SHIFT_DETAILS.get(shift["label"])
        if not details:
            continue
        confirmed = sum(
            row["shift_id"] == shift["id"] and row["status"] == "approved"
            for row in rows
        )
        slots[shift["id"]] = {
            **dict(shift),
            "date": details["iso_date"],
            "start": details["start"],
            "end": details["end"],
            "open": max(0, shift["maximum_capacity"] - confirmed),
            "shortage": max(0, shift["coverage"] - confirmed),
            "confirmed": confirmed,
        }
    return slots, rows


def active_rows(rows, owner):
    return [
        row for row in rows if row["owner"] == owner and row["status"] != "rejected"
    ]


def preferences(form, slots):
    availability = []
    dates = {slot["date"] for slot in slots.values()}
    for prefix in ("", "extra-"):
        for day in form.getlist(prefix + "day"):
            if day not in dates:
                raise DecisionError("Choose an available day from the schedule.", 400)
            start, end = (
                form.get(f"{prefix}start-{day}", ""),
                form.get(f"{prefix}end-{day}", ""),
            )
            if len(start) != 5 or len(end) != 5 or minutes(start) >= minutes(end):
                raise DecisionError("Enter a start time before its end time.", 400)
            availability.append((day, start, end))
    goal = int(form["goal"]) if form.get("goal") else None
    activities = (
        []
        if "any-activity" in form
        else [int(value) for value in form.getlist("activity")]
    )
    if (
        not availability
        or (goal is not None and not 1 <= goal <= 40)
        or not set(activities) <= slots.keys()
    ):
        raise DecisionError(
            "Choose at least one date and valid hours. A weekly goal is optional.", 400
        )
    return {"availability": availability, "activities": activities, "goal": goal}


def submit(db, store, owner, label, shift):
    if db.execute(
        """SELECT 1 FROM planning_requests p JOIN volunteer_requests r ON r.id = p.request_id
           WHERE p.owner = ? AND r.shift_id = ? AND r.status IN (\'pending\', \'approved\')""",
        (owner, shift),
    ).fetchone():
        raise DecisionError("You already have an active request for this shift.")
    request_id = store.submit_in(db, label, shift)
    db.execute(
        "INSERT INTO planning_requests (request_id, owner) VALUES (?, ?)",
        (request_id, owner),
    )
    return request_id


def record_event(db, request_id, action, shift=None):
    db.execute(
        "INSERT INTO planning_history (request_id, action, shift_id) VALUES (?, ?, ?)",
        (request_id, action, shift),
    )


def save_preferences(db, owner, settings):
    db.execute(
        """INSERT INTO planning_volunteers VALUES (?, ?)
           ON CONFLICT (owner) DO UPDATE SET preferences = excluded.preferences""",
        (owner, json.dumps(settings)),
    )


def update(db, store, view, owner, slots, rows):
    form = request.form
    action = form.get("action")
    shift_id = int(form.get("shift", "0"))
    if action == "preferences" and view == "volunteer":
        save_preferences(db, owner, preferences(form, slots))
        return "Schedule recommendations updated."
    if action == "submit" and view == "volunteer":
        selected = [int(value) for value in form.getlist("shift_ids")]
        if (
            not selected
            or not set(selected) <= slots.keys()
            or len(set(selected)) != len(selected)
        ):
            raise DecisionError("Choose one or more distinct dated shifts.", 400)
        if any(
            overlaps(slots[left], slots[right])
            for left, right in combinations(selected, 2)
        ):
            raise DecisionError(
                "Selected shifts overlap. Choose separate time slots.", 400
            )
        for shift in selected:
            submit(db, store, owner, form.get("label", ""), shift)
        if "goal" in form:
            save_preferences(db, owner, preferences(form, slots))
        return "Selected requests submitted for review."
    if action == "staff" and view == "coordinator" and shift_id in slots:
        capacity, coverage = int(form["capacity"]), int(form["coverage"])
        priority = form.get("priority")
        if not (
            0 <= coverage <= capacity <= 100
            and capacity >= slots[shift_id]["confirmed"]
            and priority in {"oldest", "newest"}
        ):
            raise DecisionError(
                "Coverage must fit capacity. Capacity must accommodate already confirmed volunteers.",
                400,
            )
        db.execute(
            "UPDATE shifts SET maximum_capacity = ? WHERE id = ?", (capacity, shift_id)
        )
        db.execute(
            """INSERT INTO staffing_preferences VALUES (?, ?, ?)
               ON CONFLICT (shift_id) DO UPDATE SET required_coverage = excluded.required_coverage,
               priority = excluded.priority""",
            (shift_id, coverage, priority),
        )
        return "Staffing requirements updated."

    request_id = int(form.get("request_id", "0"))
    item = next((row for row in rows if row["id"] == request_id), None)
    if not item or item["withdrawn"]:
        raise DecisionError("That request is no longer active.", 404)
    if view == "coordinator":
        if action in {"approved", "rejected"}:
            store.transition_in(db, request_id, action, expected_status="pending")
            return "Decision recorded."
        if action == "propose" and item["owner"] and item["status"] == "pending":
            if (
                shift_id not in slots
                or shift_id == item["shift_id"]
                or not slots[shift_id]["open"]
            ):
                raise DecisionError("Choose a different shift with open places.")
            db.execute(
                "UPDATE planning_requests SET proposed_shift = ? WHERE request_id = ?",
                (shift_id, request_id),
            )
            record_event(
                db,
                request_id,
                "Edited proposal" if item["proposed_shift"] else "Sent proposal",
                shift_id,
            )
            return "Proposal saved."
    if view != "volunteer" or item["owner"] != owner:
        raise DecisionError("This action is unavailable for that request.", 403)
    proposal = item["proposed_shift"]
    if action == "decline" and proposal and item["status"] == "pending":
        db.execute(
            "UPDATE planning_requests SET proposed_shift = NULL WHERE request_id = ?",
            (request_id,),
        )
        record_event(db, request_id, "Declined proposal", proposal)
        return "Proposal declined. The original request is still pending."
    replacement = None
    if action in {"accept", "edit"} and item["status"] == "pending":
        chosen = proposal if action == "accept" else shift_id
        if (
            chosen not in slots
            or chosen == item["shift_id"]
            or (action == "accept" and not slots[chosen]["open"])
        ):
            raise DecisionError(
                "Choose another shift. The selected proposal may have filled."
            )
        if action == "accept" and shift_id != proposal:
            raise DecisionError(
                "The proposal changed. Review the new time before accepting."
            )
        replacement = submit(db, store, owner, item["volunteer_label"], chosen)
        record_event(
            db,
            request_id,
            "Accepted proposal" if action == "accept" else "Edited shift",
            chosen,
        )
        record_event(db, replacement, f"Replaces request #{request_id}")
    elif action == "withdraw" and item["status"] in {"pending", "approved"}:
        record_event(db, request_id, "Withdrew request", item["shift_id"])
    else:
        raise DecisionError("This action is unavailable for that request.")
    db.execute(
        "UPDATE planning_requests SET withdrawn = 1, proposed_shift = NULL, replacement = ? WHERE request_id = ?",
        (replacement, request_id),
    )
    db.execute(
        "UPDATE volunteer_requests SET status = 'rejected' WHERE id = ?", (request_id,)
    )
    db.execute(
        "INSERT INTO request_status_history (request_id, from_status, to_status) VALUES (?, ?, 'rejected')",
        (request_id, item["status"]),
    )
    return "Request history updated."


def volunteer_suggestion(slots, settings, active):
    return recommend(
        list(slots.values()),
        settings["availability"],
        settings["activities"],
        (settings["goal"] or 40) * 60,
        active,
    )


@planning.post("/preview/")
def preview():
    if not valid_csrf():
        abort(400)
    store = current_app.extensions["coordinator_store"]
    with closing(store.connect()) as db:
        db.executescript(SCHEMA)
        db.execute("BEGIN")
        slots, rows = snapshot(db)
        try:
            settings = preferences(request.form, slots)
        except (ValueError, KeyError) as exc:
            return jsonify(error=str(exc)), 400
        active = {
            row["shift_id"] for row in active_rows(rows, session.get("planning_owner"))
        }
        return jsonify(
            suggested=volunteer_suggestion(slots, settings, active),
            compatible=[
                slot["id"]
                for slot in slots.values()
                if slot["id"] not in active
                and any(
                    day == slot["date"]
                    and start <= slot["start"]
                    and slot["end"] <= end
                    for day, start, end in settings["availability"]
                )
            ],
        )


@planning.route("/<view>/", methods=["GET", "POST"])
def schedule(view):
    if view not in {"volunteer", "coordinator"}:
        abort(404)
    status_filter = request.args.get("status", "pending")
    if status_filter not in (*STATUS_LABELS, "all"):
        abort(400)
    owner = session.setdefault("planning_owner", token_urlsafe(24))
    store = current_app.extensions["coordinator_store"]
    error = None
    code = 200
    with closing(store.connect()) as db:
        db.executescript(SCHEMA)
        if request.method == "POST":
            if not valid_csrf():
                abort(400)
            try:
                with db:
                    db.execute("BEGIN IMMEDIATE")
                    slots, rows = snapshot(db)
                    message = update(db, store, view, owner, slots, rows)
            except DecisionError as exc:
                error, code = str(exc), exc.http_status
            except (ValueError, KeyError):
                error, code = "Check the selected shifts and scheduling values.", 400
            else:
                flash(message)
                return redirect(url_for(".schedule", view=view), code=303)

        db.execute("BEGIN")
        slots, rows = snapshot(db)
        saved = db.execute(
            "SELECT preferences FROM planning_volunteers WHERE owner = ?", (owner,)
        ).fetchone()
        settings = (
            json.loads(saved[0])
            if saved
            else {"availability": [], "activities": [], "goal": None}
        )
        own = [row for row in rows if row["owner"] == owner]
        for row in own:
            row["history"] = db.execute(
                """SELECT h.*, s.label FROM planning_history h LEFT JOIN shifts s ON s.id = h.shift_id
                   WHERE h.request_id = ? ORDER BY h.id""",
                (row["id"],),
            ).fetchall()
        active = {row["shift_id"] for row in active_rows(rows, owner)}
        suggested = volunteer_suggestion(slots, settings, active)
        windows = {}
        for day, start, end in settings["availability"]:
            windows.setdefault(day, []).append((start, end))
        dates = sorted({slot["date"] for slot in slots.values()})
        availability = [
            (profile["owner"], *window)
            for profile in db.execute(
                "SELECT owner, preferences FROM planning_volunteers"
            )
            for window in json.loads(profile["preferences"])["availability"]
        ]
        plans = {}
        recommended = set()
        priority = sorted(
            slots.values(),
            key=lambda slot: (-slot["shortage"], slot["date"], slot["start"]),
        )
        for slot in priority:
            key = slot["id"]
            ordered = rows if slot["priority"] == "oldest" else rows[::-1]
            pending = [
                row
                for row in ordered
                if row["shift_id"] == key and row["status"] == "pending"
            ]
            active_requests = [row for row in rows if row["status"] != "rejected"]
            blocked = [
                row
                for row in active_requests
                if row["status"] == "approved" or row["id"] in recommended
            ]
            conflicts = {
                row["id"]
                for row in pending
                if any(request_conflict(row, other, slots) for other in active_requests)
            }
            excluded = {
                row["id"]
                for row in pending
                if any(request_conflict(row, other, slots) for other in blocked)
            }
            plans[key] = {
                **staffing(slot, ordered, availability, excluded),
                "conflicts": conflicts,
            }
            recommended.update(plans[key]["shortlist"])
            split = plans[key]["split"]
            if split is not None:
                plans[key]["split"] = f"{split // 60:02d}:{split % 60:02d}"
        entries = [
            {
                "id": row["id"],
                "name": row["volunteer_label"],
                "status": row["status"],
                "label": STATUS_LABELS[row["status"]],
                "recommended": row["id"] in plans[row["shift_id"]]["shortlist"]
                and view == "coordinator",
                "detail": "Recommended to meet required coverage."
                if row["id"] in plans[row["shift_id"]]["shortlist"]
                and view == "coordinator"
                else "",
                "shift": slots[row["shift_id"]]["label"],
                **{
                    field: slots[row["shift_id"]][field]
                    for field in ("date", "start", "end")
                },
            }
            for row in (rows if view == "coordinator" else own)
            if row["shift_id"] in slots
        ]
        return render_template(
            "planning.html",
            view=view,
            slots=slots,
            rows=(
                [
                    row
                    for row in rows
                    if status_filter == "all" or row["status"] == status_filter
                ]
                if view == "coordinator"
                else own
            ),
            status_filter=status_filter,
            error=error,
            settings=settings,
            windows=windows,
            day_labels={
                day: date.fromisoformat(day).strftime("%a, %b %d") for day in dates
            },
            durations={
                key: minutes(slot["end"]) - minutes(slot["start"])
                for key, slot in slots.items()
            },
            pending_count=sum(row["status"] == "pending" for row in rows),
            suggested=suggested,
            plans=plans,
            active=active,
            entries=entries,
            volunteer_name=own[-1]["volunteer_label"] if own else "",
            friendly_status={
                "pending": "Waiting for approval",
                "approved": "You're confirmed!",
                "rejected": "Your request wasn’t approved",
            },
            staffing_windows=[
                {
                    "id": slot["id"],
                    "window": True,
                    "shift": slot["label"],
                    "label": (
                        f"{slot['shortage']} still needed"
                        if slot["shortage"]
                        else f"{slot['open']} open"
                    ),
                    "detail": f"{slot['open']} open places · {slot['shortage']} needed to meet the staffing goal.",
                    **{field: slot[field] for field in ("date", "start", "end")},
                }
                for slot in slots.values()
                if view == "coordinator" and (slot["open"] or slot["shortage"])
            ],
            dates=dates,
        ), code
