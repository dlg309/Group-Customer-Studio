from contextlib import closing
from pathlib import Path

import pytest

from harbor_helpers import create_app


@pytest.fixture
def app(tmp_path):
    app = create_app({"DATABASE": tmp_path / "test.sqlite3", "TESTING": True})
    store = app.extensions["coordinator_store"]
    # A controlled all-pending baseline for transaction and capacity tests.
    with closing(store.connect()) as db, db:
        db.executescript(Path("harbor_helpers/demo_schema.sql").read_text())
        db.executemany(
            "INSERT INTO shifts VALUES (?, ?, 2)",
            [(1, "Pantry packing"), (2, "Garden crew"), (3, "Supply sorting")],
        )
        for label, shift in [("Finch", 1), ("Puffin", 1), ("Tern", 1), ("Heron", 2)]:
            row = db.execute(
                "INSERT INTO volunteer_requests (volunteer_label, shift_id) VALUES (?, ?)",
                (label, shift),
            )
            db.execute(
                "INSERT INTO request_status_history (request_id, to_status) VALUES (?, 'pending')",
                (row.lastrowid,),
            )
    return app


@pytest.fixture
def store(app):
    return app.extensions["coordinator_store"]
