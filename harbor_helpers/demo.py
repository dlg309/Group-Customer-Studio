"""Local fixtures for Member B, pending integration with the team store."""

from contextlib import closing
from datetime import UTC, datetime, timedelta
from pathlib import Path


def initialize_demo(store):
    with closing(store.connect()) as db, db:
        db.executescript(Path(__file__).with_name("demo_schema.sql").read_text())
        db.execute("BEGIN IMMEDIATE")
        if db.execute("SELECT 1 FROM shifts LIMIT 1").fetchone():
            return False
        db.executemany(
            "INSERT INTO shifts (id, label, maximum_capacity) VALUES (?, ?, 2)",
            [(1, "Pantry packing"), (2, "Garden crew"), (3, "Supply sorting")],
        )
        for label, shift_id, status, age in [
            ("Maya Patel", 1, "approved", 95),
            ("Daniel Kim", 1, "approved", 70),
            ("Maria Kelly", 1, "pending", 12),
            ("Alex Morgan", 2, "approved", 45),
            ("Jordan Ellis", 3, "rejected", 30),
        ]:
            row = db.execute(
                "INSERT INTO volunteer_requests (volunteer_label, shift_id, status) VALUES (?, ?, ?)",
                (label, shift_id, status),
            )
            db.execute(
                "INSERT INTO request_status_history (request_id, to_status, changed_at) VALUES (?, 'pending', ?)",
                (
                    row.lastrowid,
                    (datetime.now(UTC) - timedelta(minutes=age)).strftime(
                        "%Y-%m-%d %H:%M:%S"
                    ),
                ),
            )
            if status != "pending":
                db.execute(
                    "INSERT INTO request_status_history (request_id, from_status, to_status) VALUES (?, 'pending', ?)",
                    (row.lastrowid, status),
                )
        return True


def polish_samples(store):
    """Refresh only known legacy fixtures; preserve IDs, decisions, and history."""
    with closing(store.connect()) as db, db:
        for request_id, old, new in [
            (1, "Finch", "Maya Patel"),
            (2, "Puffin", "Daniel Kim"),
            (3, "Tern", "Maria Kelly"),
            (4, "Heron", "Alex Morgan"),
        ]:
            db.execute(
                "UPDATE volunteer_requests SET volunteer_label = ? WHERE id = ? AND volunteer_label = ?",
                (new, request_id, old),
            )
        if not db.execute(
            "SELECT 1 FROM volunteer_requests WHERE volunteer_label = 'Jordan Ellis' AND shift_id = 3"
        ).fetchone():
            row = db.execute(
                "INSERT INTO volunteer_requests (volunteer_label, shift_id, status) VALUES ('Jordan Ellis', 3, 'rejected')"
            )
            db.execute(
                "INSERT INTO request_status_history (request_id, to_status) VALUES (?, 'pending')",
                (row.lastrowid,),
            )
            db.execute(
                "INSERT INTO request_status_history (request_id, from_status, to_status) VALUES (?, 'pending', 'rejected')",
                (row.lastrowid,),
            )
