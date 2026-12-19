"""Plan controlled trials, assemble complete poses and compare local review records."""
import argparse
from collections import defaultdict
from hashlib import sha256
import json
from io import BytesIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw

from upstream import bounds, build_prompt, visible_chroma_key_leaks

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'potato-action-sheet/scripts'))
from sheet import build, png, require, unique

MODES = ('sheet', 'strips', 'locked')
SUBJECTS = ('bird', 'human', 'quadruped', 'object', 'cloth', 'effect')


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'), object_pairs_hook=unique)


def encode(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)


def digest(data):
    return sha256(data).hexdigest()


def write(path, data):
    with path.open('x', encoding='utf8') as dest:
        dest.write(encode(data) + '\n')


def label(s):
    return isinstance(s, str) and bool(s.strip())


def plan(spec, subject, motion, reference, mode, limit=6, cohort='unknown'):
    require(mode in MODES and subject in SUBJECTS and label(motion), 'trial settings')
    require(type(limit) is int and 2 <= limit <= 8, 'strip limit 2..8')
    require(isinstance(spec, dict), 'invalid action plan')
    for k in ('cols', 'rows', 'gutter', 'fps'):
        require(type(spec.get(k)) is int and spec[k] > 0, k)
    cols, rows = spec['cols'], spec['rows']
    n = cols * rows
    require(2 <= n <= 256 and type(spec.get('loop')) is bool, 'grid or loop')
    require(not spec.get('margin') and not spec.get('gap'), 'use trimmed sheets with no outer gaps')
    for k in ('holds', 'offsets', 'phases'):
        require(isinstance(spec.get(k), list) and len(spec[k]) == n, k)
    require(all(label(x) for x in spec['phases']), 'phases')
    require(all(type(x) is int and 1 <= x <= 600 for x in spec['holds']), 'holds')
    require(all(isinstance(x, list) and len(x) == 2 and all(type(t) is int for t in x)
                for x in spec['offsets']), 'offsets')
    batch = {'sheet': n, 'strips': limit, 'locked': 1}[mode]
    jobs = []
    for start in range(0, n, batch):
        phases = spec['phases'][start:start+batch]
        end = start + len(phases)
        nx, ny = (cols, rows) if mode == 'sheet' else (len(phases), 1)
        prompt = build_prompt(motion, ny, nx, phases, spec['loop'] and len(phases) == n)
        if len(phases) == 1:
            prompt = ('Edit the same locked master. Return ONE complete transparent pose. '
                      'Preserve view, proportions, ground line, lighting and canvas. '
                      + motion + ' / ' + phases[0])
        if start:
            prompt += '\nPrevious pose for continuity only, do not include: ' + spec['phases'][start-1]
        if end == n and spec['loop'] and start:
            prompt += '\nNext pose after the cut: ' + spec['phases'][0]
        jobs.append(dict(first=start+1, last=end, cols=nx, rows=ny, prompt=prompt))
    require(label(cohort), 'cohort')
    case = dict(subject=subject, motion=motion, cohort=cohort, reference=digest(reference.read_bytes()), spec=spec)
    return dict(case=case, case_id=digest(encode(case).encode()), mode=mode, limit=limit, jobs=jobs)


