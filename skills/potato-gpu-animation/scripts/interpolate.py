"""One shot, fixed 24 fps. Copy keys exactly and synthesize approved midpoints only."""
import argparse
from contextlib import contextmanager
import hashlib
from io import BytesIO
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import uuid

from PIL import Image
from background import foreground, motion_reviews, lockfile, verify_plate, plate_options


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(p):
    h = hashlib.sha256()
    with p.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def read_json(path):
    def unique(pairs):
        data = dict(pairs)
        require(len(data) == len(pairs), f'{path}: duplicate JSON field')
        return data
    return json.loads(path.read_text(encoding='utf-8-sig'), object_pairs_hook=unique)


def inspect(p, size):
    data = p.read_bytes()
    try:
        with Image.open(BytesIO(data), formats=['PNG']) as im:
            require(data[24:26] == b'\x08\x02' and 'transparency' not in im.info
                    and 'loop' not in im.info and not im.is_animated, f'{p}: need opaque RGB8 PNG')
            require(size is None or im.size == size, f'{p}: canvas mismatch')
            size = im.size
            im.verify()  # Checks chunk CRCs but stops before the IEND CRC.
        require(data.endswith(b'\0\0\0\0IEND\xaeB\x60\x82'), f'{p}: invalid PNG end')
        with Image.open(BytesIO(data)) as im:
            im.load()  # Verify the compressed image is decodable too.
    except (OSError, SyntaxError) as exc:
        raise ValueError(f'{p}: invalid PNG ({exc})') from exc
    return size, hashlib.sha256(data).hexdigest()


def check_origin(p, sha, known):
    """Reject an exported midpoint, including a renamed copy beside its report."""
    p = p.resolve()
    sidecar = p.with_name('report.json')
    if p.parent.name == 'rife' and (p.parent.parent / 'report.json').is_file():
        report = read_json(p.parent.parent / 'report.json')
        for row in report.get('frames', []):
            if 'rife_layer' in row:
                require(row['rife_layer']['sha256'] != sha and p.name != f"{row['frame']:06d}.png",
                        f'{p}: raw generated midpoint as key')
    if sidecar not in known:
        data = read_json(sidecar) if sidecar.is_file() else {}
        rows = data.get('frames', []) if isinstance(data, dict) and 'plan' in data else []
        require(isinstance(rows, list), f'{sidecar}: invalid frame report')
        mids = {f"{r['frame']:06d}.png": r['sha256'] for r in rows if r['kind'] == 'mid'}
        raw = {r['rife_layer']['sha256'] for r in rows if 'rife_layer' in r}
        known[sidecar] = mids, (set(mids.values()) | raw) - {r['sha256'] for r in rows if r['kind'] == 'key'}
    names, hashes = known[sidecar]
    require(p.name.lower() not in names and sha not in hashes, f'{p}: generated midpoint as key')


def _plan(path, baseline):
    spec = read_json(path)
    require(isinstance(spec, dict) and {'shot', 'fps', 'frames', 'keys', 'protected'} <= spec.keys(),
            'incomplete shot')
    lockfile(path, spec)
    n, keys = spec['frames'], spec['keys']
    require(isinstance(spec['shot'], str) and spec['shot'].strip() and type(spec['fps']) is int
            and spec['fps'] == 24 and type(n) is int and n > 0, 'shot/fps/frames')
    require(isinstance(keys, list) and keys, 'need keys')
    for row in keys:
        require(isinstance(row, list) and len(row) == 3 and type(row[0]) is int and 1 <= row[0] <= n
                and isinstance(row[1], str) and row[1].strip(), 'invalid key')
    require(keys[0][0] == 1 and keys[-1][0] == n and keys[-1][2] == 'end',
            'need first and final keys')
    require(isinstance(spec['protected'], list), 'invalid protected ranges')
    for span in spec['protected']:
        require(isinstance(span, list) and len(span) == 2 and all(type(v) is int for v in span)
                and 1 <= span[0] <= span[1] <= n, 'invalid protected range')
    for row, following in zip(keys, keys[1:]):
        f, _, mode = row
        end = following[0]
        require(end > f and mode in ('hold', 'mid'), 'invalid segment')
        if mode == 'mid':
            require(end-f == 2, 'mid needs exactly one missing frame')
            require(not any(a <= end and b >= f for a, b in spec['protected']),
                    'mid touches protected event')

    jobs, size, sources, known = [], None, {}, {}
    for i, (f, name, mode) in enumerate(keys):
        p = path.parent / name
        if p not in sources:
            size, sources[p] = inspect(p, size)
            check_origin(p, sources[p], known)
        jobs.append((f, 'key', p, None))
        if mode != 'end':
            if baseline and mode == 'mid':
                mode = 'hold'
            end, next_name, _ = keys[i+1]
            for j in range(f+1, end):
                jobs.append((j, mode, p, path.parent / next_name if mode == 'mid' else None))
    return spec, size, jobs, sources


