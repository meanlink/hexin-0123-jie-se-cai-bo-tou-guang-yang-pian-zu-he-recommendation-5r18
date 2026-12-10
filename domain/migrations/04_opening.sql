CREATE TABLE window_openings (
    record_id TEXT PRIMARY KEY CHECK (length(trim(record_id)) BETWEEN 1 AND 64),
    revision INTEGER NOT NULL DEFAULT 1 CHECK (revision >= 1),
    "left" INTEGER CHECK ("left" BETWEEN 1000 AND 10000) NOT NULL,
    "right" INTEGER CHECK ("right" BETWEEN 1000 AND 10000) NOT NULL,
    "min_ppm" INTEGER CHECK ("min_ppm" BETWEEN 1 AND 1000) NOT NULL,
    "max_ppm" INTEGER CHECK ("max_ppm" BETWEEN 1 AND 1000) NOT NULL,
    "gap" INTEGER CHECK ("gap" BETWEEN 1 AND 30) NOT NULL,
    "opening" INTEGER CHECK ("opening" BETWEEN 10 AND 300) NOT NULL,
    "max_delta" INTEGER CHECK ("max_delta" BETWEEN 1 AND 3000) NOT NULL
);
CREATE INDEX window_openings_by_left
    ON window_openings ("left", record_id);

CREATE TABLE window_openings_revisions (
    record_id TEXT NOT NULL REFERENCES window_openings(record_id),
    revision INTEGER NOT NULL CHECK(revision >= 1),
    snapshot TEXT NOT NULL CHECK(json_valid(snapshot)),
    recorded_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY(record_id, revision)
);
CREATE TRIGGER window_openings_capture_insert
AFTER INSERT ON window_openings
BEGIN
    INSERT INTO window_openings_revisions (record_id, revision, snapshot)
    VALUES (new.record_id, new.revision, json_object('left', new."left", 'right', new."right", 'min_ppm', new."min_ppm", 'max_ppm', new."max_ppm", 'gap', new."gap", 'opening', new."opening", 'max_delta', new."max_delta"));
END;
CREATE TRIGGER window_openings_capture_revision
AFTER UPDATE ON window_openings
BEGIN
    SELECT CASE WHEN old.record_id != new.record_id OR new.revision != old.revision + 1
                THEN RAISE(ABORT, 'A revised record must keep its identity and advance one revision') END;
    INSERT INTO window_openings_revisions (record_id, revision, snapshot)
    VALUES (new.record_id, new.revision, json_object('left', new."left", 'right', new."right", 'min_ppm', new."min_ppm", 'max_ppm', new."max_ppm", 'gap', new."gap", 'opening', new."opening", 'max_delta', new."max_delta"));
END;
