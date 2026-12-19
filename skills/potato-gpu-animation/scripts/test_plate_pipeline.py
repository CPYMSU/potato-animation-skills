"""End-to-end regression for the first hand-off shot and similar layered cels."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image

from background import lockfile
from composite import compose
from continuity import compare as continuity
from interpolate import compare, digest, plan, run


class PlateGate(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        d = self.root = Path(temp.name)
        self.shot, self.file = d / 'shot.json', d / 'plate-lock.json'
        self.base, self.out = d / 'base', d / 'candidate'
        self.spec = dict(shot='A07', fps=24, frames=3, protected=[[1, 3]],
                         keys=[[1, 'a.png', 'hold'], [3, 'b.png', 'end']])
        self.lock = dict(shot='A07', global_start=331, range=[1, 3],
                         plate='plate.png', mattes='masks', max_motion_pixels=32,
                         probes=[dict(id='water', frames=[1, 3], roi=[6, 1, 15, 12])])
        im = Image.new('RGB', (16, 12), (30, 65, 148))
        im.save(d / 'plate.png')
        self.lock['plate_sha256'] = digest(d / 'plate.png')
        for i, name in ((1, 'a.png'), (3, 'b.png')):
            cel = im.copy()
            cel.putpixel((i, 4), (236, 133, 61))
            cel.save(d / name)
        (d / 'masks').mkdir()
        for i in (1, 2, 3):
            m = Image.new('L', im.size)
            m.paste(255, (0, 3, 4, 6))
            m.save(d / 'masks' / f'{i:06d}.png')
        self.save()

    def save(self):
        self.file.write_text(json.dumps(self.lock))
        pins = [bytes.fromhex(digest(p)) for p in sorted((self.root / 'masks').glob('*.png'))]
        self.spec['plate_guard'] = dict(path=self.file.name, sha256=digest(self.file),
                                        mattes_sha256=hashlib.sha256(b''.join(pins)).hexdigest())
        self.shot.write_text(json.dumps(self.spec))

    def test_binding_and_reused_holds(self):
        run(self.shot, self.base, baseline=True)
        run(self.shot, self.out, reuse=self.base)
        self.assertEqual(compare(self.shot, self.base, self.out)['status'], 'REVIEW_REQUIRED')
        self.assertTrue(all(f['reused'] for f in json.loads((self.out/'report.json').read_bytes())['frames']))
        compose(self.out, [], self.root / 'post', require_plate=True)
        continuity(self.base, self.out, self.root / 'motion', require_plate=True)
        self.assertEqual((self.base/'background.json').read_bytes(), (self.out/'background.json').read_bytes())
        (self.out / 'background.json').write_text('{}')
        for operation in (lambda: compare(self.shot, self.base, self.out),
                          lambda: compose(self.out, [], self.root / 'bad'),
                          lambda: continuity(self.base, self.out, self.root / 'bad')):
            with self.assertRaisesRegex(ValueError, 'receipt'):
                operation()
        self.assertFalse((self.root / 'bad').exists())

    def test_shared_fault_stops_both_exports_before_publish(self):
        path = self.root / 'a.png'
        with Image.open(path) as im:
            im.putpixel((13, 9), (30, 65, 149))
            im.save(path)
        for dest, baseline in [(self.base, True), (self.out, False)]:
            with self.assertRaisesRegex(ValueError, r'blocked at \[331, 332\]'):
                run(self.shot, dest, baseline=baseline)
            self.assertFalse(dest.exists())

    def test_midpoint_with_a_wrong_background(self):
        self.spec.update(protected=[], keys=[[1, 'a.png', 'mid'], [3, 'b.png', 'end']])
        self.save()
        exe, model = self.root / 'mock.exe', self.root / 'model'
        exe.write_bytes(b'mock')
        model.mkdir()
        (model / 'weight').write_bytes(b'mock')

        def fake_backend(args, **kwargs):
            with Image.open(args[2]) as im:
                im.putpixel((9, 3), (40, 80, 170))
                im.save(args[6])

        with patch('interpolate.subprocess.run', side_effect=fake_backend):
            with self.assertRaisesRegex(ValueError, 'blocked at .332'):
                run(self.shot, self.out, exe, model)
        self.assertFalse(self.out.exists())

    def foreground(self):
        self.spec.update(protected=[], keys=[[1, 'a.png', 'mid'], [3, 'b.png', 'end']],
                         mid_layer='foreground')
        self.save()
        exe, model = self.root / 'mock.exe', self.root / 'model'
        exe.write_bytes(b'mock')
        model.mkdir()
        (model / 'weight').write_bytes(b'mock')
        return exe, model

    def test_rife_only_supplies_motion_with_archived_and_rechecked_raw(self):
        exe, model = self.foreground()

        def slight(args, **kwargs):
            with Image.open(args[2]) as im:
                im.putpixel((9, 3), (30, 66, 149))
                im.putpixel((2, 5), (251, 77, 3))
                im.save(args[6])

        run(self.shot, self.base, baseline=True)
        with patch('interpolate.subprocess.run', side_effect=slight) as backend:
            run(self.shot, self.out, exe, model)
            copy = self.root / 'copy'
            run(self.shot, copy, exe, model, reuse=self.out)
            self.assertEqual(backend.call_count, 1)
        for d in (self.out, copy):
            self.assertEqual(compare(self.shot, self.base, d)['mid'], [2])
            frame = d / '000002.png'
            raw = d / 'rife' / frame.name
            with Image.open(frame) as got, Image.open(raw) as orig:
                self.assertEqual(orig.getpixel((9, 3)), (30, 66, 149))
                self.assertEqual(got.getpixel((9, 3)), (30, 65, 148))
                self.assertEqual(got.getpixel((2, 5)), (251, 77, 3))
            info = json.loads((d / 'report.json').read_bytes())['frames'][1]['rife_layer']
            self.assertEqual(info['outside_changed'], 1)
            self.assertEqual(info['sha256'], digest(raw))
            self.assertEqual(digest(d / '000001.png'), digest(self.root / 'a.png'))
            self.assertEqual(digest(d / '000003.png'), digest(self.root / 'b.png'))
        trial = dict(self.spec, keys=[[1, 'candidate/rife/000002.png', 'hold'],
                                      [3, 'b.png', 'end']])
        alternate = self.root / 'other.json'
        alternate.write_text(json.dumps(trial))
        with self.assertRaisesRegex(ValueError, 'generated midpoint as key'):
            plan(alternate)
        # A raw generation renamed into the parent export is still generated.
        renamed = copy / 'raw-copy.png'
        renamed.write_bytes(raw.read_bytes())
        trial['keys'][0][1] = 'copy/raw-copy.png'
        alternate.write_text(json.dumps(trial))
        with self.assertRaisesRegex(ValueError, 'generated midpoint as key'):
            plan(alternate)
        raw.write_bytes(frame.read_bytes())
        with self.assertRaisesRegex(ValueError, 'RIFE|mismatch'):
            compare(self.shot, self.base, copy)
        with self.assertRaisesRegex(ValueError, 'raw RIFE'):
            compose(copy, [], self.root / 'post', require_plate=True)

    def test_motion_review_detects_lost_pose_and_colour_in_a_gap(self):
        exe, model = self.foreground()
        run(self.shot, self.base, baseline=True)

        def missing(args, **kwargs):
            Path(args[6]).write_bytes((self.root / 'plate.png').read_bytes())

        with patch('interpolate.subprocess.run', side_effect=missing):
            with self.assertRaisesRegex(ValueError, 'empty foreground'):
                run(self.shot, self.out, exe, model)

        def duplicate(args, **kwargs):
            with Image.open(args[2]) as im:
                im.save(args[6], compress_level=9)

        with patch('interpolate.subprocess.run', side_effect=duplicate):
            run(self.shot, self.out, exe, model)
        self.assertEqual(compare(self.shot, self.base, self.out)['identical_to_endpoint'], [2])

        def pinhole(args, **kwargs):
            with Image.open(args[2]) as im:
                im.putpixel((3, 5), (80, 110, 195))
                im.save(args[6])

        gap = self.root / 'gap'
        with patch('interpolate.subprocess.run', side_effect=pinhole):
            run(self.shot, gap, exe, model)
        mark = compare(self.shot, self.base, gap)['foreground_review']
        self.assertEqual(len(mark), 1)
        self.assertEqual((mark[0]['frame'], mark[0]['peak_at']), (332, [3, 5]))
        # Once identified as a gap, give the visible background its own lock.
        self.lock['details'] = [dict(id='pinhole', frames=[2, 2], roi=[3, 5, 4, 6],
                                     reference='plate.png', sha256=self.lock['plate_sha256'])]
        self.save()
        with self.assertRaisesRegex(ValueError, 'changed_detail'):
            run(self.shot, self.root / 'blocked', exe, model, reuse=gap)

    def test_fg_rejects_widespread_and_large_exterior_errors(self):
        exe, model = self.foreground()
        for wide in (True, False):
            def bad(args, **kwargs):
                with Image.open(args[2]) as im:
                    if wide:
                        im.paste((30, 66, 148), (5, 5, 9, 10))
                    else:
                        im.putpixel((9, 3), (30, 66, 152))
                    im.save(args[6])
            with patch('interpolate.subprocess.run', side_effect=bad):
                with self.assertRaisesRegex(ValueError, 'raw RIFE background drift'):
                    run(self.shot, self.out, exe, model)
            self.assertFalse(self.out.exists())

    def test_mid_layer_needs_binding_and_moving_foreground(self):
        exe, model = self.foreground()
        unbound = dict(self.spec)
        del unbound['plate_guard']
        with self.assertRaisesRegex(ValueError, 'need a locked plate'):
            lockfile(self.shot, unbound)
        Image.new('L', (16, 12)).save(self.root / 'masks/000002.png')
        self.save()

        def same(args, **kwargs):
            Path(args[6]).write_bytes(Path(args[2]).read_bytes())

        with patch('interpolate.subprocess.run', side_effect=same):
            with self.assertRaisesRegex(ValueError, 'invalid foreground'):
                run(self.shot, self.out, exe, model)
        self.assertFalse(self.out.exists())

    def test_cli_enforces_layered_workflow_and_cannot_skip_active_guard(self):
        cmd = [sys.executable, '-B', Path(__file__).with_name('interpolate.py'), self.shot,
               '--out', self.out, '--baseline']
        pin = self.spec.pop('plate_guard')
        self.shot.write_text(json.dumps(self.spec))
        self.file.rename(self.root / 'saved.json')
        self.assertIn(b'missing plate_guard', subprocess.run(cmd, capture_output=True).stderr)
        self.assertFalse(self.out.exists())
        (self.root / 'saved.json').rename(self.file)
        self.spec['plate_guard'] = pin
        self.shot.write_text(json.dumps(self.spec))
        with Image.open(self.root / 'a.png') as source:
            im = source.copy()
        im.putpixel((10, 5), (31, 65, 148))
        im.save(self.root / 'a.png')
        self.assertIn(b'blocked at [331, 332]',
                      subprocess.run([*cmd, '--full-frame'], capture_output=True).stderr)
        self.assertFalse(self.out.exists())

    def test_unpinning_and_wrong_shot_fail_closed(self):
        del self.spec['plate_guard']
        self.shot.write_text(json.dumps(self.spec))
        with self.assertRaisesRegex(ValueError, 'missing plate_guard'):
            plan(self.shot)
        self.file.unlink()
        with self.assertRaisesRegex(ValueError, 'missing plate_guard'):
            lockfile(self.shot, self.spec, mandatory=True)
        self.lock['shot'] = 'A06'
        self.save()
        with self.assertRaisesRegex(ValueError, 'mismatched'):
            run(self.shot, self.out)
        self.assertFalse(self.out.exists())

    def test_plan_drift_and_expanded_matte_even_on_cache_hit(self):
        run(self.shot, self.base, baseline=True)
        other = self.root / 'other'
        run(self.shot, other)
        self.file.write_text('{}')
        with self.assertRaisesRegex(ValueError, 'changed plate-lock file'):
            run(self.shot, self.out, reuse=self.base)
        self.save()
        m = self.root / 'masks/000002.png'
        with Image.open(m) as im:
            im.putpixel((4, 4), 255)
            im.save(m)
        with self.assertRaisesRegex(ValueError, 'motion mattes changed'):
            run(self.shot, self.out, reuse=self.base)
        self.assertFalse(self.out.exists())
        with self.assertRaisesRegex(ValueError, 'motion mattes changed'):
            compare(self.shot, self.base, other)


if __name__ == '__main__':
    unittest.main()
