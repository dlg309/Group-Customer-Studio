"""Local fixtures for Member B, pending integration with the team store."""

from contextlib import closing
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
        for label, shift_id in [("Finch", 1), ("Puffin", 1), ("Tern", 1), ("Heron", 2)]:
            row = db.execute(
                "INSERT INTO volunteer_requests (volunteer_label, shift_id) VALUES (?, ?)",
                (label, shift_id),
            )
            db.execute(
                "INSERT INTO request_status_history (request_id, to_status) VALUES (?, 'pending')",
                (row.lastrowid,),
            )
        return True
