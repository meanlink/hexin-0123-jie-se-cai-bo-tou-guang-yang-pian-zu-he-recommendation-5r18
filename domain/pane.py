"""玻材样片."""
import json

from runtime.errors import BusinessError


def get(conn, record_id):
    if type(record_id) is not str or not record_id:
        raise BusinessError("Missing record ID", 400, code="input")
    row = conn.execute(
        "SELECT * FROM glass_panes WHERE record_id=?",
        (record_id,),
    ).fetchone()
    if row is None:
        raise BusinessError("Unknown 玻材样片", 404, code="not_found")
    return dict(row)


def list_records(conn, body, role):
    limit = body.get("limit", 25)
    after = body.get("after", "")
    if type(limit) is not int or not 1 <= limit <= 100:
        raise BusinessError("limit must be an integer between 1 and 100", 400, code="input")
    if type(after) is not str or len(after) > 64:
        raise BusinessError("after must be a record ID", 400, code="input")
    criterion = body.get('lot')
    if 'lot' in body:
        if type(criterion) is not str:
            raise BusinessError("lot has an invalid value for its filter", 400, code="input")
        rows = conn.execute('SELECT * FROM glass_panes WHERE "lot"=? AND record_id>? ORDER BY record_id LIMIT ?', (criterion, after, limit + 1)).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM glass_panes WHERE record_id>? ORDER BY record_id LIMIT ?",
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
        "SELECT revision,snapshot,recorded_at FROM glass_panes_revisions "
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
    if type(body.get('lot')) is not str:
        raise BusinessError("lot must be text", 400, code="input")
    lot = body['lot'].strip()
    if not 3 <= len(lot) <= 16:
        raise BusinessError("lot length outside 3–16", 400, code="input")
    if type(body.get('glass_code')) is not str:
        raise BusinessError("glass_code must be text", 400, code="input")
    glass_code = body['glass_code'].strip()
    if not 3 <= len(glass_code) <= 20:
        raise BusinessError("glass_code length outside 3–20", 400, code="input")
    width = body.get('width')
    if type(width) is not int or not 8 <= width <= 300:
        raise BusinessError("width must be an integer in 8–300", 400, code="input")
    chipping = body.get('chipping')
    if type(chipping) is not int or not 0 <= chipping <= 50:
        raise BusinessError("chipping must be an integer in 0–50", 400, code="input")
    state = body.get('state')
    if state not in ('ready', 'retired'):
        raise BusinessError("state is outside its supported vocabulary", 400, code="input")
    values = dict(lot=lot, glass_code=glass_code, width=width, chipping=chipping, state=state)
    previous = conn.execute("SELECT * FROM glass_panes WHERE record_id=?", (record_id,)).fetchone()
    if previous:
        if any(previous[key] != value for key, value in values.items()):
            raise BusinessError("Record ID already identifies different data", code="duplicate")
        return dict(previous)
    validate(conn, values)
    conn.execute(
        'INSERT INTO glass_panes ("record_id", "lot", "glass_code", "width", "chipping", "state") VALUES (?, ?, ?, ?, ?, ?)',
        (record_id, lot, glass_code, width, chipping, state),
    )
    return get(conn, record_id)


def validate(conn,value):
    if value['state']!='ready':
        raise BusinessError('Only available panes enter catalog',422,code='state')
    if 2*value['chipping']>=value['width']:
        raise BusinessError('Chipping leaves no usable width',422,code='chip')

def machining(conn,body,role):
    pane = get(conn,body.get('record_id'))
    if pane['state'] != 'ready':
        return {'usable_mm':0,'reason':'retired','revision':pane['revision']}
    return {'usable_mm':pane['width']-2*pane['chipping'],'revision':pane['revision']}


def change(conn, body, role):
    current = get(conn, body.get('record_id'))
    revision = body.get('expected')
    if type(revision) is not int or revision != current['revision']:
        raise BusinessError('Source revision does not match', code='stale')
    if current['state'] == 'retired':
        return current
    if current['state'] != 'ready':
        raise BusinessError('This state does not allow the transition', code='state')
    conn.execute('UPDATE glass_panes SET state=?,revision=revision+1 WHERE record_id=?',
                 ('retired', current['record_id']))
    return get(conn, current['record_id'])
