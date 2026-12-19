"""One record per shot, including the cut into it. No model or network required."""
import hashlib
import json

FIELDS = ('purpose', 'cause', 'staging', 'performance', 'timing', 'assets')
CUTS = ('continuous', 'ellipsis', 'parallel', 'memory', 'return', 'montage', 'excerpt')
UNKNOWN = {'?', '-', '...', '…', 'todo', 'tbd', 'pending', 'ok', 'pass', '待定', '待查', '同上', '無'}


def filled(value):
    return isinstance(value, str) and value.strip().lower() not in UNKNOWN | {''}


def digest(value):
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    return hashlib.sha256(raw.encode()).hexdigest()


def template(boards):
    """Boards are already validated. Keep chapter-local IDs and clocks separate."""
    result = []
    previous, prev_hash = None, None
    seen = set()
    for number, board in enumerate(boards, 1):
        events = {e['id']: e for e in board['events']}
        common = {k: v for k, v in board.items() if k not in ('shots', 'events', 'lines')}
        for shot in board['shots']:
            sid = f"{number}/{shot['id']}"
            a, b = shot['frames']
            lines = [l for l in board['lines'] if l['frames'][0] <= b and l['frames'][1] >= a]
            visible = {who for beat in shot['beats'] for who in beat['visible']}
            arrivals = {who: '' for who in sorted(visible - seen)}
            seen = visible
            current = digest([common, shot, [events[x['id']] for x in shot['beats']], lines])
            result.append(dict(id=sid, previous=previous, version=digest([prev_hash, current]),
                               cut='opening' if previous is None else '', evidence='',
                               start={'place': '', 'time': '', 'axis': '', 'danger': ''},
                               end={'place': '', 'time': '', 'axis': '', 'danger': ''},
                               bridges={}, arrivals=arrivals, dialogue={l['id']: '' for l in lines},
                               status='pending', fix='', **dict.fromkeys(FIELDS, '')))
            previous, prev_hash = sid, current
    return result


def audit(boards, review):
    expected = template(boards)
    if not isinstance(review, list) or not all(isinstance(x, dict) for x in review):
        return ['P0 review: expected an ordered array of shots']
    issues = []
    if [x.get('id') for x in review] != [x['id'] for x in expected]:
        issues.append('P0 coverage: restore every shot once in playback order')
    reviews = {r['id']: r for r in review if isinstance(r.get('id'), str)}
    last = {}
    boundaries = {}
    for i, board in enumerate(boards[1:], 1):
        boundaries[f"{i+1}/{board['shots'][0]['id']}"] = (boards[i-1]['end_state'], board['initial'])
    for spec in expected:
        sid = spec['id']
        row = reviews.get(sid, {})
        cut = row.get('cut')
        tag = f"{spec['previous'] or 'START'} → {sid}"

        def block(message):
            issues.append('P0 ' + tag + ' · ' + message)

        if not row:
            block('missing shot review')
            last = {}
            continue
        if any(k not in row or row[k] != spec[k] for k in ('previous', 'version')):
            block('stale board or previous shot, re-read the cut')
        if cut not in (CUTS if spec['previous'] else ('opening',)):
            block('invalid cut')
        for key in (*FIELDS, 'evidence'):
            if not filled(row.get(key)):
                block('missing ' + key)
        arrivals = row.get('arrivals')
        if (not isinstance(arrivals, dict) or arrivals.keys() != spec['arrivals'].keys()
                or not all(filled(v) for v in arrivals.values())):
            block('explain first or returning appearance: ' + ', '.join(spec['arrivals']))
        lines = row.get('dialogue')
        if (not isinstance(lines, dict) or lines.keys() != spec['dialogue'].keys()
                or not all(filled(v) for v in lines.values())):
            block('review each overlapping line and its listener')
        status = row.get('status')
        if status not in ('clear', 'intentional', 'advisory'):
            block(str(status) + ' · ' + str(row.get('fix') or 'record the smallest repair'))
        elif status != 'clear' and not filled(row.get('fix')):
            block('explain the exception or proposed edit')
        start, end, bridges = (row.get(k) for k in ('start', 'end', 'bridges'))
        if not all(isinstance(m, dict) and all(filled(k) and filled(v) for k, v in m.items())
                   for m in (start, end, bridges)):
            block('fill state values and bridge evidence')
            last = {}
            continue
        if not spec['start'].keys() <= start.keys() or not start.keys() <= end.keys():
            block('missing place/time/axis/danger or dropped state within shot')
        if sid in boundaries:
            prior, incoming = boundaries[sid]
            for k, value in prior.items():
                if incoming.get(k) != value and 'board.' + k not in bridges:
                    block(f'chapter handoff board.{k}: {value} → {incoming.get(k, "unset")}')
        for k in last.keys() - start.keys():
            block('dropped state ' + k + ' (retain offscreen state)')
        for k in last.keys() & start.keys():
            if last[k] != start[k]:
                if cut == 'continuous' and k in ('place', 'time'):
                    block('continuous cut changed ' + k)
                if k not in bridges:
                    block(f'{k}: {last[k]} → {start[k]} needs evidence')
        for k in end:
            if start.get(k) != end[k] and 'in.' + k not in bridges:
                block('show the change within the shot: in.' + k)
        if ((start.get('danger') != 'safe' or end.get('danger') != 'safe'
             or last.get('danger', 'safe') != 'safe') and not filled(row.get('pressure'))):
            block('account for ongoing danger during dialogue, action or recall')
        last = end
    return issues


def run(boards, review):
    issues = audit(boards, review)
    print(f"PATH {len(boards)} boards / {sum(len(b['shots']) for b in boards)} shots")
    for spec in template(boards):
        chapter, name = spec['id'].split('/', 1)
        board = boards[int(chapter)-1]
        shot = next(x for x in board['shots'] if x['id'] == name)
        a, b = shot['frames']
        seconds = (b-a+1) / board['fps']
        print(f"{spec['previous'] or 'START'} → {spec['id']} | {a}-{b} | {seconds:.2f}s | "
              f"{len(shot['beats'])} beats | {shot['first']} → {shot['last']}")
    for row in review if isinstance(review, list) else []:
        if isinstance(row, dict) and row.get('status') in ('intentional', 'advisory'):
            print(f"{row.get('status')} {row.get('id')} · {row.get('fix')}")
    for issue in issues:
        print(issue)
    return issues
