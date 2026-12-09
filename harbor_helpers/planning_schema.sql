CREATE TABLE IF NOT EXISTS staffing_preferences (
    shift_id INTEGER PRIMARY KEY REFERENCES shifts(id),
    required_coverage INTEGER NOT NULL,
    priority TEXT NOT NULL CHECK (priority IN ('oldest','newest'))
);
CREATE TABLE IF NOT EXISTS planning_volunteers (
    owner TEXT PRIMARY KEY,
    preferences TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS planning_requests (
    request_id INTEGER PRIMARY KEY REFERENCES volunteer_requests(id),
    owner TEXT NOT NULL,
    proposed_shift INTEGER REFERENCES shifts(id),
    withdrawn INTEGER NOT NULL DEFAULT 0,
    replacement INTEGER REFERENCES volunteer_requests(id)
);
CREATE TABLE IF NOT EXISTS planning_history (
    id INTEGER PRIMARY KEY,
    request_id INTEGER NOT NULL REFERENCES planning_requests(request_id),
    action TEXT NOT NULL,
    shift_id INTEGER REFERENCES shifts(id),
    changed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TRIGGER IF NOT EXISTS close_proposal_after_decision
AFTER UPDATE OF status ON volunteer_requests
WHEN NEW.status <> OLD.status AND EXISTS (
    SELECT 1 FROM planning_requests WHERE request_id = NEW.id AND proposed_shift IS NOT NULL
)
BEGIN
    INSERT INTO planning_history (request_id, action, shift_id)
    SELECT NEW.id, 'Proposal closed by decision', proposed_shift
    FROM planning_requests WHERE request_id = NEW.id;
    UPDATE planning_requests SET proposed_shift = NULL WHERE request_id = NEW.id;
END;
