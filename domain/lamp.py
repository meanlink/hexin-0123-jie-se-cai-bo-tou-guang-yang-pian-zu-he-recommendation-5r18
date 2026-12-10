"""台架校灯."""
import json

from runtime.errors import BusinessError


def get(conn, record_id):
    if type(record_id) is not str or not record_id:
        raise BusinessError("Missing record ID", 400, code="input")
    row = conn.execute(
        "SELECT * FROM reference_lamps WHERE record_id=?",
        (record_id,),
    ).fetchone()
    if row is None:
        raise BusinessError("Unknown 台架校灯", 404, code="not_found")
    return dict(row)


def list_records(conn, body, role):
    limit = body.get("limit", 25)
    after = body.get("after", "")
    if type(limit) is not int or not 1 <= limit <= 100:
        raise BusinessError("limit must be an integer between 1 and 100", 400, code="input")
    if type(after) is not str or len(after) > 64:
        raise BusinessError("after must be a record ID", 400, code="input")
    criterion = body.get('kelvin')
    if 'kelvin' in body:
        if type(criterion) is not int:
            raise BusinessError("kelvin has an invalid value for its filter", 400, code="input")
        rows = conn.execute('SELECT * FROM reference_lamps WHERE "kelvin"=? AND record_id>? ORDER BY record_id LIMIT ?', (criterion, after, limit + 1)).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM reference_lamps WHERE record_id>? ORDER BY record_id LIMIT ?",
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
        "SELECT revision,snapshot,recorded_at FROM reference_lamps_revisions "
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
    kelvin = body.get('kelvin')
    if type(kelvin) is not int or not 1000 <= kelvin <= 10000:
        raise BusinessError("kelvin must be an integer in 1000–10000", 400, code="input")
    illuminance = body.get('illuminance')
    if type(illuminance) is not int or not 20 <= illuminance <= 10000:
        raise BusinessError("illuminance must be an integer in 20–10000", 400, code="input")
    cert_day = body.get('cert_day')
    if type(cert_day) is not int or not 1 <= cert_day <= 50000:
        raise BusinessError("cert_day must be an integer in 1–50000", 400, code="input")
    state = body.get('state')
    if state not in ('verified', 'expired'):
        raise BusinessError("state is outside its supported vocabulary", 400, code="input")
    values = dict(kelvin=kelvin, illuminance=illuminance, cert_day=cert_day, state=state)
    previous = conn.execute("SELECT * FROM reference_lamps WHERE record_id=?", (record_id,)).fetchone()
    if previous:
        if any(previous[key] != value for key, value in values.items()):
            raise BusinessError("Record ID already identifies different data", code="duplicate")
        return dict(previous)
    validate(conn, values)
    conn.execute(
        'INSERT INTO reference_lamps ("record_id", "kelvin", "illuminance", "cert_day", "state") VALUES (?, ?, ?, ?, ?)',
        (record_id, kelvin, illuminance, cert_day, state),
    )
    return get(conn, record_id)


def validate(conn,value):
    if value['state'] != 'verified':
        raise BusinessError('Calibration certificate is not verified',422,code='state')
    if value['illuminance']<100 and value['kelvin']>5500:
        raise BusinessError('This calibration range is unstable',422,code='baseline')

def at_day(conn,record_id,day):
    lamp = get(conn,record_id)
    age = day-lamp['cert_day']
    if lamp['state']!='verified' or age<0 or age>30:
        raise BusinessError('Light reference is not valid on that day',409,code='lamp_expired')
    return lamp

def calibration(conn,body,role):
    day = body.get('day')
    if type(day) is not int:
        raise BusinessError('Calibration day is required',400,code='input')
    current = at_day(conn,body.get('record_id'),day)
    return {'illuminance':current['illuminance'],'age':day-current['cert_day'],'revision':current['revision']}


def change(conn, body, role):
    current = get(conn, body.get('record_id'))
    revision = body.get('expected')
    if type(revision) is not int or revision != current['revision']:
        raise BusinessError('Source revision does not match', code='stale')
    if current['state'] == 'expired':
        return current
    if current['state'] != 'verified':
        raise BusinessError('This state does not allow the transition', code='state')
    conn.execute('UPDATE reference_lamps SET state=?,revision=revision+1 WHERE record_id=?',
                 ('expired', current['record_id']))
    return get(conn, current['record_id'])
