"""Review one shot. INPUT NEW_OUTPUT FIRST LAST EVENT LEFT TOP RIGHT BOTTOM."""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw


def check(src, dest, first, last, event, left, top, right, bottom):
    files = {}
    for p in Path(src).glob('*.png'):
        if not p.stem.isdecimal():
            continue
        i = int(p.stem)
        if i in files:
            raise ValueError(f'duplicate frame {i}')
        files[i] = p
    if not first <= event <= last or set(files) != set(range(first, last + 1)):
        raise ValueError('check frame range, missing or extra frames and event')
    with Image.open(files[first]) as im:
        size = im.size
    if not (0 <= left < right <= size[0] and 0 <= top < bottom <= size[1]):
        raise ValueError('invalid ROI')
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=False)
    roi = (left, top, right, bottom)
    flags = []
    prev = None
    row = 0
    for i in range(first, last + 1):
        with Image.open(files[i]) as im:
            if im.size != size:
                raise ValueError(f'size mismatch at {i}')
            crop = im.crop(roi).convert('RGBA')
            cur = Image.alpha_composite(Image.new('RGBA', crop.size, 'gray'), crop).convert('RGB')
        if prev is None:
            prev = cur
        delta = np.abs(np.asarray(cur, dtype=np.int16) - np.asarray(prev, dtype=np.int16)).max(axis=2)
        y, x = np.where(delta >= 16)
        if x.size:
            w, h = int(np.ptp(x))+1, int(np.ptp(y))+1
            if min(w, h) >= 8 and x.size >= .90*w*h:
                flags.append(i)
        if abs(i-event) <= 3 or (flags and flags[-1] == i):
            if row == 0:
                page = Image.new('RGB', (1200, 7*270), '#222222')
            ImageDraw.Draw(page).text((6, row*270+3), f'{i}  {"BOX?" if i in flags else ""}', fill='white')
            diff = Image.fromarray(np.minimum(delta*4, 255).astype('uint8'))
            for j, tile in enumerate((cur.copy(), Image.blend(prev, cur, .5), diff)):
                tile.thumbnail((396, 246))
                page.paste(tile, (400*j, row*270+20))
            row += 1
            if row == 7:
                page.save(dest / f'sheet-{i:06}.png')
                row = 0
        prev = cur
    if row:
        page.crop((0, 0, 1200, 270*row)).save(dest / f'sheet-{last:06}.png')
    report = dict(status='REVIEW_REQUIRED', source=str(src), size=size, first=first,
                  last=last, event=event, roi=roi, possible_boxes=flags)
    (dest / 'report.json').write_text(json.dumps(report, indent=2), encoding='utf8')
    return flags


if __name__ == '__main__':
    if len(sys.argv) != 10:
        sys.exit(__doc__)
    print('Review required. Possible boxes:', check(*sys.argv[1:3], *map(int, sys.argv[3:])))
