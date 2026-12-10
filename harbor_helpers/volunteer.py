from datetime import UTC, datetime

from flask import (
    Blueprint,
    Response,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)

from .calendar_export import calendar_file, receipt_event
from .forms import valid_csrf
from .store import DecisionError

volunteer = Blueprint("volunteer", __name__, url_prefix="/shifts")


@volunteer.route("/", methods=["GET", "POST"])
def shifts():
    store = current_app.extensions["coordinator_store"]
    error = None
    invalid_fields = ()
    status_code = 200
    if request.method == "POST":
        if not valid_csrf():
            error, status_code = "Refresh the form and submit your request again.", 400
        else:
            try:
                request_id = store.submit(
                    request.form.get("volunteer_label", ""),
                    request.form.get("shift_id", ""),
                )
            except DecisionError as exc:
                error, status_code = str(exc), exc.http_status
                invalid_fields = {
                    "Enter a volunteer name of 1 to 40 characters.": ("label",),
                    "Choose a shift from the list.": ("shift",),
                    "This volunteer already has an active request for this shift.": (
                        "label",
                        "shift",
                    ),
                }.get(error, ())
            else:
                record = store.receipt(request_id)
                flash(
                    {
                        "text": f"Request #{request_id} submitted for {record['shift_label']}. Pending coordinator review.",
                        "request_id": request_id,
                    },
                    "request-submitted",
                )
                return redirect(url_for(".shifts"), code=303)
    shift_totals, _ = store.dashboard("approved")
    return render_template(
        "shifts.html",
        shifts=shift_totals,
        error=error,
        invalid_fields=invalid_fields,
    ), status_code


@volunteer.get("/requests/<request_id>", endpoint="invalid_receipt")
@volunteer.get("/requests/<int:request_id>")
def receipt(request_id):
    if isinstance(request_id, int) and request_id <= 2**63 - 1:
        store = current_app.extensions["coordinator_store"]
        record, history = store.receipt_with_history(request_id)
        if record is not None:
            return render_template(
                "receipt.html",
                row=record,
                history=history,
                calendar_available=receipt_event(record) is not None,
            )
    return render_template("receipt.html", row=None), 404


@volunteer.get("/requests/<int:request_id>/calendar.ics")
def receipt_calendar(request_id):
    if request_id > 2**63 - 1:
        abort(404)
    store = current_app.extensions["coordinator_store"]
    record, _ = store.receipt_with_history(request_id)
    event = receipt_event(record)
    if event is None:
        abort(404)
    return Response(
        calendar_file(record, event, datetime.now(UTC)),
        mimetype="text/calendar",
        headers={
            "Content-Disposition": f'attachment; filename="harbor-helpers-request-{request_id}.ics"',
            "Cache-Control": "no-store",
        },
    )
