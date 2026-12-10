CREATE TABLE reference_lamps (
    record_id TEXT PRIMARY KEY CHECK (length(trim(record_id)) BETWEEN 1 AND 64),
    revision INTEGER NOT NULL DEFAULT 1 CHECK (revision >= 1),
    "kelvin" INTEGER CHECK ("kelvin" BETWEEN 1000 AND 10000) NOT NULL,
    "illuminance" INTEGER CHECK ("illuminance" BETWEEN 20 AND 10000) NOT NULL,
    "cert_day" INTEGER CHECK ("cert_day" BETWEEN 1 AND 50000) NOT NULL,
    "state" TEXT CHECK ("state" IN ('verified', 'expired')) NOT NULL
);
CREATE INDEX reference_lamps_by_kelvin
    ON reference_lamps ("kelvin", record_id);

CREATE TABLE reference_lamps_revisions (
    record_id TEXT NOT NULL REFERENCES reference_lamps(record_id),
    revision INTEGER NOT NULL CHECK(revision >= 1),
    snapshot TEXT NOT NULL CHECK(json_valid(snapshot)),
    recorded_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY(record_id, revision)
);
CREATE TRIGGER reference_lamps_capture_insert
AFTER INSERT ON reference_lamps
BEGIN
    INSERT INTO reference_lamps_revisions (record_id, revision, snapshot)
    VALUES (new.record_id, new.revision, json_object('kelvin', new."kelvin", 'illuminance', new."illuminance", 'cert_day', new."cert_day", 'state', new."state"));
END;
CREATE TRIGGER reference_lamps_capture_revision
AFTER UPDATE ON reference_lamps
BEGIN
    SELECT CASE WHEN old.record_id != new.record_id OR new.revision != old.revision + 1
                THEN RAISE(ABORT, 'A revised record must keep its identity and advance one revision') END;
    INSERT INTO reference_lamps_revisions (record_id, revision, snapshot)
    VALUES (new.record_id, new.revision, json_object('kelvin', new."kelvin", 'illuminance', new."illuminance", 'cert_day', new."cert_day", 'state', new."state"));
END;
