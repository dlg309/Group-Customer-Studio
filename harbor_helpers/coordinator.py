from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)

from .forms import valid_csrf
from .presentation import SHIFT_DETAILS
from .store import STATUS_LABELS, DecisionError

coordinator = Blueprint("coordinator", __name__, url_prefix="/coordinator")
FILTERS = {"all": "All", **STATUS_LABELS}


def active_filter():
    status = request.args.get("status", "pending")
    if status not in FILTERS:
        abort(400, "Unknown status filter.")
    return status


def render_queue(status, error=None):
    shifts, all_requests = current_app.extensions["coordinator_store"].dashboard("all")
    counts = {
        item: sum(row["status"] == item for row in all_requests)
        for item in STATUS_LABELS
    }
    counts["all"] = len(all_requests)
    requests = [
        row for row in all_requests if status == "all" or row["status"] == status
    ]
    calendar_entries = []
    for row in all_requests:
        slot = SHIFT_DETAILS.get(row["shift_label"])
        if slot:
            calendar_entries.append(
                {
                    "id": row["id"],
                    "name": row["volunteer_label"],
                    "shift": row["shift_label"],
                    "status": row["status"],
                    "label": STATUS_LABELS[row["status"]],
                    "date": slot["iso_date"],
                    "start": slot["start"],
                    "end": slot["end"],
                }
            )
    calendar_dates = [
        SHIFT_DETAILS[shift["label"]]["iso_date"]
        for shift in shifts
        if shift["label"] in SHIFT_DETAILS
    ]
    return render_template(
        "coordinator.html",
        calendar_entries=calendar_entries,
        calendar_date=min(calendar_dates, default=None),
        shifts=shifts,
        requests=requests,
        status=status,
        filters=FILTERS,
        labels=FILTERS,
        error=error,
        filter_counts=counts,
        shifts_by_id={shift["id"]: shift for shift in shifts},
    )


@coordinator.get("/")
def dashboard():
    return render_queue(active_filter())


@coordinator.post("/requests/<int:request_id>/transition")
def transition(request_id):
    status = active_filter()
    if not valid_csrf():
        return render_queue(
            status, "Refresh the queue and try your decision again."
        ), 400
    target = request.form.get("target_status")
    store = current_app.extensions["coordinator_store"]
    if target == "overbook":
        if request.form.get("capacity_override") != "yes":
            record = store.receipt(request_id)
            if record is None:
                abort(404)
            return render_template("overbook.html", row=record, status=status)
        target = "approved"
    try:
        store.transition(
            request_id,
            target,
            expected_status=request.form.get("expected_status"),
            overbook=request.form.get("target_status") == "overbook"
            and request.form.get("capacity_override") == "yes",
        )
    except DecisionError as exc:
        return render_queue(status, str(exc)), exc.http_status
    flash(
        f"Request #{request_id} {'moved to pending review' if target == 'pending' else STATUS_LABELS[target].lower()}."
    )
    return redirect(url_for(".dashboard", status=status), code=303)
