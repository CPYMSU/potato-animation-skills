"""Deterministic fixed-camera compositing from approved assets."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import tempfile
from PIL import Image, ImageChops

def require(ok, msg):
    if not ok:
        raise ValueError(msg)

def read(path, expected):
    data = path.read_bytes()
    require(hashlib.sha256(data).hexdigest() == expected, f'hash mismatch: {path}')
    return data

def image(root, path, sha, mode, size=None):
    with Image.open(io.BytesIO(read(root / path, sha))) as im:
        require(im.format == 'PNG' and im.mode == mode and not im.is_animated
                and 'transparency' not in im.info, f'invalid image: {path}')
        require(size is None or im.size == size, f'canvas mismatch: {path}')
        return im.copy()

def compose(manifest, approved, out):
    spec = json.loads(read(manifest, approved))
    root = manifest.parent
    n = spec['frames']
    require(type(n) is int and n > 0, 'invalid frame count')
    p = spec['plate']
    plate = image(root, p['path'], p['sha256'], 'RGB')
    layers = spec['layers']
    ids = set()
    for layer in layers:
        require(layer['id'] and layer['id'] not in ids, 'duplicate layer')
        ids.add(layer['id'])
        require(layer['kind'] in ('character','animal','prop','foreground','light','shadow','reflection','effect'), 'invalid layer kind')
        require(len(layer['frames']) == n, 'missing layer frames')
    require(not out.exists(), 'fresh output required')
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        stage = Path(tmp) / 'frames'
        stage.mkdir()
        for i in range(n):
            canvas = plate.convert('RGBA')
            union = Image.new('L', plate.size)
            for layer in layers:
                f = layer['frames'][i]
                rgba = image(root, f['path'], f['sha256'], 'RGBA', plate.size)
                mask = image(root, f['mask'], f['mask_sha256'], 'L', plate.size)
                require(mask.getextrema()[0] == 0, 'full canvas authorization forbidden')
                alpha = rgba.getchannel('A')
                require(not ImageChops.subtract(alpha, mask).getbbox(), 'alpha outside approved mask')
                union = ImageChops.lighter(union, alpha)
                canvas.alpha_composite(rgba)
            result = canvas.convert('RGB')
            outside = union.point(lambda v: 255 if v == 0 else 0)
            diff = ImageChops.difference(result, plate)
            require(not ImageChops.multiply(diff, Image.merge('RGB', (outside,)*3)).getbbox(), 'background drift')
            result.save(stage / f'{i+1:06d}.png')
        (stage / 'report.json').write_text(json.dumps({'status':'REVIEW_REQUIRED','manifest_sha256':approved,'frames':n}), encoding='utf-8')
        stage.rename(out)

if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('manifest', type=Path)
    p.add_argument('approved')
    p.add_argument('out', type=Path)
    compose(**vars(p.parse_args()))
