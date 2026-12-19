"""Validate the locked plate before publishing a shot and before using its report."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys


def require(ok, message):
    if not ok:
        raise ValueError(message)


def lockfile(path, spec, mandatory=False):
    if 'mid_layer' in spec:
        require(spec['mid_layer'] == 'foreground' and 'plate_guard' in spec,
                'foreground midpoints need a locked plate')
    if 'plate_guard' not in spec:
        neighbor = path.with_name('plate-lock.json')
        require(not (mandatory or neighbor.exists() or neighbor.is_symlink()),
                'missing plate_guard in shot plan')
        return None
    pin = spec['plate_guard']
    require(isinstance(pin, dict) and set(pin) == {'path', 'sha256', 'mattes_sha256'}
            and isinstance(pin['path'], str) and pin['path'].strip()
            and not Path(pin['path']).is_absolute()
            and all(isinstance(pin[k], str) and re.fullmatch('[0-9a-f]{64}', pin[k])
                    for k in ('sha256', 'mattes_sha256')), 'bad plate_guard binding')
    lock = path.parent / pin['path']
    require(lock.is_file() and sha256(lock.read_bytes()).hexdigest() == pin['sha256'],
            'missing or changed plate-lock file')
    return lock


def attest(meta, evidence):
    pin = meta['plan']['plate_guard']
    require(evidence['shot'] == meta['plan']['shot'] and evidence['canvas'] == meta['canvas']
            and evidence['plan_sha256'] == pin['sha256'], 'mismatched plate-lock report')
    require(evidence['mattes_sha256'] == pin['mattes_sha256'], 'motion mattes changed')
    rows = evidence['frames']
    require(len(rows) == meta['plan']['frames'] == len(meta['frames'])
            and all(p['local'] == f['frame'] == i and p['sha256'] == f['sha256']
                    for i, (p, f) in enumerate(zip(rows, meta['frames']), 1)),
            'stale plate-lock report')
    require(evidence['status'] == 'BACKGROUND_STABLE' and not evidence['failed_frames']
            and all(not p['issues'] and not p['outside_changed'] for p in rows),
            f"{evidence['shot']}: background blocked at {evidence['failed_frames']}"
            f" {evidence['issue_counts']}")
    return dict(status=evidence['status'], plate_sha256=evidence['plate_sha256'],
                report_sha256=sha256(serialize(evidence)).hexdigest(), visual_review='REQUIRED')


def serialize(evidence):
    return (json.dumps(evidence, ensure_ascii=False, indent=2) + '\n').encode('utf-8')


def guard():
    """The acting and GPU skills are siblings. Load only for a bound shot."""
    sibling = Path(__file__).resolve().parents[2] / 'potato-cg-acting' / 'scripts'
    sys.path.insert(0, str(sibling))
    try:
        import plate_guard
        return plate_guard
    finally:
        sys.path.pop(0)


def foreground(path, spec, folder, number, *, verify=False):
    """Use only the approved foreground of a RIFE midpoint.

    Keep the raw inference. The exterior may have sparse 8-bit roundoff,
    never a displaced silhouette, broad grade change or missing action.
    Keys and holds have no such allowance. The final gate is still exact.
    """
    import numpy as np
    from PIL import Image

    audit = guard()
    binding = lockfile(path, spec, mandatory=True)
    plan = json.loads(binding.read_bytes().decode('utf-8-sig'), object_pairs_hook=audit.unique_fields)
    dst = folder / f'{number:06d}.png'
    raw = folder / 'rife' / dst.name
    if not verify:
        raw.parent.mkdir(exist_ok=True)
        require(not raw.exists() and not raw.is_symlink(), 'unexpected raw RIFE frame')
        dst.rename(raw)
    require(raw.is_file() and not raw.is_symlink() and not raw.parent.is_symlink(),
            'missing raw RIFE frame')
    cel, sha = audit.decode(raw)
    plate, plate_sha = audit.decode(binding.parent / plan['plate'])
    require(plate_sha == plan['plate_sha256'], 'locked plate hash mismatch')
    first, last = plan['range']
    require(first == 1 and last == spec['frames'], 'midpoint plate range')
    mask_path = audit.sync(binding.parent / plan['mattes'], first, last)[number]
    pixels, mask_sha = audit.decode(mask_path)
    mask = audit.support(pixels)
    require(pixels.shape == plate.shape == cel.shape and np.all(plate[:, :, 3] == 255)
            and np.all(cel[:, :, 3] == 255), 'midpoint needs opaque matching plates')
    area = int(np.count_nonzero(mask))
    require(0 < area < mask.size and area <= plan['max_motion_pixels'], 'invalid foreground matte')
    diff = np.maximum(plate, cel) - np.minimum(plate, cel)
    require(np.any(diff[mask] > 3), f'empty foreground midpoint at {number}')
    diff[mask] = 0
    peak = int(diff.max())
    touched = int(np.count_nonzero(diff.any(axis=2)))
    require(peak <= 3 and touched * 100 <= mask.size - area,
            f'raw RIFE background drift at {number}: peak {peak}, pixels {touched}')
    if verify:
        # Compare the two inputs with the final cel again on read-only review.
        rendered, _ = audit.decode(dst)
        require(rendered.shape == cel.shape and np.array_equal(rendered[mask], cel[mask])
                and np.array_equal(rendered[~mask], plate[~mask]), 'foreground composite mismatch')
    else:
        # The support is binary. Original antialiasing belongs inside it.
        layer = np.where(mask[:, :, None], cel[:, :, :3], plate[:, :, :3])
        with dst.open('xb') as target:
            Image.fromarray(layer).save(target, format='PNG', compress_level=2)
    return dict(sha256=sha, matte_sha256=mask_sha, plate_sha256=plate_sha,
                outside_changed=touched, peak=peak, motion_pixels=area)


def motion_reviews(path, spec, folder, rows):
    """Locate changes inside the support where both keys showed the plate.

    A crossing fingertip can be correct. Leave those pixels intact and mark
    the exact frame for review rather than inferring exclusions from a diff.
    """
    import numpy as np

    audit = guard()
    binding = lockfile(path, spec, mandatory=True)
    plan = json.loads(binding.read_bytes().decode('utf-8-sig'), object_pairs_hook=audit.unique_fields)
    base, sha = audit.decode(binding.parent / plan['plate'])
    require(sha == plan['plate_sha256'], 'changed review plate')
    marks = []
    for row in rows:
        n = row['frame']
        frame, sha = audit.decode(folder / f'{n:06d}.png')
        require(sha == row['sha256'], 'changed review midpoint')
        delta = (np.maximum(frame, base) - np.minimum(frame, base)).max(axis=2)
        for k, expected in zip(row['source_frames'], row['source_sha256']):
            endpoint, sha = audit.decode(folder / f'{k:06d}.png')
            require(sha == expected, 'changed review endpoint')
            delta[np.any(endpoint != base, axis=2)] = 0
            del endpoint
        delta[delta <= 3] = 0
        count = int(np.count_nonzero(delta))
        if count:
            marks.append(dict(local=n, frame=plan['global_start']+n-1,
                              pixels=count, **audit.extent(delta)))
    return marks


def verify_plate(path, folder, meta, write=False):
    """Rerun the actual pixel check even on cache hits and read-only comparisons."""
    lock = lockfile(path, meta['plan'])
    if lock is None:
        return
    result = guard().evaluate(lock, folder)
    meta['background'] = attest(meta, result)
    if write:
        with (folder / 'background.json').open('xb') as f:
            f.write(serialize(result))
    else:
        receipt(folder, meta)


def receipt(folder, meta, mandatory=False):
    """Bind the pre-FX evidence to the exact base images read by later stages."""
    path = folder / 'background.json'
    if 'plate_guard' not in meta['plan']:
        require(not (mandatory or path.exists() or 'background' in meta), 'missing plate_guard')
        return None
    require(path.is_file() and not path.is_symlink(), 'missing background.json')
    data = path.read_bytes()
    summary = meta.get('background')
    require(isinstance(summary, dict) and summary.get('report_sha256') == sha256(data).hexdigest()
            and summary == attest(meta, json.loads(data)), 'invalid plate-lock receipt')
    for row in meta['frames']:
        layer = row.get('rife_layer')
        if row['kind'] == 'mid' and meta['plan'].get('mid_layer') == 'foreground':
            raw = folder / 'rife' / f"{row['frame']:06d}.png"
            require(isinstance(layer, dict) and raw.is_file() and not raw.is_symlink()
                    and not raw.parent.is_symlink() and layer.get('sha256') == sha256(raw.read_bytes()).hexdigest(),
                    'raw RIFE evidence changed')
        else:
            require('rife_layer' not in row, 'unexpected RIFE layer')
    return summary


def plate_options(parser):
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--require-plate', action='store_true', default=True,
                       help='require locked background evidence (default)')
    group.add_argument('--full-frame', dest='require_plate', action='store_false',
                       help='only for footage that has no fixed plate or legacy test fixtures')
