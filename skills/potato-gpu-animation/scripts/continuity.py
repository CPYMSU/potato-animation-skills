"""Compare a planned sequence against an unmodified hold baseline before overlays."""
import argparse
import json
from pathlib import Path
import numpy as np
from PIL import Image
from background import receipt, plate_options
from interpolate import digest, require


def compare(base, candidate, out, fixed=None, threshold=16, require_plate=False):
    require(0 < threshold <= 255, 'threshold must be in 1..255')
    a, b = [json.loads((d/'report.json').read_text(encoding='utf-8')) for d in (base, candidate)]
    require(a.get('strategy') == 'hold' and b.get('strategy') == 'planned'
            and a['plan'] == b['plan'] and a['canvas'] == b['canvas'], 'incompatible versions')
    receipt(base, a, require_plate)
    receipt(candidate, b, require_plate)
    w, h = a['canvas']
    if fixed:
        x, y, r, s = fixed
        require(0 <= x < r <= w and 0 <= y < s <= h, 'invalid fixed region')
    n = a['plan']['frames']
    require(len(a['frames']) == len(b['frames']) == n, 'missing frame records')
    mids = {f+1 for f, _, mode in a['plan']['keys'] if mode == 'mid'}
    rows = []
    previous = []
    out.mkdir(parents=True, exist_ok=False)
    for f in range(1, n+1):
        name = f'{f:06d}.png'
        for folder, meta in ((base, a), (candidate, b)):
            row = meta['frames'][f-1]
            require(row['frame'] == f and digest(folder/name) == row['sha256'], f'tampered {folder/name}')
        if f not in mids:
            require(a['frames'][f-1]['sha256'] == b['frames'][f-1]['sha256'], f'changed drawing {f}')
        with Image.open(candidate/name) as im:
            require(im.size == (w, h), 'canvas mismatch')
            if fixed:
                region = np.asarray(im.crop(fixed), dtype=np.int16)
                if f == 1:
                    reference = region
            thumb = im.convert('RGB')
            thumb.thumbnail((480, 270))
        pixels = np.asarray(thumb, dtype=np.int16)
        flags = []
        if fixed and np.any(np.abs(region-reference) >= threshold):
            flags.append('fixed-region')
        if len(previous) == 2:
            left, middle = previous
            excess = np.maximum(middle-np.maximum(left, pixels), np.minimum(left, pixels)-middle)
            ratio = float((excess.max(axis=2) >= threshold).mean())
            rows[-1]['transient_fraction'] = ratio
            if ratio >= 0.01:
                rows[-1]['flags'].append('transient')
            if f-1 in mids or rows[-1]['flags']:
                strip = Image.new('RGB', (thumb.width*3, thumb.height))
                for i, arr in enumerate((left, middle, pixels)):
                    strip.paste(Image.fromarray(arr.astype('uint8')), (i*thumb.width, 0))
                strip.save(out/f'triplet-{f-1:06d}.png')
        previous = previous[-1:] + [pixels]
        rows.append(dict(frame=f, flags=flags, generated=f in mids))
    report = dict(status='REVIEW_REQUIRED', shot=a['plan']['shot'], fixed=fixed,
                  threshold=threshold, frames=rows)
    (out/'review.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    return rows


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ('base', 'candidate', 'out'):
        cli.add_argument(name, type=Path)
    cli.add_argument('--fixed', nargs=4, type=int)
    cli.add_argument('--threshold', type=int, default=16)
    plate_options(cli)
    compare(**vars(cli.parse_args()))
