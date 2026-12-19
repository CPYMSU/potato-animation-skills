"""Slice a regular full-pose PNG sheet into a held-frame, local review copy."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image


def require(ok, why):
    if not ok:
        raise ValueError(why)


def unique(items):
    obj = {}
    for key, value in items:
        require(key not in obj, f'duplicate setting: {key}')
        obj[key] = value
    return obj


def png(data, modes):
    with Image.open(BytesIO(data)) as im:
        require(im.format == 'PNG' and not im.is_animated and im.mode in modes,
                f'expected static PNG {modes}')
        im.load()
        return im.copy()


def save_tile(im, path):
    im.save(path, format='PNG')
    return sha256(path.read_bytes()).hexdigest()


def check_hips(tile, probes, minimum, name):
    """Three interior points per pose, connected by opaque pixels inside a pelvis ROI."""
    require(isinstance(probes, list) and len(probes) == 4, name + ': hip probes')
    rect, *points = probes
    require(isinstance(rect, list) and len(rect) == 4 and all(type(x) is int for x in rect),
            name + ': hip rect')
    l, t, r, b = rect
    require(0 <= l < r <= tile.width and 0 <= t < b <= tile.height, name + ': hip rect bounds')
    alpha = tile.getchannel('A').crop(rect)
    for pt in points:
        require(isinstance(pt, list) and len(pt) == 2 and all(type(x) is int for x in pt)
                and l <= pt[0] < r and t <= pt[1] < b, name + ': hip point bounds')
    # Erode a thin accidental bridge before testing connectivity.
    from PIL import ImageFilter
    if minimum > 1:
        alpha = alpha.filter(ImageFilter.MinFilter(minimum))
    grid = alpha.load()
    todo = [(points[0][0]-l, points[0][1]-t)]
    reached = set()
    while todo:
        x, y = todo.pop()
        if not (0 <= x < alpha.width and 0 <= y < alpha.height) or grid[x, y] < 128:
            continue
        grid[x, y] = 0
        reached.add((x+l, y+t))
        todo.extend(((x-1,y), (x+1,y), (x,y-1), (x,y+1)))
    require(all(tuple(pt) in reached for pt in points), name + ': disconnected or thin hip, inspect probes')


def build(source, config, out, mask=None, hips=None):
    require(not out.exists() and not out.is_symlink(), 'choose a new output directory')
    spec = json.loads(config.read_text(encoding='utf-8-sig'), object_pairs_hook=unique)
    keys = {'cols', 'rows', 'fps', 'gutter', 'holds', 'phases', 'loop', 'offsets'}
    require(isinstance(spec, dict) and keys <= spec.keys() <= keys | {'margin', 'gap'},
            'expected cols, rows, fps, gutter, holds, phases, loop, offsets and optional margin, gap')
    for key in ('cols', 'rows', 'fps', 'gutter', 'margin', 'gap'):
        v = spec.get(key, 0)
        require(type(v) is int and v >= (0 if key in ('gap', 'margin') else 1), key)
    nx, ny, fps = spec['cols'], spec['rows'], spec['fps']
    n = nx * ny
    require(2 <= n <= 256 and fps <= 240 and type(spec['loop']) is bool, 'size/fps/loop')
    for key in ('phases', 'holds', 'offsets'):
        require(isinstance(spec[key], list) and len(spec[key]) == n, f'{key}: expected {n} cells')
    require(all(type(t) is int and 1 <= t <= 600 for t in spec['holds']), 'holds')
    require(all(isinstance(p, str) and p.strip() for p in spec['phases']), 'phases')
    require(all(isinstance(x, list) and len(x) == 2 and all(type(i) is int for i in x)
                for x in spec['offsets']), 'offsets')
    data = source.read_bytes()
    img = png(data, ('RGBA', 'RGB'))
    info = dict(status='HUMAN_REVIEW_PENDING', source_sha256=sha256(data).hexdigest(),
                plan=spec, frames=sum(spec['holds']), fps=fps, cells=[])
    if hips is not None:
        probes = json.loads(hips.read_text(encoding='utf-8-sig'), object_pairs_hook=unique)
        require(isinstance(probes, dict) and type(probes.get('width')) is int
                and probes['width'] in (1, 3, 5, 7)
                and isinstance(probes.get('cells'), list) and len(probes['cells']) == n, 'hip probes')
        info['hips'] = probes
    info['hip_check'] = 'checked' if hips is not None else 'not measured'
    if mask is not None:
        alpha = mask.read_bytes()
        matte = png(alpha, ('L',))
        require(matte.size == img.size, 'mask dimensions')
        require(img.mode == 'RGB' or img.getchannel('A').getextrema() == (255, 255),
                'mask only for opaque inputs')
        img.putalpha(matte)
        info['mask_sha256'] = sha256(alpha).hexdigest()
    require(img.mode == 'RGBA', 'supply a reviewed grayscale mask for opaque sheets')
    border, gap, g = spec.get('margin', 0), spec.get('gap', 0), spec['gutter']
    w, rx = divmod(img.width - border*2 - gap*(nx-1), nx)
    h, ry = divmod(img.height - border*2 - gap*(ny-1), ny)
    require(not rx and not ry and min(w, h) > 2*g, 'grid does not fit sheet')
    info['cell_size'] = [w, h]
    outside = img.getchannel('A')
    fingerprints = {}
    cursor = 1
    with TemporaryDirectory(dir=out.parent) as tmp:
        stage = Path(tmp)/'review'
        stage.mkdir()
        for i in range(n):
            y, x = divmod(i, nx)
            a, b = border + x*(w+gap), border + y*(h+gap)
            rect = (a, b, a+w, b+h)
            tile = img.crop(rect)
            outside.paste(0, rect)
            bbox = tile.getchannel('A').getbbox()
            name = f'{i+1:03}.png'
            require(bbox, name + ': empty pose')
            dx, dy = spec['offsets'][i]
            l, t, r, bottom = bbox
            for u, v in ((0, 0), (dx, dy)):
                require(l+u >= g and t+v >= g and r+u <= w-g and bottom+v <= h-g,
                        name + ': clipped or missing transparent gutter')
            if hips is not None:
                check_hips(tile, probes['cells'][i], probes['width'], name)
            visible = tile.crop(bbox)
            # Transparent RGB padding must not disguise repeated drawings.
            pixels = Image.alpha_composite(Image.new('RGBA', visible.size), visible)
            key = (pixels.size, sha256(pixels.tobytes()).digest())
            require(key not in fingerprints, f'{name}: duplicate of {fingerprints.get(key)}, use holds')
            fingerprints[key] = name
            moved = Image.new('RGBA', (w, h))
            moved.paste(visible, (l+dx, t+dy))
            length = spec['holds'][i]
            info['cells'].append(dict(file=name, phase=spec['phases'][i], source_rect=rect,
                source_bounds=bbox, offset=[dx, dy], frames=[cursor, cursor+length-1],
                sha256=save_tile(moved, stage/name)))
            cursor += length
        require(not outside.getbbox(), 'art in excluded gap or margin')
        info['seconds'] = info['frames']/fps
        (stage/'timeline.json').write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding='utf8')
        (stage/'index.html').write_text(PLAYER.replace('HOLDS', json.dumps(spec['holds']))
            .replace('FPS', str(fps)).replace('LOOP', json.dumps(spec['loop'])), encoding='utf8')
        require(not out.exists() and not out.is_symlink(), 'destination changed')
        stage.rename(out)
    return info


PLAYER = """<!doctype html><html lang="zh-Hant"><meta charset="utf-8">
<title>完整姿勢試播</title>
<style>body{font:18px system-ui;text-align:center;color:white;background:#132132}
img{max-height:70vh;max-width:95vw;background:#8596a4}button{padding:.7em}</style>
<h2>完整姿勢試播 · 待審</h2><img id="pose" alt="角色姿勢"><p id="readout"></p>
<button id="prev">前一張</button> <button id="play">播放／暫停</button>
<button id="next">下一張</button> <button id="bg">換底色</button>
<script>
const holds=HOLDS, fps=FPS, loop=LOOP, by=id=>document.getElementById(id);
const starts=[], images=[];let total=0, frame=0, cell=0, clock=null, white=false;
holds.forEach((n,i)=>{starts.push(total);total+=n;const img=new Image();
 img.src=String(i+1).padStart(3,'0')+'.png';images.push(img)});
function draw(f){frame=f;cell=starts.filter(x=>x<=f).length-1;
 by('pose').src=images[cell].src;by('readout').textContent=
 '姿勢 '+(cell+1)+' / '+holds.length+'　播放格 '+(f+1)+' / '+total+'　'+fps+' fps'}
function tick(now){if(clock!==null){let f=Math.max(0,Math.floor((now-clock)*fps/1000));
 if(f>=total&&!loop){clock=null;f=total-1}draw(f%total)}requestAnimationFrame(tick)}
by('play').onclick=()=>{if(clock!==null){clock=null;return}
 if(frame===total-1)draw(0);clock=performance.now()-frame*1000/fps};
for(const [id,d] of [['prev',-1],['next',1]])by(id).onclick=()=>{
 clock=null;draw(starts[(cell+d+holds.length)%holds.length])};
by('bg').onclick=()=>{white=!white;by('pose').style.background=white?'white':'#101010'};
draw(0);requestAnimationFrame(tick);
</script></html>"""


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('source', 'config', 'out', '--mask', '--hips'):
        parser.add_argument(key, type=Path)
    args = parser.parse_args()
    try:
        result = build(**vars(args))
    except (ValueError, OSError, Image.DecompressionBombError) as exc:
        parser.error(str(exc))
    print(result['status'], len(result['cells']), 'poses', result['frames'], 'frames', result['seconds'], 's')
