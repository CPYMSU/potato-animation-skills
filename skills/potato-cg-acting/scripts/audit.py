"""Compare registered RGB(A) poses and build a local flipbook. Never alter the source."""
import argparse
import hashlib
import json
import os
from functools import lru_cache
from io import BytesIO
from pathlib import Path
from urllib.parse import quote

import numpy as np
from PIL import Image


def sequence(src):
    if not src.is_dir():
        raise NotADirectoryError(src)
    frames = {}
    for p in src.iterdir():
        if p.suffix.lower() == '.png' and p.stem.isdecimal():
            i = int(p.stem)
            if not p.is_file():
                raise ValueError(f'not a frame file: {p}')
            if i in frames:
                raise ValueError(f'duplicate frame {i}')
            frames[i] = p
    return frames


def unique_fields(fields):
    obj = dict(fields)
    if len(obj) != len(fields):
        raise ValueError('duplicate JSON field')
    return obj


def decode(p, *, working_srgb=False):
    # Hash the exact bytes we decoded. Pillow quietly quantises 16-bit RGB to 8-bit.
    blob = p.read_bytes()
    try:
        with Image.open(BytesIO(blob), formats=['PNG']) as im:
            if im.is_animated or 'loop' in im.info or blob[24] > 8:
                raise ValueError(f'expected single PNG, <= 8 bits per channel: {p}')
            im.verify()
        if not blob.endswith(b'\0\0\0\0IEND\xaeB\x60\x82'):
            raise ValueError(f'invalid PNG end: {p}')
        with Image.open(BytesIO(blob)) as im:
            # Locked plates are already in the common sRGB working space.
            # The general-purpose reviewer still accepts other input profiles.
            if working_srgb:
                gamma = im.info.get('gamma', 0.45455)
                chroma = im.info.get('chromaticity')
                standard = (0.3127, 0.329, 0.64, 0.33, 0.3, 0.6, 0.15, 0.06)
                if ('icc_profile' in im.info or abs(gamma - 0.45455) > 0.00001
                        or im.info.get('srgb', 0) not in range(4)
                        or (chroma is not None and (len(chroma) != 8 or
                            any(abs(a-b) > 0.00001 for a, b in zip(chroma, standard))))):
                    raise ValueError(f'prepare an sRGB working copy before locking: {p}')
                # Pillow may not expose a cICP chunk in info.
                offset = 8
                while offset + 12 <= len(blob):
                    if blob[offset+4:offset+8] == b'cICP':
                        raise ValueError(f'prepare an sRGB working copy before locking: {p}')
                    offset += 12 + int.from_bytes(blob[offset:offset+4], 'big')
            if im.getexif().get(274, 1) != 1:
                raise ValueError(f'apply EXIF orientation before review: {p}')
            rgba = np.asarray(im.convert('RGBA'))
    except (OSError, SyntaxError) as exc:
        raise ValueError(f'invalid PNG: {p}') from exc
    return rgba, hashlib.sha256(blob).hexdigest()


def numbers(value, count, label):
    if not isinstance(value, list) or len(value) != count or any(type(n) is not int for n in value):
        raise ValueError(f'invalid {label}')
    return value


def compare(cur, expected, rule):
    """Measure every pixel, including alpha. Bounds are in full-frame coordinates."""
    x, y, r, s = rule['roi']
    a, b = cur[y:s, x:r], expected[y:s, x:r]
    delta = (np.maximum(a, b) - np.minimum(a, b)).max(axis=2)
    over = delta > rule.get('threshold', 0)
    bad = int(np.count_nonzero(over))
    out = dict(changed=bad, peak=int(delta.max()), warning=bad > rule.get('pixels', 0))
    if bad:
        cols = np.flatnonzero(over.any(axis=0))
        rows = np.flatnonzero(over.any(axis=1))
        out['bounds'] = [x+int(cols[0]), y+int(rows[0]), x+int(cols[-1])+1, y+int(rows[-1])+1]
        dy, dx = divmod(int(delta.argmax()), r-x)
        out['peak_at'] = [x+dx, y+dy]
    return out


def review_identity(result):
    rows = result['frames']
    # A fresh render or reference must never inherit a person's review progress.
    # Bind to content and spec, not machine-specific output paths.
    identity = hashlib.sha256(('review-v1/' + result['spec_sha256']).encode('ascii'))
    for row in rows:
        identity.update(bytes.fromhex(row['sha256']))
        if 'before_sha256' in row:
            identity.update(b'before' + bytes.fromhex(row['before_sha256']))
        for item in row['checks']:
            if 'reference_sha256' in item:
                identity.update(bytes.fromhex(item['reference_sha256']))
    return identity.hexdigest()


