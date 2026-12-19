"""Exercise the public CLIs on synthetic test pixels. No network, GPU or artwork."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image


SKILLS = Path(__file__).resolve().parents[1] / 'skills'
ACT = SKILLS / 'potato-cg-acting' / 'scripts'
GPU = SKILLS / 'potato-gpu-animation' / 'scripts'


def put(path, data):
    with path.open('x', encoding='utf-8', newline='\n') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write('\n')


def read(path):
    return json.loads(path.read_bytes())


def call(script, *args, expected=0):
    process = subprocess.run([sys.executable, '-B', '-X', 'utf8', str(script),
                              *map(str, args)], capture_output=True, encoding='utf-8')
    if process.returncode != expected:
        raise RuntimeError(f'{script.name} returned {process.returncode}\n'
                           + process.stdout + process.stderr)
    return process.stdout


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def run(folder):
    folder.mkdir(parents=True, exist_ok=False)
    for name in ['raw', 'mattes', 'fault']:
        (folder / name).mkdir()
    # A test target, a stationary inset and a certified patch of blue.
    plate = Image.new('RGB', (96, 64), (36, 79, 144))
    plate.save(folder / 'plate.png')
    sample = read(GPU.parent / 'example.json')
    # Replace optional midpoints with holds, so a CPU can exercise both paths.
    keys = [[f, name, 'hold' if mode == 'mid' else mode]
            for f, name, mode in sample['keys']]
    by_frame = {f: name for f, name, _ in keys}
    for frame in range(1, 13):
        if frame in by_frame:
            # The block first touches the inset at frame 10. Frame 9 is
            # still protected. On frame 12 it lifts, leaving the inset lit.
            x, y = 55 - 4 * frame, (10 + 2 * frame if frame <= 10 else 26)
            box = (x, y, x+13, y+16)
            target = plate.copy()
            target.paste((240, 149, 48), box)
            target.paste((255, 230, 168), (x+2, y+2, x+5, y+5))
            lamp = (125, 225, 194) if frame < 10 else (240, 244, 124)
            target.paste(lamp, (15, 46, 25, 54))
            target.save(folder / by_frame[frame])
            # Define the support from the layout, never from a frame diff.
            matte = Image.new('L', plate.size)
            matte.paste(255, box)
            matte.paste(255, (15, 46, 25, 54))
        name = f'{frame:06d}.png'
        target.save(folder / 'raw' / name)
        matte.save(folder / 'mattes' / name)
        faulty = target.copy()
        if frame == 7:
            faulty.putpixel((70, 30), (36, 79, 145))
        if frame == 9:
            faulty.putpixel((17, 48), (125, 224, 194))
        faulty.save(folder / 'fault' / name)
    # The reference is independent of the changing cels.
    inset = plate.copy()
    inset.paste((125, 225, 194), (15, 46, 25, 54))
    inset.save(folder / 'approved.png')
    lock = folder / 'plate-lock.json'
    put(lock, {
        'shot': 'test-strip', 'range': [1, 12], 'global_start': 1,
        'plate': 'plate.png', 'plate_sha256': sha256((folder / 'plate.png').read_bytes()).hexdigest(),
        'mattes': 'mattes', 'max_motion_pixels': 288,
        'probes': [{'id': 'blue', 'roi': [65, 21, 74, 39], 'frames': [1, 12]}],
        'details': [{'id': 'inset', 'roi': [15, 46, 25, 54], 'frames': [1, 9],
                     'reference': 'approved.png',
                     'sha256': sha256((folder / 'approved.png').read_bytes()).hexdigest()}]
    })
    call(ACT / 'plate_guard.py', lock, folder / 'fault', folder / 'blocked.json', expected=1)
    bad = read(folder / 'blocked.json')
    require(bad['status'] == 'BLOCKED' and bad['failed_frames'] == [7, 9]
            and bad['frames'][6]['outside_changed'] == 1
            and bad['frames'][6]['peak'] == 1
            and bad['frames'][8]['issues'] == ['changed_detail'], 'negative controls failed')
    print('BLOCKED: frame 7 (one blue level), frame 9 (protected detail).')
    receipt = call(ACT / 'plate_guard.py', lock, folder / 'raw', folder / 'verified.json')
    pin = json.loads(receipt.splitlines()[-1])
    plan = folder / 'shot.json'
    put(plan, dict(sample, shot='test-strip', keys=keys, protected=[[6, 10]], **pin))
    base, candidate = folder / 'base', folder / 'candidate'
    engine = GPU / 'interpolate.py'
    call(engine, plan, '--require-plate', '--baseline', '--out', base)
    call(engine, plan, '--require-plate', '--out', candidate)
    result = json.loads(call(engine, plan, '--require-plate', '--compare', base, candidate))
    require(result['unchanged_keys_holds'] == 12 and not result['mid'], 'unexpected motion')
    put(folder / 'compare.json', result)
    call(GPU / 'continuity.py', base, candidate, folder / 'continuity', '--fixed', 65, 21, 74, 39)
    # The review page intentionally opens the faulty strip beside the clean reference.
    config = folder / 'audit-plan.json'
    put(config, {'range': [1, 12], 'fps': 24, 'checks': [
        {'id': 'Reference', 'frames': [1, 12], 'roi': [0, 0, 96, 64], 'reference': 'raw'},
        {'id': 'Motion', 'frames': [1, 12], 'roi': [0, 8, 65, 57]},
    ]})
    audit = ACT / 'audit.py'
    call(audit, config, folder / 'fault', folder / 'review', '--fail-on-warning', expected=1)
    repaired = folder / 'repair-plan.json'
    put(repaired, dict(read(config), label='Clean strip', before='fault'))
    call(audit, repaired, candidate, folder / 'clean-review', '--fail-on-warning')
    require(read(folder / 'review/audit.json')['warnings'] == [[7, 'Reference'], [9, 'Reference']],
            'wrong alerts in diagnostic strip')
    require(not read(folder / 'clean-review/audit.json')['warnings'], 'clean strip flagged')
    require(all('before_sha256' in r for r in read(folder / 'clean-review/audit.json')['frames']),
            'missing aligned earlier frames')
    print('BACKGROUND_STABLE: 12 clean frames, 24 fps, no interpolation. Human review remains.')
    print('Compare at', (folder / 'review/index.html').resolve().as_uri() + '#frame=7&check=Reference&view=diff&zoom=fit')
    print('Clean strip:', (folder / 'clean-review/index.html').resolve().as_uri())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path, help='new, unused directory for fixture and reports')
    options = parser.parse_args()
    if options.output.exists() or options.output.is_symlink():
        parser.error('choose a fresh directory, existing files are never overwritten')
    run(options.output.resolve())
