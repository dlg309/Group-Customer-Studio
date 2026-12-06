-- Provisional local fixture for the coordinator slice.
CREATE TABLE IF NOT EXISTS shifts (
    id INTEGER PRIMARY KEY,
    label TEXT NOT NULL,
    maximum_capacity INTEGER NOT NULL CHECK (maximum_capacity >= 0)
);
CREATE TABLE IF NOT EXISTS volunteer_requests (
    id INTEGER PRIMARY KEY,
    volunteer_label TEXT NOT NULL CHECK (length(trim(volunteer_label)) BETWEEN 1 AND 40),
    shift_id INTEGER NOT NULL REFERENCES shifts(id),
    status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending','approved','rejected'))
);
CREATE UNIQUE INDEX IF NOT EXISTS active_volunteer_shift
    ON volunteer_requests (lower(trim(volunteer_label)), shift_id)
    WHERE status IN ('pending','approved');
CREATE TABLE IF NOT EXISTS request_status_history (
    id INTEGER PRIMARY KEY,
    request_id INTEGER NOT NULL REFERENCES volunteer_requests(id),
    from_status TEXT,
    to_status TEXT NOT NULL,
    changed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
