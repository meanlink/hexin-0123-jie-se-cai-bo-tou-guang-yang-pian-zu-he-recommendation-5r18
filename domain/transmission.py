"""透光读数."""
import json

from runtime.errors import BusinessError


def get(conn, record_id):
    if type(record_id) is not str or not record_id:
        raise BusinessError("Missing record ID", 400, code="input")
    row = conn.execute(
        "SELECT * FROM transmissions WHERE record_id=?",
        (record_id,),
    ).fetchone()
    if row is None:
        raise BusinessError("Unknown 透光读数", 404, code="not_found")
    return dict(row)


def list_records(conn, body, role):
    limit = body.get("limit", 25)
    after = body.get("after", "")
    if type(limit) is not int or not 1 <= limit <= 100:
        raise BusinessError("limit must be an integer between 1 and 100", 400, code="input")
    if type(after) is not str or len(after) > 64:
        raise BusinessError("after must be a record ID", 400, code="input")
    criterion = body.get('sample')
    if 'sample' in body:
        if type(criterion) is not str:
            raise BusinessError("sample has an invalid value for its filter", 400, code="input")
        rows = conn.execute('SELECT * FROM transmissions WHERE "sample"=? AND record_id>? ORDER BY record_id LIMIT ?', (criterion, after, limit + 1)).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM transmissions WHERE record_id>? ORDER BY record_id LIMIT ?",
            (after, limit + 1),
        ).fetchall()
    return {"items": [dict(row) for row in rows[:limit]],
            "next": rows[limit - 1]["record_id"] if len(rows) > limit else None}


def history(conn, body, role):
    current = get(conn, body.get("record_id"))
    since, limit = body.get("after_revision", 0), body.get("limit", 25)
    if type(since) is not int or not 0 <= since <= current["revision"]:
        raise BusinessError("Revision cursor is out of range", 400, code="input")
    if type(limit) is not int or not 1 <= limit <= 100:
        raise BusinessError("History limit must be in 1–100", 400, code="input")
    rows = conn.execute(
        "SELECT revision,snapshot,recorded_at FROM transmissions_revisions "
        "WHERE record_id=? AND revision>? ORDER BY revision LIMIT ?",
        (current["record_id"], since, limit + 1),
    ).fetchall()
    return {
        "record_id": current["record_id"], "revision": current["revision"],
        "history": [{"revision": row["revision"], "recorded_at": row["recorded_at"],
                      "snapshot": json.loads(row["snapshot"])} for row in rows[:limit]],
        "next_revision": rows[limit - 1]["revision"] if len(rows) > limit else None,
    }


def create(conn, body, role):
    record_id = body.get("record_id")
    if type(record_id) is not str or not 1 <= len(record_id.strip()) <= 64:
        raise BusinessError("record_id must identify the source record", 400, code="input")
    record_id = record_id.strip()
    sample = body.get('sample')
    if type(sample) is not str or not conn.execute(
        "SELECT 1 FROM glass_panes WHERE record_id=?", (sample,),
    ).fetchone():
        raise BusinessError("Unknown sample", 422, code="reference")
    lamp = body.get('lamp')
    if type(lamp) is not str or not conn.execute(
        "SELECT 1 FROM reference_lamps WHERE record_id=?", (lamp,),
    ).fetchone():
        raise BusinessError("Unknown lamp", 422, code="reference")
    lux = body.get('lux')
    if type(lux) is not int or not 1 <= lux <= 10000:
        raise BusinessError("lux must be an integer in 1–10000", 400, code="input")
    kelvin = body.get('kelvin')
    if type(kelvin) is not int or not 1000 <= kelvin <= 10000:
        raise BusinessError("kelvin must be an integer in 1000–10000", 400, code="input")
    observed_day = body.get('observed_day')
    if type(observed_day) is not int or not 1 <= observed_day <= 50000:
        raise BusinessError("observed_day must be an integer in 1–50000", 400, code="input")
    values = dict(sample=sample, lamp=lamp, lux=lux, kelvin=kelvin, observed_day=observed_day)
    previous = conn.execute("SELECT * FROM transmissions WHERE record_id=?", (record_id,)).fetchone()
    if previous:
        if any(previous[key] != value for key, value in values.items()):
            raise BusinessError("Record ID already identifies different data", code="duplicate")
        return dict(previous)
    validate(conn, values)
    conn.execute(
        'INSERT INTO transmissions ("record_id", "sample", "lamp", "lux", "kelvin", "observed_day") VALUES (?, ?, ?, ?, ?, ?)',
        (record_id, sample, lamp, lux, kelvin, observed_day),
    )
    return get(conn, record_id)


from domain import lamp, pane

def validate(conn,value):
    glass = pane.get(conn,value['sample'])
    light = lamp.at_day(conn,value['lamp'],value['observed_day'])
    if glass['state']!='ready':
        raise BusinessError('A retired pane cannot be remeasured',422,code='retired')
    if value['lux']>light['illuminance']:
        raise BusinessError('Measured output exceeds reference',422,code='lux')
    if value['kelvin']>light['kelvin']+1500:
        raise BusinessError('Color temperature exceeds instrument window',422,code='sensor')

def measured(conn,body,role):
    item = get(conn,body.get('record_id'))
    light = lamp.at_day(conn,item['lamp'],item['observed_day'])
    measurement = item['lux']*1000//light['illuminance']
    return {'per_mille':measurement,'kelvin':item['kelvin'],'lamp_revision':light['revision']}