def plan(path):
    return _plan(path, False)[:3]


def canonical(data):
    return json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode('utf-8')


def model_hash(weights):
    return hashlib.sha256(canonical(weights)).hexdigest()


def backend(exe, model, temp):
    weights = {p.relative_to(model).as_posix(): digest(p) for p in model.rglob('*')
               if temp not in p.parents and p.is_file()}
    require(weights, 'empty RIFE model directory')
    return dict(binary_hash=digest(exe), weights=weights, model_hash=model_hash(weights))


def prepare(path, baseline):
    plan_sha = digest(path)
    spec, size, jobs, sources = _plan(path, baseline)
    rows, keys = [], {}
    for f, kind, p, q in jobs:
        if kind == 'key':
            left = f
            keys[f] = p
        refs = [left] if q is None else [left, f+1]
        hashes = [sources[p]] if q is None else [sources[p], sources[q]]
        rows.append(dict(frame=f, kind=kind, source_frames=refs, source_sha256=hashes,
                         sha256=sources[p] if q is None else None))
    counts = {k: sum(job[1] == k for job in jobs) for k in ('key', 'hold', 'mid')}
    report = dict(status='REVIEW_REQUIRED', plan=spec, plan_sha256=plan_sha, baseline=baseline,
                  strategy='hold' if baseline else 'planned',
                  canvas=list(size), counts=counts, frames=rows,
                  sources={str(f): sources[p] for f, p in keys.items()})
    return report, keys, sources


def frame(folder, f):
    return folder / f'{f:06d}.png'


def verify(folder, report, path, sources):
    files = {p.name for p in folder.iterdir() if p.suffix.lower() == '.png'}
    require(files == {frame(folder, r['frame']).name for r in report['frames']},
            f'{folder}: missing or extra frames')
    for row in report['frames']:
        p = frame(folder, row['frame'])
        require(p.is_file() and not p.is_symlink() and p.stat().st_nlink <= 1
                and digest(p) == row['sha256'], f'{p}: frame changed')
    require(digest(path) == report['plan_sha256'], 'plan changed during render')
    require(all(digest(p) == h for p, h in sources.items()), 'source changed during render')


@contextmanager
def staging_directory(parent):
    """Publish under the user's chosen permissions, including on Windows."""
    parent = Path(parent).resolve(strict=True)
    if sys.platform != 'win32':
        with tempfile.TemporaryDirectory(dir=parent) as temp:
            yield Path(temp)
        return
    # On Windows a mode-0700 temporary directory can give its children
    # protected ACLs. A same-volume rename preserves them. A normal mkdir
    # inherits the output parent's ACL without editing any existing ACL.
    temp = parent / ('.animation-' + uuid.uuid4().hex)
    temp.mkdir(exist_ok=False)
    original = temp.stat()
    try:
        yield temp
    finally:
        actual = temp.resolve(strict=True)
        require(actual == temp and actual.parent == parent
                and os.path.samestat(actual.stat(), original),
                'staging folder changed during render')
        shutil.rmtree(actual)


def publish(stage, out):
    # Windows may briefly keep a completed file open. Retry the rename only.
    for delay in (0.05, 0.15, 0.4, None):
        require(not out.exists() and not out.is_symlink(), 'choose a fresh output folder')
        try:
            return stage.rename(out)
        except PermissionError as exc:
            if delay is None or getattr(exc, 'winerror', None) not in (5, 32):
                raise
            time.sleep(delay)


