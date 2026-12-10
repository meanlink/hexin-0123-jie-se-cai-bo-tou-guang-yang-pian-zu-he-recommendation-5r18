CREATE TABLE trial_boards (
    record_id TEXT PRIMARY KEY CHECK (length(trim(record_id)) BETWEEN 1 AND 64),
    revision INTEGER NOT NULL DEFAULT 1 CHECK (revision >= 1),
    "spec" TEXT REFERENCES window_openings(record_id) NOT NULL,
    "lamp" TEXT REFERENCES reference_lamps(record_id) NOT NULL,
    "observation_day" INTEGER CHECK ("observation_day" BETWEEN 1 AND 50000) NOT NULL,
    "limit" INTEGER CHECK ("limit" BETWEEN 1 AND 12) NOT NULL
);
CREATE INDEX trial_boards_by_spec
    ON trial_boards ("spec", record_id);

CREATE TABLE trial_boards_revisions (
    record_id TEXT NOT NULL REFERENCES trial_boards(record_id),
    revision INTEGER NOT NULL CHECK(revision >= 1),
    snapshot TEXT NOT NULL CHECK(json_valid(snapshot)),
    recorded_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY(record_id, revision)
);
CREATE TRIGGER trial_boards_capture_insert
AFTER INSERT ON trial_boards
BEGIN
    INSERT INTO trial_boards_revisions (record_id, revision, snapshot)
    VALUES (new.record_id, new.revision, json_object('spec', new."spec", 'lamp', new."lamp", 'observation_day', new."observation_day", 'limit', new."limit"));
END;
CREATE TRIGGER trial_boards_capture_revision
AFTER UPDATE ON trial_boards
BEGIN
    SELECT CASE WHEN old.record_id != new.record_id OR new.revision != old.revision + 1
                THEN RAISE(ABORT, 'A revised record must keep its identity and advance one revision') END;
    INSERT INTO trial_boards_revisions (record_id, revision, snapshot)
    VALUES (new.record_id, new.revision, json_object('spec', new."spec", 'lamp', new."lamp", 'observation_day', new."observation_day", 'limit', new."limit"));
END;
