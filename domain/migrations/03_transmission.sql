CREATE TABLE transmissions (
    record_id TEXT PRIMARY KEY CHECK (length(trim(record_id)) BETWEEN 1 AND 64),
    revision INTEGER NOT NULL DEFAULT 1 CHECK (revision >= 1),
    "sample" TEXT REFERENCES glass_panes(record_id) NOT NULL,
    "lamp" TEXT REFERENCES reference_lamps(record_id) NOT NULL,
    "lux" INTEGER CHECK ("lux" BETWEEN 1 AND 10000) NOT NULL,
    "kelvin" INTEGER CHECK ("kelvin" BETWEEN 1000 AND 10000) NOT NULL,
    "observed_day" INTEGER CHECK ("observed_day" BETWEEN 1 AND 50000) NOT NULL
);
CREATE INDEX transmissions_by_sample
    ON transmissions ("sample", record_id);

CREATE TABLE transmissions_revisions (
    record_id TEXT NOT NULL REFERENCES transmissions(record_id),
    revision INTEGER NOT NULL CHECK(revision >= 1),
    snapshot TEXT NOT NULL CHECK(json_valid(snapshot)),
    recorded_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY(record_id, revision)
);
CREATE TRIGGER transmissions_capture_insert
AFTER INSERT ON transmissions
BEGIN
    INSERT INTO transmissions_revisions (record_id, revision, snapshot)
    VALUES (new.record_id, new.revision, json_object('sample', new."sample", 'lamp', new."lamp", 'lux', new."lux", 'kelvin', new."kelvin", 'observed_day', new."observed_day"));
END;
CREATE TRIGGER transmissions_capture_revision
AFTER UPDATE ON transmissions
BEGIN
    SELECT CASE WHEN old.record_id != new.record_id OR new.revision != old.revision + 1
                THEN RAISE(ABORT, 'A revised record must keep its identity and advance one revision') END;
    INSERT INTO transmissions_revisions (record_id, revision, snapshot)
    VALUES (new.record_id, new.revision, json_object('sample', new."sample", 'lamp', new."lamp", 'lux', new."lux", 'kelvin', new."kelvin", 'observed_day', new."observed_day"));
END;
