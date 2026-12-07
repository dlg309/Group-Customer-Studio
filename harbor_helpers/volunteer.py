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
                    f"Request #{request_id} submitted for {record['shift_label']}. Pending coordinator review."
                )
                return redirect(url_for(".shifts"), code=303)
    shift_totals, _ = store.dashboard("approved")
    return render_template(
        "shifts.html",
        shifts=shift_totals,
        error=error,
        invalid_fields=invalid_fields,
    ), status_code


@volunteer.get("/requests/<int:request_id>")
def receipt(request_id):
    record = current_app.extensions["coordinator_store"].receipt(request_id)
    if record is None:
        abort(404)
    return render_template("receipt.html", row=record)
