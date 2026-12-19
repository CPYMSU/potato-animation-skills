"""Match a person's offline notes to the original audit. Output a repair list only."""
import argparse
import json
from pathlib import Path
from urllib.parse import urlencode

from audit import review_identity, unique_fields


def need(ok, message):
    if not ok:
        raise ValueError(message)


def unpack(parts, first, last):
    need(isinstance(parts, list), 'expected a list of inclusive ranges')
    previous = first - 1
    for pair in parts:
        need(isinstance(pair, list) and len(pair) == 2 and
             all(type(n) is int for n in pair), 'invalid range')
        a, b = pair
        need(previous < a <= b <= last, 'unsorted, overlapping or out-of-cut ranges')
        previous = b
    return parts


def prepare(audit, feedback):
    """Only read the supplied data. Never follow media paths or act on note text."""
    need(isinstance(audit, dict) and isinstance(feedback, dict), 'expected JSON objects')
    rows = audit['frames']
    need(rows and feedback['schema'] == 'potato-human-review/1', 'unsupported review')
    first, last = rows[0]['frame'], rows[-1]['frame']
    need(all(row['frame'] == first + i for i, row in enumerate(rows)), 'nonconsecutive audit')
    need(audit['status'] == 'REVIEW_REQUIRED' and
         review_identity(audit) == audit['review_id'] == feedback['review_id'] and
         feedback['frames'] == [first, last] and feedback['fps'] == audit['fps'] and
         feedback['size'] == audit['size'] and feedback['label'] == audit['label'],
         'wrong review version, use the original audit and its matching notes')
    checks = {r['id'] for r in audit['checks']}
    need(isinstance(feedback['notes'], list), 'expected a list of notes')
    tasks = []
    for note in feedback['notes']:
        n, point, text = note['frame'], note['point'], note['text']
        spans = unpack(note['ranges'], first, last)
        need(type(n) is int and any(a <= n <= b for a, b in spans), 'anchor outside report')
        need(point is None or (isinstance(point, list) and len(point) == 2 and
                              all(type(v) is int and 0 <= v < limit
                                  for v, limit in zip(point, audit['size']))), 'point outside frame')
        need(isinstance(text, str) and text.strip() and len(text) <= 2400, 'empty or long note')
        mode, check = note['view'], note['check']
        need(check == '' or check in checks, 'unknown crop')
        row = rows[n - first]
        need(mode in ('single', 'prev', 'next', 'before', 'ref', 'diff'), 'unknown view')
        if mode == 'before':
            need('before_sha256' in row, 'missing earlier image')
        if mode in ('ref', 'diff'):
            need(any(c['id'] == check and 'reference_sha256' in c for c in row['checks']),
                 'missing comparison')
        if mode in ('prev', 'next'):
            need(n > first if mode == 'prev' else n < last, 'missing neighbor')
        url = 'index.html#' + urlencode(dict(frame=n, check=check, zoom='fit', view=mode))
        tasks.append(dict(frame=n, ranges=spans, point=point, text=text, view=mode, check=check,
                          frame_sha256=row['sha256'], open_in_review=url,
                          context_candidates=[[max(first, a-4), min(last, b+4)] for a, b in spans]))
    # Recorded coverage, machine warnings and human complaints are different evidence.
    return dict(status='REVIEW_REQUIRED', review_id=audit['review_id'], label=audit['label'],
                size=audit['size'], fps=audit['fps'], frames=[first, last],
                reported_seen=unpack(feedback['seen'], first, last), issues=tasks)


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'), object_pairs_hook=unique_fields)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('audit', 'notes', 'output'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    try:
        result = prepare(read(args.audit), read(args.notes))
        blob = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + '\n'
        with args.output.open('xb') as output:
            output.write(blob.encode('utf8'))
    except (KeyError, ValueError, OSError, TypeError, IndexError) as exc:
        parser.error(str(exc))
    print('REVIEW_REQUIRED', len(result['issues']), 'issues')


if __name__ == '__main__':
    main()
