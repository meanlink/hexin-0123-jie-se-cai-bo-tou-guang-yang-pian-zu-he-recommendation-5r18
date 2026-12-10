CREATE TABLE glass_panes (
    record_id TEXT PRIMARY KEY CHECK (length(trim(record_id)) BETWEEN 1 AND 64),
    revision INTEGER NOT NULL DEFAULT 1 CHECK (revision >= 1),
    "lot" TEXT CHECK (length(trim(lot)) BETWEEN 3 AND 16) NOT NULL,
    "glass_code" TEXT CHECK (length(trim(glass_code)) BETWEEN 3 AND 20) NOT NULL,
    "width" INTEGER CHECK ("width" BETWEEN 8 AND 300) NOT NULL,
    "chipping" INTEGER CHECK ("chipping" BETWEEN 0 AND 50) NOT NULL,
    "state" TEXT CHECK ("state" IN ('ready', 'retired')) NOT NULL
);
CREATE INDEX glass_panes_by_lot
    ON glass_panes ("lot", record_id);

CREATE TABLE glass_panes_revisions (
    record_id TEXT NOT NULL REFERENCES glass_panes(record_id),
    revision INTEGER NOT NULL CHECK(revision >= 1),
    snapshot TEXT NOT NULL CHECK(json_valid(snapshot)),
    recorded_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY(record_id, revision)
);
CREATE TRIGGER glass_panes_capture_insert
AFTER INSERT ON glass_panes
BEGIN
    INSERT INTO glass_panes_revisions (record_id, revision, snapshot)
    VALUES (new.record_id, new.revision, json_object('lot', new."lot", 'glass_code', new."glass_code", 'width', new."width", 'chipping', new."chipping", 'state', new."state"));
END;
CREATE TRIGGER glass_panes_capture_revision
AFTER UPDATE ON glass_panes
BEGIN
    SELECT CASE WHEN old.record_id != new.record_id OR new.revision != old.revision + 1
                THEN RAISE(ABORT, 'A revised record must keep its identity and advance one revision') END;
    INSERT INTO glass_panes_revisions (record_id, revision, snapshot)
    VALUES (new.record_id, new.revision, json_object('lot', new."lot", 'glass_code', new."glass_code", 'width', new."width", 'chipping', new."chipping", 'state', new."state"));
END;
