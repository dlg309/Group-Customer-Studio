"""Coordinator SQLite adapter. Each call owns its connection and transaction."""

import sqlite3
from contextlib import closing

# Stored values stay stable for existing rows, form submissions and filter URLs.
STATUS_LABELS = {
    "pending": "Pending review",
    "approved": "Confirmed",
    "rejected": "Declined",
}


class DecisionError(ValueError):
    def __init__(self, message, http_status=409):
        super().__init__(message)
        self.http_status = http_status


class CoordinatorStore:
    def __init__(self, database):
        self.database = database

    def connect(self):
        db = sqlite3.connect(self.database, timeout=5)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        return db

    def dashboard(self, status):
        with closing(self.connect()) as db, db:
            db.execute("BEGIN")  # Cards and queue must describe the same snapshot.
            shifts = db.execute(
                """
                SELECT s.id, s.label, s.maximum_capacity,
                       COUNT(CASE WHEN r.status = 'approved' THEN 1 END) AS approved,
                       COUNT(CASE WHEN r.status = 'pending' THEN 1 END) AS pending
                FROM shifts AS s LEFT JOIN volunteer_requests AS r ON r.shift_id = s.id
                GROUP BY s.id ORDER BY s.id
                """
            ).fetchall()
            requests = db.execute(
                """
                SELECT r.id, r.volunteer_label, r.status, r.shift_id, s.label AS shift_label,
                       (SELECT h.changed_at FROM request_status_history AS h
                        WHERE h.request_id = r.id ORDER BY h.id LIMIT 1) AS submitted_at,
                       (SELECT h.changed_at FROM request_status_history AS h
                        WHERE h.request_id = r.id AND h.to_status = r.status
                        ORDER BY h.id DESC LIMIT 1) AS changed_at
                FROM volunteer_requests AS r JOIN shifts AS s ON s.id = r.shift_id
                WHERE ? = 'all' OR r.status = ? ORDER BY r.id
                """,
                (status, status),
            ).fetchall()
            return shifts, requests

    def shifts(self):
        with closing(self.connect()) as db:
            return db.execute("SELECT id, label FROM shifts ORDER BY id").fetchall()

    def receipt(self, request_id):
        with closing(self.connect()) as db:
            return self._receipt_row(db, request_id)

    @staticmethod
    def _receipt_row(db, request_id):
        return db.execute(
            """SELECT r.id, r.volunteer_label, r.status, s.label AS shift_label
               FROM volunteer_requests AS r JOIN shifts AS s ON s.id = r.shift_id
               WHERE r.id = ?""",
            (request_id,),
        ).fetchone()

    def receipt_with_history(self, request_id):
        with closing(self.connect()) as db, db:
            db.execute("BEGIN")  # Read the status and its events from one snapshot.
            record = self._receipt_row(db, request_id)
            if record is None:
                return None, []
            history = db.execute(
                """SELECT from_status, to_status, changed_at
                   FROM request_status_history WHERE request_id = ? ORDER BY id""",
                (request_id,),
            ).fetchall()
            if db.execute(
                "SELECT 1 FROM sqlite_master WHERE name = 'planning_requests'"
            ).fetchone():
                details = db.execute(
                    """SELECT p.withdrawn, p.replacement, s.label AS proposed_shift_label
                       FROM planning_requests p
                       LEFT JOIN shifts s ON s.id = p.proposed_shift
                       WHERE p.request_id = ?""",
                    (request_id,),
                ).fetchone()
                if details:
                    changes = db.execute(
                        """SELECT h.*, s.label FROM planning_history h
                           LEFT JOIN shifts s ON s.id = h.shift_id
                           WHERE h.request_id = ? ORDER BY h.id""",
                        (request_id,),
                    ).fetchall()
                    record = {
                        **dict(record),
                        **dict(details),
                        "planning_history": changes,
                    }
            return record, history

    def submit(self, volunteer_label, shift_id):
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            return self.submit_in(db, volunteer_label, shift_id)

    @staticmethod
    def submit_in(db, volunteer_label, shift_id):
        label = volunteer_label.strip()
        if not 1 <= len(label) <= 40:
            raise DecisionError("Enter a volunteer name of 1 to 40 characters.", 400)
        if not db.execute("SELECT 1 FROM shifts WHERE id = ?", (shift_id,)).fetchone():
            raise DecisionError("Choose a shift from the list.", 400)
        active = db.execute(
            "SELECT volunteer_label FROM volunteer_requests WHERE shift_id = ? AND status IN ('pending','approved')",
            (shift_id,),
        )
        if any(row[0].strip().casefold() == label.casefold() for row in active):
            raise DecisionError(
                "This volunteer already has an active request for this shift."
            )
        row = db.execute(
            "INSERT INTO volunteer_requests (volunteer_label, shift_id) VALUES (?, ?)",
            (label, shift_id),
        )
        db.execute(
            "INSERT INTO request_status_history (request_id, to_status) VALUES (?, 'pending')",
            (row.lastrowid,),
        )
        return row.lastrowid

    def transition(
        self, request_id, target_status, *, expected_status=None, overbook=False
    ):
        with closing(self.connect()) as db, db:
            # Serialize writers before reading status or counting occupied places.
            db.execute("BEGIN IMMEDIATE")
            self.transition_in(
                db,
                request_id,
                target_status,
                expected_status=expected_status,
                overbook=overbook,
            )

    @staticmethod
    def transition_in(
        db, request_id, target_status, *, expected_status=None, overbook=False
    ):
        if target_status not in STATUS_LABELS:
            raise DecisionError("Choose a valid request status.", 400)
        if not 0 <= request_id <= 2**63 - 1:
            raise DecisionError("This request could not be found.", 404)
        record = db.execute(
            """SELECT r.status, r.shift_id, s.maximum_capacity
               FROM volunteer_requests AS r JOIN shifts AS s ON s.id = r.shift_id
               WHERE r.id = ?""",
            (request_id,),
        ).fetchone()
        if record is None:
            raise DecisionError("This request could not be found.", 404)
        if expected_status is not None and expected_status != record["status"]:
            raise DecisionError(
                "This request changed since you opened it. Refresh the queue and try again."
            )
        if target_status == "pending":
            has_planning = db.execute(
                "SELECT 1 FROM sqlite_master WHERE name = 'planning_requests'"
            ).fetchone()
            if (
                has_planning
                and db.execute(
                    "SELECT 1 FROM planning_requests WHERE request_id = ? AND withdrawn = 1",
                    (request_id,),
                ).fetchone()
            ):
                raise DecisionError("A withdrawn request cannot be reopened.")
            if record["status"] == "pending":
                raise DecisionError("This request is already pending review.", 400)
            active = db.execute(
                """SELECT other.volunteer_label, current.volunteer_label AS current_label FROM volunteer_requests AS other
                   JOIN volunteer_requests AS current ON current.id = ?
                   WHERE other.id != current.id AND other.shift_id = current.shift_id
                   AND other.status IN ('pending', 'approved')""",
                (request_id,),
            )
            if any(
                row["volunteer_label"].strip().casefold()
                == row["current_label"].strip().casefold()
                for row in active
            ):
                raise DecisionError(
                    "This volunteer already has an active request for this shift."
                )
        elif record["status"] != "pending":
            raise DecisionError(
                f"Request #{request_id} is already {STATUS_LABELS[record['status']].lower()}. Move it to pending before changing the decision."
            )
        if target_status == "approved":
            approved = db.execute(
                "SELECT COUNT(*) FROM volunteer_requests WHERE shift_id = ? AND status = 'approved'",
                (record["shift_id"],),
            ).fetchone()[0]
            if approved >= record["maximum_capacity"] and not overbook:
                raise DecisionError(
                    f"Shift full. Request #{request_id} is still pending review."
                )
        db.execute(
            "UPDATE volunteer_requests SET status = ? WHERE id = ?",
            (target_status, request_id),
        )
        db.execute(
            "INSERT INTO request_status_history (request_id, from_status, to_status) VALUES (?, ?, ?)",
            (request_id, record["status"], target_status),
        )