def trial(request, master, images, out, hips=None, chroma=None):
    recipe = read(request)
    case = recipe['case']
    expected = plan(case['spec'], case['subject'], case['motion'], master, recipe['mode'], recipe['limit'], case['cohort'])
    require(encode(expected) == encode(recipe), 'changed master or request, plan again')
    require(not out.exists() and not out.is_symlink(), 'choose a new output directory')
    spec, jobs = case['spec'], recipe['jobs']
    require(len(images) == len(jobs), 'one RGBA image per job in order')
    if chroma is not None:
        require(len(chroma) == 3 and all(type(c) is int and 0 <= c <= 255 for c in chroma), 'RGB')
    records, cells, sizes, problems = [], [], [], []
    pixels = 0
    for f, job in zip(images, jobs):
        raw = f.read_bytes()
        records.append(digest(raw))
        with Image.open(BytesIO(raw)) as header:
            pixels += header.width * header.height
            require(pixels <= 64000000, 'input pixel budget exceeded')
        src = png(raw, ('RGBA',))
        xs, ys = bounds(src.width, job['cols']), bounds(src.height, job['rows'])
        for y, bottom in enumerate(ys[1:]):
            for x, right in enumerate(xs[1:]):
                tile = src.crop((xs[x], ys[y], right, bottom))
                sizes.append(tile.size)
                bbox = tile.getchannel('A').getbbox()
                g = spec['gutter']
                reason = []
                if not bbox:
                    reason.append('empty')
                elif min(bbox[0], bbox[1], tile.width-bbox[2], tile.height-bbox[3]) < g:
                    reason.append('edge')
                if chroma is not None:
                    leaks = visible_chroma_key_leaks(tile, tuple(chroma), 12)
                    if leaks['near']:
                        reason.append(f"key-color candidates: {leaks['near']}")
                if reason:
                    problems.append(dict(cell=len(cells)+1, job=len(records), reasons=reason))
                cells.append(tile)
    w, h = map(max, zip(*sizes))
    require(all(w-x <= 1 and h-y <= 1 for x,y in sizes), 'inconsistent cell sizes, no auto-scaling')
    cols, rows = spec['cols'], spec['rows']
    require(w*h*cols*rows <= 64000000, 'split large jobs before assembly')
    atlas = Image.new('RGBA', (cols*w, rows*h))
    proof = Image.new('RGB', (cols*136, rows*154), '#182638')
    draw = ImageDraw.Draw(proof)
    for i, tile in enumerate(cells):
        x, y = i%cols, i//cols
        atlas.paste(tile, (x*w, y*h))
        tile.thumbnail((128,128))
        proof.paste(tile, (136*x+4,154*y+4), tile.getchannel('A'))
        draw.text((136*x+4,154*y+134), str(i+1), fill='white')
    report = dict(case_id=recipe['case_id'], subject=case['subject'], mode=recipe['mode'],
                  motion=case['motion'], cohort=case['cohort'], cell_size=[w,h],
                  limit=recipe['limit'] if recipe['mode']=='strips' else None, jobs=len(jobs),
                  sources=records, count=len(cells), repair=problems, chroma=chroma,
                  status='BLOCKED', hips='not measured')
    with TemporaryDirectory(dir=out.parent) as tmp:
        folder = Path(tmp)/'result'
        folder.mkdir()
        proof.save(folder/'contact.png')
        atlas.save(folder/'atlas.png')
        write(folder/'plan.json', spec)
        write(folder/'request.json', recipe)
        if not problems:
            try:
                detail = build(folder/'atlas.png', folder/'plan.json', folder/'play', hips=hips)
                report.update(status='HUMAN_REVIEW_PENDING', hips=detail['hip_check'])
            except ValueError as error:
                report['repair'].append(dict(reasons=[str(error)]))
        report['atlas_sha256'] = digest((folder/'atlas.png').read_bytes())
        if report['status'] == 'HUMAN_REVIEW_PENDING':
            report['timeline_sha256'] = digest((folder/'play/timeline.json').read_bytes())
        report['trial_id'] = digest(encode(report).encode())
        write(folder/'report.json', report)
        require(not out.exists() and not out.is_symlink(), 'output changed')
        folder.rename(out)
    return report


