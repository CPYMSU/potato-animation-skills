"""Composite ordered RGBA overlay sequences after interpolation, with per-frame reuse."""
import argparse
import json
from pathlib import Path
from PIL import Image
from background import receipt, plate_options
from interpolate import digest, fingerprint, publish, require, restore, reuse_index, staging_directory


def compose(base, layers, out, reuse=None, require_plate=False):
    require(not out.exists(), 'choose a fresh output folder')
    meta = json.loads((base / 'report.json').read_text(encoding='utf-8'))
    plate = receipt(base, meta, require_plate)
    index = reuse_index(reuse)
    rows = []
    n = meta['plan']['frames']
    require(len(meta['frames']) == n, 'incomplete base sequence')
    out.parent.mkdir(parents=True, exist_ok=True)
    with staging_directory(out.parent) as tmp:
        stage = tmp / 'frames'
        stage.mkdir()
        for f, row in enumerate(meta['frames'], 1):
            name = f'{f:06d}.png'
            paths = [d / name for d in [base, *layers]]
            hashes = [digest(p) for p in paths]
            require(row['frame'] == f and hashes[0] == row['sha256'], 'base sequence changed')
            token = fingerprint('over-v1', meta['plan']['shot'], f, hashes)
            dst = stage / name
            hit = restore(index, token, dst)
            if not hit:
                with Image.open(paths[0]) as im:
                    image = im.convert('RGBA')
                for path in paths[1:]:
                    with Image.open(path) as layer:
                        require(layer.mode == 'RGBA' and layer.size == image.size, str(path))
                        image.alpha_composite(layer)
                image.convert('RGB').save(dst)
            require(hashes == [digest(p) for p in paths], 'layer changed during composite')
            rows.append(dict(frame=f, kind=row['kind'], dependency=token, inputs=hashes,
                             reused=hit, sha256=digest(dst)))
        report = dict(status='REVIEW_REQUIRED', plan=meta['plan'], canvas=meta['canvas'],
                      layers=list(map(str, layers)), frames=rows)
        if plate:
            report['pre_fx_background'] = plate
        (stage/'report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
        publish(stage, out)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('base', type=Path)
    cli.add_argument('out', type=Path)
    cli.add_argument('layers', nargs='+', type=Path)
    cli.add_argument('--reuse', type=Path)
    plate_options(cli)
    compose(**vars(cli.parse_args()))