def reuse_index(folder):
    if not folder:
        return {}
    previous = read_json(folder / 'report.json')
    index = {}
    for row in previous['frames']:
        if 'dependency' not in row:
            continue
        # A hit must give us the original inference. A changed approved mask
        # can then be applied without using a composite as an interpolation input.
        origin, sha = folder, row['sha256']
        if row['kind'] == 'mid' and previous['plan'].get('mid_layer') == 'foreground':
            origin, sha = folder / 'rife', row['rife_layer']['sha256']
        index[row['dependency']] = (frame(origin, row['frame']), sha)
    return index


def fingerprint(*values):
    return hashlib.sha256(json.dumps(values, sort_keys=True).encode()).hexdigest()


def restore(index, token, dst):
    if token not in index:
        return False
    source, expected = index[token]
    if not source.is_file() or source.is_symlink() or digest(source) != expected:
        return False
    shutil.copyfile(source, dst)
    require(digest(dst) == expected, 'cached result changed during copy')
    return True


def dependency(meta, row):
    engine = None
    if row['kind'] == 'mid':
        engine = [meta['revision'], meta['binary_hash'], meta['model_hash'], meta['gpu_requested']]
    return fingerprint('shot-v2', meta['plan']['shot'], row['frame'], row['kind'],
                       row['source_frames'], row['source_sha256'], engine)


def run(path, out=None, exe=None, model=None, gpu=0, reuse=None, baseline=False, revision='1'):
    report, keys, sources = prepare(path, baseline)
    require(isinstance(revision, str) and revision.strip(), 'need a runtime revision')
    report['revision'] = revision
    counts, size = report['counts'], tuple(report['canvas'])
    try:
        print(report['plan']['shot'], size, counts)
    except UnicodeEncodeError:  # Callers can also embed run() in a legacy Windows console.
        print(ascii(report['plan']['shot']), size, counts)
    if out is None:
        return counts
    require(not out.exists() and not out.is_symlink(), 'choose a fresh output folder')
    if counts['mid']:
        require(exe and exe.is_file() and model and model.is_dir() and type(gpu) is int and gpu >= 0,
                'need local RIFE executable, model folder and GPU index')
        exe, model = exe.resolve(), model.resolve()
    index = reuse_index(reuse)
    out.parent.mkdir(parents=True, exist_ok=True)
    with staging_directory(out.parent) as temp:
        stage = temp / 'frames'
        stage.mkdir()
        if counts['mid']:
            engine = backend(exe, model, stage.parent)
            report.update(engine, exe=str(exe), model=str(model), gpu_requested=gpu)
        # Finish all approved copies first. The backend never receives a source path.
        for row in report['frames']:
            dst = frame(stage, row['frame'])
            row['dependency'] = dependency(report, row)
            row['reused'] = restore(index, row['dependency'], dst)
            if row['kind'] != 'mid':
                if not row['reused']:
                    shutil.copyfile(keys[row['source_frames'][0]], dst)
                require(digest(dst) == row['sha256'], f'{dst}: key/hold changed')
        for row in report['frames']:
            if row['kind'] != 'mid':
                continue
            p, q = [frame(stage, f) for f in row['source_frames']]
            dst = frame(stage, row['frame'])
            if row['reused']:
                _, row['sha256'] = inspect(dst, size)
                continue
            require(not dst.exists() and not dst.is_symlink(), f'{dst}: unexpected midpoint')
            require([digest(p), digest(q)] == row['source_sha256'], 'midpoint input changed')
            subprocess.run([str(exe), '-0', str(p), '-1', str(q), '-o', str(dst), '-m', str(model),
                            '-g', str(gpu), '-s', '0.5'], check=True, cwd=exe.parent, timeout=300)
            require(dst.is_file(), f'{dst}: missing RIFE output')
            _, row['sha256'] = inspect(dst, size)
        if counts['mid']:
            require(engine == backend(exe, model, stage.parent), 'RIFE binary or weights changed')
        if report['plan'].get('mid_layer') == 'foreground':
            for row in report['frames']:
                if row['kind'] == 'mid':
                    raw_sha = row['sha256']
                    row['rife_layer'] = foreground(path, report['plan'], stage, row['frame'])
                    require(row['rife_layer']['sha256'] == raw_sha, 'raw inference changed')
                    _, row['sha256'] = inspect(frame(stage, row['frame']), size)
        verify_plate(path, stage, report, write=True)
        verify(stage, report, path, sources)
        with (stage / 'report.json').open('x', encoding='utf-8') as output:
            json.dump(report, output, indent=2)
        publish(stage, out)


