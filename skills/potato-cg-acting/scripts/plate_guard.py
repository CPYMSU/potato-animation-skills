"""Reject motion cels that alter a locked background before camera and FX."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from audit import decode as decode_png, numbers, sequence, unique_fields


def decode(path):
    return decode_png(path, working_srgb=True)


def sync(directory, lo, hi):
    paths = sequence(directory)
    if len(paths) != hi - lo + 1 or min(paths) != lo or max(paths) != hi:
        raise ValueError(f'missing or extra frames under {directory}')
    return paths


def extent(delta):
    """Use half-open coordinates and name the worst pixel."""
    rows = np.flatnonzero(delta.any(axis=1))
    if not len(rows):
        return {}
    cols = np.flatnonzero(delta.any(axis=0))
    y, x = divmod(int(delta.argmax()), delta.shape[1])
    return {'bounds': [int(cols[0]), int(rows[0]), int(cols[-1])+1, int(rows[-1])+1],
            'peak_at': [x, y], 'peak': int(delta[y, x])}


def support(image):
    """Only explicit, binary, opaque black and white masks are accepted."""
    mono = image[:, :, 0]
    if (not np.all(image[:, :, 3] == 255) or
            not np.array_equal(image[:, :, 1], mono) or
            not np.array_equal(image[:, :, 2], mono) or
            np.any((mono > 0) & (mono < 255))):
        raise ValueError('motion masks must be opaque binary black/white PNGs')
    return mono == 255


def evaluate(spec, source):
    spec, source = Path(spec), Path(source)
    raw = spec.read_bytes()
    plan = json.loads(raw.decode('utf-8-sig'), object_pairs_hook=unique_fields)
    required = {'shot', 'range', 'global_start', 'plate', 'plate_sha256', 'mattes',
                'max_motion_pixels', 'probes'}
    if not isinstance(plan, dict) or set(plan) - {'details'} != required:
        raise ValueError('expected optional details and ' + ', '.join(sorted(required)))
    lo, hi = numbers(plan['range'], 2, 'range')
    first, limit = numbers([plan['global_start'], plan['max_motion_pixels']], 2, 'timing and coverage')
    if lo < 0 or hi < lo or first < 0 or max(hi, first + hi - lo) > 2**53-1:
        raise ValueError('bad frame range')
    if not all(isinstance(plan[k], str) and plan[k].strip() for k in ('shot', 'plate', 'mattes')):
        raise ValueError('invalid shot or path')
    base_path = spec.parent / plan['plate']
    base, plate_sha = decode(base_path)
    if plate_sha != plan['plate_sha256']:
        raise ValueError('locked plate hash mismatch')
    height, width = base.shape[:2]
    if not 0 <= limit < width * height:
        raise ValueError('motion budget must preserve background')
    frames = sync(source, lo, hi)
    mattes = sync(spec.parent / plan['mattes'], lo, hi)
    if not isinstance(plan['probes'], list) or not plan['probes']:
        raise ValueError('need visible background probes independent of the masks')
    probes = {}
    for probe in plan['probes']:
        if not isinstance(probe, dict) or set(probe) != {'id', 'roi', 'frames'}:
            raise ValueError('probe fields')
        name = probe['id']
        if not isinstance(name, str) or not name.strip() or name in probes:
            raise ValueError('empty or duplicate probe id')
        x, y, r, b = numbers(probe['roi'], 4, 'probe rectangle')
        start, end = numbers(probe['frames'], 2, 'probe exposure')
        if not (0 <= x < r <= width and 0 <= y < b <= height and lo <= start <= end <= hi):
            raise ValueError(f'invalid probe {name}')
        probes[name] = (start, end, np.s_[y:b, x:r])
    # A moving layer can still contain details that must stay unchanged
    # until contact. Pin the approved crop, independently of the motion mask.
    details = {}
    if not isinstance(plan.get('details', []), list):
        raise ValueError('details must be a list')
    for lock in plan.get('details', []):
        if not isinstance(lock, dict) or set(lock) != {'id', 'roi', 'frames', 'reference', 'sha256'}:
            raise ValueError('detail fields')
        name = lock['id']
        if (not isinstance(name, str) or not name.strip() or name in details or name in probes
                or not isinstance(lock['reference'], str) or not lock['reference'].strip()):
            raise ValueError('invalid detail name or reference')
        x, y, r, b = numbers(lock['roi'], 4, 'detail rectangle')
        start, end = numbers(lock['frames'], 2, 'detail exposure')
        if not (0 <= x < r <= width and 0 <= y < b <= height and lo <= start <= end <= hi):
            raise ValueError(f'invalid detail {name}')
        approved, ref_sha = decode(spec.parent / lock['reference'])
        if approved.shape != base.shape or ref_sha != lock['sha256']:
            raise ValueError(f'changed detail reference {name}')
        region = np.s_[y:b, x:r]
        details[name] = (start, end, region, approved[region].copy())
        del approved
    results, counts = [], Counter()
    for i in range(lo, hi+1):
        cur, frame_sha = decode(frames[i])
        matte, matte_sha = decode(mattes[i])
        if cur.shape != base.shape or matte.shape != base.shape:
            raise ValueError(f'canvas mismatch at {i}')
        moving = support(matte)
        allowed = int(np.count_nonzero(moving))
        # Use maximum channel distance so a change of hue at constant
        # luminance still fails. Never derive the exception mask from delta.
        delta = (np.maximum(base, cur) - np.minimum(base, cur)).max(axis=2)
        witnesses = {}
        for name, (start, end, region) in probes.items():
            if start <= i <= end:
                witnesses[name] = {'covered': int(np.count_nonzero(moving[region])),
                                   'changed': int(np.count_nonzero(delta[region])),
                                   'peak': int(delta[region].max())}
        if not witnesses:
            raise ValueError(f'no independent visible probe at {i}')
        delta[moving] = 0
        outside = int(np.count_nonzero(delta))
        issues = []
        if allowed > limit:
            issues.append('excess_motion')
        if outside:
            issues.append('outside_matte')
        if any(item['covered'] for item in witnesses.values()):
            issues.append('masked_probe')
        if any(item['changed'] for item in witnesses.values()):
            issues.append('changed_probe')
        held = {}
        for name, (start, end, region, ref) in details.items():
            if start <= i <= end:
                actual = cur[region]
                err = (np.maximum(ref, actual) - np.minimum(ref, actual)).max(axis=2)
                held[name] = dict(changed=int(np.count_nonzero(err)), peak=int(err.max()))
        if any(item['changed'] for item in held.values()):
            issues.append('changed_detail')
        counts.update(issues)
        results.append({'local': i, 'frame': first+i-lo, 'sha256': frame_sha,
                        'matte_sha256': matte_sha, 'motion_pixels': allowed,
                        'outside_changed': outside, 'probes': witnesses, 'details': held,
                        'issues': issues, **extent(delta)})
    failed = [r['frame'] for r in results if r['issues']]
    mattes_sha = sha256(b''.join(bytes.fromhex(row['matte_sha256']) for row in results)).hexdigest()
    report = {'mattes_sha256': mattes_sha, 'shot': plan['shot'], 'canvas': [width, height], 'plate_sha256': plate_sha,
              'plan_sha256': sha256(raw).hexdigest(), 'failed_frames': failed,
              'status': 'BLOCKED' if failed else 'BACKGROUND_STABLE',
              'visual_review': 'REQUIRED', 'issue_counts': dict(counts), 'frames': results}
    return report


def inspect(spec, source, output):
    output = Path(output)
    if output.is_symlink() or output.exists():
        raise FileExistsError('choose an unused report path')
    report = evaluate(spec, source)
    output.parent.mkdir(exist_ok=True, parents=True)
    with output.open('x', encoding='utf-8', newline='\n') as out:
        json.dump(report, out, ensure_ascii=False, indent=2)
        out.write('\n')
    return report


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('plan', type=Path)
    p.add_argument('frames', type=Path)
    p.add_argument('report', type=Path)
    args = p.parse_args()
    result = inspect(args.plan, args.frames, args.report)
    print(result['shot'], result['status'], len(result['frames']), result['failed_frames'])
    if not result['failed_frames']:
        print(json.dumps({'plate_guard': {'path': args.plan.name, 'sha256': result['plan_sha256'],
                                          'mattes_sha256': result['mattes_sha256']}}, ensure_ascii=False))
    raise SystemExit(int(bool(result['failed_frames'])))