def scan(spec, source, dest):
    """Ranges include both ends. Rectangles use [left, top, right, bottom).

    A reference is a full-canvas PNG or a synced sequence relative to the plan.
    Omit it for visual-only inspection. RGBA deltas above 'threshold' count once
    per pixel, and 'pixels' sets the tolerated count for a check in a frame.
    """
    spec, source, dest = map(Path, (spec, source, dest))
    payload = spec.read_bytes()
    plan = json.loads(payload.decode('utf-8-sig'), object_pairs_hook=unique_fields)
    if not isinstance(plan, dict) or not {'range', 'fps', 'checks'} <= plan.keys():
        raise ValueError('expected range, fps and checks')
    label = plan.get('label', '')
    if not isinstance(label, str) or len(label) > 120 or not label.isprintable():
        raise ValueError('label must be plain text, up to 120 characters')
    a, b = numbers(plan['range'], 2, 'range')
    if (a < 0 or b < a or b > 2**53-1 or
            type(plan['fps']) is not int or not 0 < plan['fps'] <= 240):
        raise ValueError('range or fps')
    files = sequence(source)
    if len(files) != b-a+1 or not files or min(files) != a or max(files) != b:
        raise ValueError('missing or extra frames')
    path = dest.resolve()
    if dest.exists() or dest.is_symlink():
        raise FileExistsError('choose a new review folder')

    def link(f):
        try:
            return quote(Path(os.path.relpath(f.resolve(), path)).as_posix(), safe='/')
        except ValueError:  # Review and footage may be on different Windows drives
            return f.resolve().as_uri()

    # Keep only one reference cached, even for a whole shot of 4K frames.
    reference = lru_cache(maxsize=1)(decode)
    height, width, _ = decode(files[a])[0].shape
    tests = plan['checks']
    if not isinstance(tests, list) or not tests:
        raise ValueError('missing checks')
    ids = set()
    refs = {}
    for rule in tests:
        if (not isinstance(rule, dict) or not {'id', 'roi', 'frames'} <= rule.keys() or
                rule.keys() - {'id', 'roi', 'frames', 'reference', 'threshold', 'pixels'}):
            raise ValueError('invalid check fields')
        name = rule['id']
        x, y, r, s = numbers(rule['roi'], 4, 'roi')
        lo, hi = numbers(rule['frames'], 2, 'frames')
        tolerance = rule.get('threshold', 0)
        budget = rule.get('pixels', 0)
        if (not isinstance(name, str) or not name.strip() or name in ids or
                not name.replace('\u3000', ' ').isprintable() or
                type(tolerance) is not int or type(budget) is not int or
                not (0 <= x < r <= width and 0 <= y < s <= height and
                     a <= lo <= hi <= b and 0 <= tolerance < 255 and
                     0 <= budget < (r-x)*(s-y))):
            raise ValueError(f'invalid check {name}')
        ids.add(name)
        if 'reference' in rule:
            if not isinstance(rule['reference'], str) or not rule['reference'].strip():
                raise ValueError(f'invalid reference for {name}')
            p = spec.parent / rule['reference']
            refs[name] = sequence(p) if p.is_dir() else p
            if isinstance(refs[name], dict):
                if not all(i in refs[name] for i in range(lo, hi+1)):
                    raise ValueError(f'missing reference for {name}')
            elif not p.is_file():
                raise FileNotFoundError(p)
        elif tolerance or budget:
            raise ValueError(f'tolerances require a reference for {name}')
    # Optional, aligned earlier shots are visual context, not pixel-test baselines.
    before = {}
    if 'before' in plan:
        if not isinstance(plan['before'], str) or not plan['before'].strip():
            raise ValueError('before must name a directory of aligned PNGs')
        before = sequence(spec.parent / plan['before'])
        if not before or before.keys() - files.keys():
            raise ValueError('before frames must be a non-empty subset of the current cut')
    rows = []
    alerts = []
    for i in range(a, b+1):
        frame = files[i]
        cur, sha = decode(frame)
        if cur.shape != (height, width, 4):
            raise ValueError(f'size mismatch at {i}')
        row = dict(frame=i, src=link(frame), sha256=sha, checks=[])
        if i in before:
            p = before[i]
            if p.samefile(frame):
                raise ValueError(f'self comparison at {i}')
            earlier, old_sha = decode(p)
            if earlier.shape != cur.shape:
                raise ValueError(f'before size mismatch at {i}')
            row.update(before=link(p), before_sha256=old_sha)
        for rule in tests:
            lo, hi = rule['frames']
            if not lo <= i <= hi:
                continue
            name = rule['id']
            item = dict(id=name, roi=rule['roi'])
            row['checks'].append(item)
            if name not in refs:
                continue
            ref = refs[name]
            p = ref[i] if isinstance(ref, dict) else ref
            if frame.samefile(p):
                raise ValueError(f'self comparison at {i}')
            expected, ref_sha = reference(p)
            if expected.shape != cur.shape:
                raise ValueError(f'reference size mismatch at {i}')
            item.update(reference=link(p), reference_sha256=ref_sha, **compare(cur, expected, rule))
            if item['warning']:
                alerts.append([i, name])
        rows.append(row)
    reference.cache_clear()
    result = dict(status='REVIEW_REQUIRED', size=[width, height], fps=plan['fps'],
                  spec_sha256=hashlib.sha256(payload).hexdigest(),
                  manual=[rule['id'] for rule in tests if rule['id'] not in refs],
                  checks=tests, warnings=alerts, frames=rows)
    result.update(review_id=review_identity(result), label=label)
    raw = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)
    template = Path(__file__).with_name('review.html').read_text(encoding='utf8')
    notes = Path(__file__).with_name('review-notes.js').read_text(encoding='utf8')
    if any(template.count(mark) != 1 for mark in ('/*FRAMES*/', '/*NOTES*/')):
        raise ValueError('missing or duplicate review template placeholder')
    template = template.replace('/*NOTES*/', notes)
    dest.mkdir(parents=True, exist_ok=False)
    (dest/'audit.json').write_text(raw+'\n', encoding='utf8')
    (dest/'index.html').write_text(template.replace('/*FRAMES*/', raw.replace('<', '\\u003c')),
                                   encoding='utf8')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ('spec', 'source', 'dest'):
        parser.add_argument(field, type=Path)
    parser.add_argument('--fail-on-warning', action='store_true',
                        help='write the review and exit 1 if pixel budgets are exceeded')
    args = parser.parse_args()
    try:
        data = scan(args.spec, args.source, args.dest)
    except (ValueError, OSError) as err:
        parser.error(str(err))
    print('REVIEW_REQUIRED', len(data['frames']), 'frames,', len(data['manual']),
          'visual-only checks,', len(data['warnings']), 'warnings')
    if args.fail_on_warning and data['warnings']:
        raise SystemExit(1)