def same_pose(folder, row):
    # Different PNG packing, colour tags or filter levels can describe one pose.
    if row['sha256'] in row['source_sha256']:
        return True
    with Image.open(frame(folder, row['frame'])) as cel:
        pixels = cel.tobytes()
    for pos in row['source_frames']:
        with Image.open(frame(folder, pos)) as key:
            if pixels == key.tobytes():
                return True
    return False


def compare(path, base, frames):
    """Rebuild both timelines from the shot, then verify the reports against the actual files."""
    require(base.resolve() != frames.resolve(), 'need distinct baseline and candidate folders')
    for folder, baseline in ((base, True), (frames, False)):
        expected, _, sources = prepare(path, baseline)
        recorded = read_json(folder / 'report.json')
        if baseline:
            locked = expected['plan_sha256'], sources
        else:
            require(locked == (expected['plan_sha256'], sources), 'inputs changed during comparison')
        if not baseline and expected['counts']['mid']:
            weights = recorded.get('weights')
            require(isinstance(weights, dict) and weights and recorded.get('exe') and recorded.get('model')
                    and type(recorded.get('gpu_requested')) is int and recorded['gpu_requested'] >= 0
                    and all(re.fullmatch('[0-9a-f]{64}', str(h)) for h in
                            [recorded.get('binary_hash'), *weights.values()])
                    and model_hash(weights) == recorded.get('model_hash'),
                    'missing or inconsistent RIFE evidence')
            for row in expected['frames']:
                if row['kind'] == 'mid':
                    _, row['sha256'] = inspect(frame(folder, row['frame']), tuple(expected['canvas']))
                    if expected['plan'].get('mid_layer') == 'foreground':
                        row['rife_layer'] = foreground(path, expected['plan'], folder, row['frame'], verify=True)
        revision = recorded.get('revision')
        rows = recorded.get('frames')
        require(isinstance(revision, str) and revision.strip() and isinstance(rows, list)
                and len(rows) == len(expected['frames']), f'{folder}: report mismatch')
        for row, saved in zip(expected['frames'], rows):
            require(isinstance(saved, dict) and type(saved.get('reused')) is bool, f'{folder}: report mismatch')
            row.update(reused=saved['reused'], dependency=dependency(recorded, row))
        verify_plate(path, folder, expected)
        require(('background' in expected) == ('background' in recorded), 'plate evidence mismatch')
        require(canonical(expected) == canonical({k: recorded.get(k) for k in expected}),
                f'{folder}: report mismatch')
        verify(folder, expected, path, sources)
    rows = expected['frames']
    mids = [r for r in rows if r['kind'] == 'mid']
    review = dict(status='REVIEW_REQUIRED', frames=len(rows), unchanged_keys_holds=len(rows)-len(mids),
                mid=[r['frame'] for r in mids],
                identical_to_endpoint=[r['frame'] for r in mids if same_pose(frames, r)])
    if mids and expected['plan'].get('plate_guard'):
        review['foreground_review'] = motion_reviews(path, expected['plan'], frames, mids)
    return review


if __name__ == '__main__':
    if sys.platform == 'win32':
        sys.stdout.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('plan', type=Path)
    plate_options(parser)
    parser.add_argument('--out', type=Path, help='omit to validate only')
    parser.add_argument('--exe', type=Path)
    parser.add_argument('--model', type=Path)
    parser.add_argument('--gpu', type=int, default=0)
    parser.add_argument('--reuse', type=Path, help='previous trusted local output with report.json')
    parser.add_argument('--revision', default='1', help='change when drivers or runtime change')
    parser.add_argument('--baseline', action='store_true', help='hold every permitted midpoint')
    parser.add_argument('--compare', nargs=2, type=Path, metavar=('BASE', 'FRAMES'),
                        help='verify both exports against this shot without running RIFE')
    args = parser.parse_args()
    if args.require_plate and (args.out or args.compare):
        lockfile(args.plan, read_json(args.plan), mandatory=True)
    if args.compare:
        if args.out or args.baseline or args.reuse:
            parser.error('--compare is read-only and cannot use --out, --baseline or --reuse')
        print(json.dumps(compare(args.plan, *args.compare), indent=2))
    else:
        run(args.plan, args.out, args.exe, args.model, args.gpu,
            reuse=args.reuse, baseline=args.baseline, revision=args.revision)
