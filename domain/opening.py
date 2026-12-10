"""窗孔约束."""
import json

from runtime.errors import BusinessError


def get(conn, record_id):
    if type(record_id) is not str or not record_id:
        raise BusinessError("Missing record ID", 400, code="input")
    row = conn.execute(
        "SELECT * FROM window_openings WHERE record_id=?",
        (record_id,),
    ).fetchone()
    if row is None:
        raise BusinessError("Unknown 窗孔约束", 404, code="not_found")
    return dict(row)


def list_records(conn, body, role):
    limit = body.get("limit", 25)
    after = body.get("after", "")
    if type(limit) is not int or not 1 <= limit <= 100:
        raise BusinessError("limit must be an integer between 1 and 100", 400, code="input")
    if type(after) is not str or len(after) > 64:
        raise BusinessError("after must be a record ID", 400, code="input")
    criterion = body.get('left')
    if 'left' in body:
        if type(criterion) is not int:
            raise BusinessError("left has an invalid value for its filter", 400, code="input")
        rows = conn.execute('SELECT * FROM window_openings WHERE "left"=? AND record_id>? ORDER BY record_id LIMIT ?', (criterion, after, limit + 1)).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM window_openings WHERE record_id>? ORDER BY record_id LIMIT ?",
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
        "SELECT revision,snapshot,recorded_at FROM window_openings_revisions "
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
    left = body.get('left')
    if type(left) is not int or not 1000 <= left <= 10000:
        raise BusinessError("left must be an integer in 1000–10000", 400, code="input")
    right = body.get('right')
    if type(right) is not int or not 1000 <= right <= 10000:
        raise BusinessError("right must be an integer in 1000–10000", 400, code="input")
    min_ppm = body.get('min_ppm')
    if type(min_ppm) is not int or not 1 <= min_ppm <= 1000:
        raise BusinessError("min_ppm must be an integer in 1–1000", 400, code="input")
    max_ppm = body.get('max_ppm')
    if type(max_ppm) is not int or not 1 <= max_ppm <= 1000:
        raise BusinessError("max_ppm must be an integer in 1–1000", 400, code="input")
    gap = body.get('gap')
    if type(gap) is not int or not 1 <= gap <= 30:
        raise BusinessError("gap must be an integer in 1–30", 400, code="input")
    opening = body.get('opening')
    if type(opening) is not int or not 10 <= opening <= 300:
        raise BusinessError("opening must be an integer in 10–300", 400, code="input")
    max_delta = body.get('max_delta')
    if type(max_delta) is not int or not 1 <= max_delta <= 3000:
        raise BusinessError("max_delta must be an integer in 1–3000", 400, code="input")
    values = dict(left=left, right=right, min_ppm=min_ppm, max_ppm=max_ppm, gap=gap, opening=opening, max_delta=max_delta)
    previous = conn.execute("SELECT * FROM window_openings WHERE record_id=?", (record_id,)).fetchone()
    if previous:
        if any(previous[key] != value for key, value in values.items()):
            raise BusinessError("Record ID already identifies different data", code="duplicate")
        return dict(previous)
    validate(conn, values)
    conn.execute(
        'INSERT INTO window_openings ("record_id", "left", "right", "min_ppm", "max_ppm", "gap", "opening", "max_delta") VALUES (?, ?, ?, ?, ?, ?, ?, ?)',
        (record_id, left, right, min_ppm, max_ppm, gap, opening, max_delta),
    )
    return get(conn, record_id)


def validate(conn,value):
    if value['min_ppm']>value['max_ppm']:
        raise BusinessError('Transmission bounds cross',422,code='band')
    if value['opening']-2*value['gap']<8:
        raise BusinessError('Lead clearance consumes the opening',422,code='opening')
    if abs(value['left']-value['right'])>2*value['max_delta']:
        raise BusinessError('No single color can satisfy both neighbors',422,code='neighbors')

def margin(spec,glass):
    return spec['opening']-2*spec['gap']-glass['width']

def distance(spec,kelvin):
    return max(abs(kelvin-spec['left']),abs(kelvin-spec['right']))

def budget(conn,body,role):
    row = get(conn,body.get('record_id'))
    return {'width_budget':row['opening']-2*row['gap'], 'color_budget':row['max_delta'],
            'transmission_band':[row['min_ppm'],row['max_ppm']]}
