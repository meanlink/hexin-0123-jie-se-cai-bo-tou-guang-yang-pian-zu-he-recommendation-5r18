"""试装配板."""
from bisect import insort
import json

from runtime.errors import BusinessError


def get(conn, record_id):
    if type(record_id) is not str or not record_id:
        raise BusinessError("Missing record ID", 400, code="input")
    row = conn.execute(
        "SELECT * FROM trial_boards WHERE record_id=?",
        (record_id,),
    ).fetchone()
    if row is None:
        raise BusinessError("Unknown 试装配板", 404, code="not_found")
    return dict(row)


def list_records(conn, body, role):
    limit = body.get("limit", 25)
    after = body.get("after", "")
    if type(limit) is not int or not 1 <= limit <= 100:
        raise BusinessError("limit must be an integer between 1 and 100", 400, code="input")
    if type(after) is not str or len(after) > 64:
        raise BusinessError("after must be a record ID", 400, code="input")
    criterion = body.get('spec')
    if 'spec' in body:
        if type(criterion) is not str:
            raise BusinessError("spec has an invalid value for its filter", 400, code="input")
        rows = conn.execute('SELECT * FROM trial_boards WHERE "spec"=? AND record_id>? ORDER BY record_id LIMIT ?', (criterion, after, limit + 1)).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM trial_boards WHERE record_id>? ORDER BY record_id LIMIT ?",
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
        "SELECT revision,snapshot,recorded_at FROM trial_boards_revisions "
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
    spec = body.get('spec')
    if type(spec) is not str or not conn.execute(
        "SELECT 1 FROM window_openings WHERE record_id=?", (spec,),
    ).fetchone():
        raise BusinessError("Unknown spec", 422, code="reference")
    lamp = body.get('lamp')
    if type(lamp) is not str or not conn.execute(
        "SELECT 1 FROM reference_lamps WHERE record_id=?", (lamp,),
    ).fetchone():
        raise BusinessError("Unknown lamp", 422, code="reference")
    observation_day = body.get('observation_day')
    if type(observation_day) is not int or not 1 <= observation_day <= 50000:
        raise BusinessError("observation_day must be an integer in 1–50000", 400, code="input")
    limit = body.get('limit')
    if type(limit) is not int or not 1 <= limit <= 12:
        raise BusinessError("limit must be an integer in 1–12", 400, code="input")
    values = dict(spec=spec, lamp=lamp, observation_day=observation_day, limit=limit)
    previous = conn.execute("SELECT * FROM trial_boards WHERE record_id=?", (record_id,)).fetchone()
    if previous:
        if any(previous[key] != value for key, value in values.items()):
            raise BusinessError("Record ID already identifies different data", code="duplicate")
        return dict(previous)
    validate(conn, values)
    conn.execute(
        'INSERT INTO trial_boards ("record_id", "spec", "lamp", "observation_day", "limit") VALUES (?, ?, ?, ?, ?)',
        (record_id, spec, lamp, observation_day, limit),
    )
    return get(conn, record_id)


from domain import lamp, opening

def validate(conn,value):
    lamp.at_day(conn,value['lamp'],value['observation_day'])

def suggest(conn,body,role):
    ticket = get(conn,body.get('record_id'))
    light = lamp.at_day(conn,ticket['lamp'],ticket['observation_day'])
    frame = opening.get(conn,ticket['spec'])
    rows = conn.execute("""
        SELECT p.*,t.lux,t.kelvin,t.revision AS observation_revision
        FROM glass_panes p JOIN transmissions t ON p.record_id=t.sample
        WHERE p.state='ready' AND t.lamp=? AND t.observed_day<=?
        AND t.observed_day>=? AND NOT EXISTS (
            SELECT 1 FROM transmissions newer WHERE newer.sample=t.sample AND newer.lamp=t.lamp
            AND newer.observed_day<=? AND (newer.observed_day>t.observed_day OR
              (newer.observed_day=t.observed_day AND newer.record_id>t.record_id)))
        """,(light['record_id'],ticket['observation_day'],light['cert_day'],ticket['observation_day']))
    top = []
    for pane in rows:
        margin = opening.margin(frame,pane)
        hue = opening.distance(frame,pane['kelvin'])
        if margin<0 or pane['chipping']>frame['gap'] or hue>frame['max_delta']:
            continue
        if not frame['min_ppm']*light['illuminance']<=pane['lux']*1000<=frame['max_ppm']*light['illuminance']:
            continue
        transmission = pane['lux']*1000//light['illuminance']
        insort(top,(hue,margin,pane['record_id'],transmission,pane['revision'],pane['observation_revision']))
        del top[ticket['limit']:]
    if not top:
        raise BusinessError('No matching panes; measure new stock',code='no_fit')
    return {'trial':[{'pane':key,'worst_delta':hue,'margin':margin,'per_mille':lightness,
                      'pane_revision':revision,'reading_revision':observation}
                     for hue,margin,key,lightness,revision,observation in top],
            'opening_revision':frame['revision'],'calibration_revision':light['revision']}
