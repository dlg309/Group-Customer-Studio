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
from .store import STATUS_LABELS, DecisionError

coordinator = Blueprint("coordinator", __name__, url_prefix="/coordinator")
FILTERS = {"all": "All", **STATUS_LABELS}


def active_filter():
    status = request.args.get("status", "pending")
    if status not in FILTERS:
        abort(400, "Unknown status filter.")
    return status


def render_queue(status, error=None):
    shifts, requests = current_app.extensions["coordinator_store"].dashboard(status)
    return render_template(
        "coordinator.html",
        shifts=shifts,
        requests=requests,
        status=status,
        filters=FILTERS,
        labels=FILTERS,
        error=error,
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
    try:
        current_app.extensions["coordinator_store"].transition(request_id, target)
    except DecisionError as exc:
        return render_queue(status, str(exc)), exc.http_status
    flash(f"Request #{request_id} {STATUS_LABELS[target].lower()}.")
    return redirect(url_for(".dashboard", status=status), code=303)