def compare(paths):
    groups, seen, accepted = defaultdict(list), set(), defaultdict(list)
    for path in paths:
        report = read(path/'report.json')
        trial_id = report.pop('trial_id')
        require(digest(encode(report).encode()) == trial_id, 'report changed')
        require(digest((path/'atlas.png').read_bytes()) == report['atlas_sha256'], 'atlas changed')
        signature = (report['case_id'], report['atlas_sha256'])
        require(signature not in seen, 'duplicate trial art')
        seen.add(signature)
        if report['status'] == 'HUMAN_REVIEW_PENDING':
            timeline_path = path/'play/timeline.json'
            require(digest(timeline_path.read_bytes()) == report['timeline_sha256'], 'changed timeline')
            timeline = read(timeline_path)
            require(timeline['source_sha256'] == report['atlas_sha256']
                    and len(timeline['cells']) == report['count'], 'wrong playback source')
            for index, cell in enumerate(timeline['cells'], 1):
                frame = path/'play'/f'{index:03}.png'
                require(digest(frame.read_bytes()) == cell['sha256'], 'changed playback frame')
        verdict = 'blocked' if report['status']=='BLOCKED' else 'pending'
        review = path/'review.json'
        if review.exists():
            r = read(review)
            require(verdict == 'pending' and r['trial_id'] == trial_id and label(r['evidence'])
                    and r['verdict'] in ('accepted','rejected'), 'invalid review')
            verdict = r['verdict']
        key = (report['case_id'], report['subject'], report['mode'], report['limit'],
               report['hips'], str(report['chroma']), report['motion'], report['cohort'],
               tuple(report['cell_size']), report['count'])
        if verdict == 'accepted':
            accepted[key].append(trial_id)
        groups[key].append(verdict)
    result = []
    for key, values in groups.items():
        case, subject, mode, limit, hips, chroma, motion, cohort, size, count = key
        counts = {v:values.count(v) for v in ('accepted','rejected','blocked','pending')}
        result.append(dict(case_id=case, subject=subject, mode=mode, limit=limit,
                           hips=hips, chroma=chroma, motion=motion, cohort=cohort, cell_size=size,
                           poses=count, accepted_ids=accepted[key], trials=len(values), **counts))
    return result


def discover(root):
    """Scan only a caller-selected local archive, without following symlinks."""
    require(root.is_dir() and not root.is_symlink(), 'choose a local runs directory')
    found = []
    for report in sorted(root.rglob('report.json')):
        folder = report.parent
        if any((folder/name).is_symlink() for name in
               ('report.json', 'request.json', 'atlas.png', 'review.json', 'play')):
            continue
        if (folder/'request.json').is_file() and (folder/'atlas.png').is_file():
            found.append(folder)
    return found


def transfer(paths, subject):
    """Only propose a pilot. A source result never grants target approval."""
    proposals = []
    for group in compare(paths):
        if not group['accepted']:
            continue
        checks = {
            'human': ['hip continuity', 'foot contact and travel', 'identity and costume'],
            'bird': ['wing roots', 'wingbeat and tail phase'],
            'quadruped': ['four-foot sequence', 'spine and weight transfer'],
            'cloth': ['attachment point', 'lag and folds'],
            'object': ['rigid proportions', 'pivot and occlusion'],
            'effect': ['timing', 'alpha edge and blend against locked plate']
        }
        proposals.append(dict(source=group, target=subject, checks=checks[subject],
                              status='PILOT_REQUIRED'))
    return proposals


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='cmd', required=True)
    a = sub.add_parser('plan')
    a.add_argument('spec', type=Path)
    a.add_argument('master', type=Path)
    a.add_argument('out', type=Path)
    a.add_argument('--mode', choices=MODES, required=True)
    a.add_argument('--subject', choices=SUBJECTS, required=True)
    a.add_argument('--motion', required=True)
    a.add_argument('--cohort', default='unknown')
    a.add_argument('--limit', type=int, default=6)
    b = sub.add_parser('trial')
    for name in ('request','master','out'):
        b.add_argument(name, type=Path)
    b.add_argument('images', type=Path, nargs='+')
    b.add_argument('--hips', type=Path)
    b.add_argument('--chroma', type=int, nargs=3)
    sub.add_parser('compare').add_argument('folders', nargs='+', type=Path)
    t = sub.add_parser('transfer')
    t.add_argument('--target', choices=SUBJECTS, required=True)
    t.add_argument('--archive', type=Path)
    t.add_argument('folders', nargs='*', type=Path)
    a = p.parse_args()
    try:
        if a.cmd == 'plan':
            write(a.out, plan(read(a.spec), a.subject, a.motion, a.master, a.mode, a.limit, a.cohort))
        elif a.cmd == 'trial':
            result = trial(a.request,a.master,a.images,a.out,a.hips,a.chroma)
            print(result['status'],result['trial_id'])
            return int(result['status']=='BLOCKED')
        elif a.cmd == 'transfer':
            require(bool(a.archive) != bool(a.folders), 'select --archive or trial folders')
            print(encode(transfer(discover(a.archive) if a.archive else a.folders, a.target)))
        else:
            print(encode(compare(a.folders)))
    except (ValueError, OSError, KeyError, TypeError, AttributeError, Image.DecompressionBombError) as e:
        p.error(str(e))
    return 0


if __name__ == '__main__':
    sys.exit(main())
