"""Check a single annotated viewing path. Never infer intent from prose."""
import argparse
import json
from pathlib import Path
import sys
import unicodedata


def require(ok, message):
    if not ok:
        raise ValueError(message)


def label(value):
    return isinstance(value, str) and bool(value.strip())


def fields(row, keys, location):
    require(isinstance(row, dict), location)
    for key in keys.split():
        require(label(row.get(key)), f'{location}: missing {key}')


def mapping(row, key):
    d = row.get(key, {})
    require(isinstance(d, dict) and all(label(k) and label(v) for k, v in d.items()), key)
    return d


def check_labels(data, events, learned):
    """Compare first-visible labels with the viewer's knowledge at that instant."""
    def normalized(text):
        return ''.join(unicodedata.normalize('NFKC', text).casefold().split())

    terms = data.get('reveal_terms', {})
    require(isinstance(terms, dict), 'invalid reveal_terms')
    for key, names in terms.items():
        require(key in data.get('not_before', {}), 'no reveal lock for ' + key)
        require(isinstance(names, list) and names and all(label(n) for n in names),
                'invalid terms for ' + key)
    labels = data.get('labels', [])
    require(isinstance(labels, list), 'invalid labels')
    points = {eid: n for n, eid in enumerate(events)}
    seen = set()
    errors = []
    for row in labels:
        fields(row, 'id surface text', 'label')
        name = row['id']
        require(name not in seen, 'duplicate label ' + name)
        seen.add(name)
        at = -1
        if 'after' in row:
            event = row['after']
            require(label(event) and event in points, name + ': unknown visibility event')
            at = points[event]
        keys = row.get('reveals', [])
        require(isinstance(keys, list) and all(label(k) and k in data.get('not_before', {})
                                              for k in keys), name + ': unknown reveal')
        exposed = set(keys)
        text = normalized(row['text'])
        for key, names in terms.items():
            if any(normalized(term) in text for term in names):
                exposed.add(key)
        for key in sorted(exposed):
            if key not in learned or at < learned[key]:
                errors.append(f"{name} ({row['surface']}): label reveals {key} too early")
    return errors


def check(data, board=None):
    fields(data, 'version path', 'story')
    scenes = data.get('scenes')
    require(isinstance(scenes, list) and scenes, 'empty path')
    order = {}
    for i, s in enumerate(scenes):
        fields(s, 'id goal obstacle choice result', f'scene {i+1}')
        require(s['id'] not in order, 'duplicate scene ' + s['id'])
        order[s['id']] = i
    state = mapping(data, 'initial').copy()
    locks = mapping(data, 'not_before')
    for target in locks.values():
        require(target in order, 'unknown reveal scene ' + target)
    errors = []
    events, lines, planted, paid = [], [], set(), set()

    def early(changes, index, where):
        for key, first in locks.items():
            if key in changes:
                require(changes[key] in ('unknown', 'suspect', 'known'), where + ': invalid knowledge ' + key)
            if changes.get(key) == 'known' and index < order[first]:
                errors.append(f'{where}: early reveal {key} before {first}')

    learned = {}
    early(state, -1, 'initial')
    for i, scene in enumerate(scenes):
        sid = scene['id']
        if i:
            link = scene.get('bridge', {})
            if not (isinstance(link, dict) and link.get('from') == scenes[i-1]['id']
                    and link.get('mode') in ('cause', 'parallel', 'ellipsis', 'memory', 'excerpt')
                    and label(link.get('why'))):
                errors.append(f'{sid}: missing bridge from {scenes[i-1]["id"]}')
        beats = scene.get('beats')
        require(isinstance(beats, list) and beats, sid + ': no beats')
        for beat in beats:
            fields(beat, 'id action', sid)
            eid = beat['id']
            require(eid not in events, 'duplicate event ' + eid)
            events.append(eid)
            if 'line' in beat:
                fields(beat, 'line speaker intent', eid)
                require(beat['line'] not in lines, 'duplicate line ' + beat['line'])
                lines.append(beat['line'])
            for key, wanted in mapping(beat, 'need').items():
                if state.get(key) != wanted:
                    errors.append(f'{sid}/{eid}: {key} needs {wanted}, got {state.get(key, "unset")}')
            for field in ('pay', 'plant'):
                if field in beat:
                    fields(beat, field, eid)
                    token = beat[field]
                    if field == 'pay':
                        require(token in planted - paid, eid + ': no open setup ' + token)
                        paid.add(token)
                    else:
                        require(token not in planted, eid + ': duplicate setup ' + token)
                        planted.add(token)
            changes = mapping(beat, 'then')
            early(changes, i, eid)
            for key in locks:
                if changes.get(key) == 'known' and i >= order[locks[key]]:
                    learned.setdefault(key, len(events) - 1)
            state.update(changes)
    errors.extend(check_labels(data, events, learned))
    later = mapping(data, 'defer')
    for key in sorted((planted - paid) ^ set(later)):
        errors.append('unresolved setup or stale deferral ' + key)
    if board is not None:
        for key, ids in [('events', events), ('lines', lines)]:
            require(isinstance(board, dict) and isinstance(board.get(key), list), key)
            for row in board[key]:
                fields(row, 'id', key)
            if ids != [r['id'] for r in board[key]]:
                errors.append('board ID/order mismatch: ' + key)
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('story', type=Path)
    parser.add_argument('--board', type=Path)
    args = parser.parse_args()
    try:
        data = json.loads(args.story.read_bytes())
        board = None
        if args.board:
            board = json.loads(args.board.read_bytes())
            require(isinstance(board, dict), 'invalid board')
        errors = check(data, board)
    except (ValueError, OSError) as exc:
        print('Invalid input:', exc, file=sys.stderr)
        return 2
    if errors:
        print(*errors, sep='\n', file=sys.stderr)
        return 1
    print('Annotated structure only. Review motivation, voice and pacing separately.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
