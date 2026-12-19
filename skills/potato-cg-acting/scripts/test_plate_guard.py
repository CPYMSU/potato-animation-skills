"""Hand-off and collar regressions, independent of interpolation and audio."""
import json
import subprocess
import sys
import tempfile
import unittest
from hashlib import sha256
from pathlib import Path
from PIL import Image

from plate_guard import inspect


class LockedPlate(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.spec = self.root / 'plan.json'
        self.source = self.root / 'raw'
        self.mattes = self.root / 'mattes'
        self.plate = self.root / 'river.png'
        self.output = self.root / 'qa.json'
        self.source.mkdir()
        self.mattes.mkdir()
        water = Image.new('RGBA', (32, 16), (28, 64, 139, 255))
        water.save(self.plate)
        for i in range(1, 13):
            frame = water.copy()
            mask = Image.new('L', frame.size)
            # A closed hand covers the previous position of a water reflection.
            # At frame 332 the whole hand has left the camera.
            if i < 9:
                pos = (8+i*2, 3, 12+i*2, 7)
                frame.paste((232, 115, 65, 255), pos)
                mask.paste(255, pos)
            frame.save(self.source / f'{i:06}.png')
            mask.save(self.mattes / f'{i:06}.png')
        self.plan = dict(shot='A07', range=[1, 12], global_start=324,
                         plate='river.png', mattes='mattes', max_motion_pixels=32,
                         plate_sha256=sha256(self.plate.read_bytes()).hexdigest(),
                         probes=[dict(id='water', roi=[4, 8, 21, 14], frames=[1, 12])])

    def run_check(self):
        self.spec.write_text(json.dumps(self.plan), 'utf8')
        return inspect(self.spec, self.source, self.output)

    def change(self, frame, box, rgba):
        path = self.source / f'{frame-323:06}.png'
        with Image.open(path) as im:
            modified = im.copy()
        modified.paste(rgba, box)
        modified.save(path)

    def test_contact_timing_inside_an_allowed_matte(self):
        ref = self.source / '000001.png'
        self.plan['details'] = [
            dict(id='collar', frames=[1, 2], roi=[10, 3, 14, 7],
                 reference='raw/' + ref.name, sha256=sha256(ref.read_bytes()).hexdigest())]
        r = self.run_check()
        self.assertEqual(r['failed_frames'], [325])
        self.assertEqual(r['frames'][1]['issues'], ['changed_detail'])
        self.assertEqual(r['frames'][1]['outside_changed'], 0)
        self.assertEqual(r['frames'][1]['details']['collar']['changed'], 8)
        self.assertEqual(r['frames'][2]['details'], {})

    def test_wrong_detail_reference(self):
        self.plan['details'] = [
            dict(id='edge', frames=[1, 3], roi=[0, 0, 4, 3],
                 reference='river.png', sha256='0'*64)]
        with self.assertRaisesRegex(ValueError, 'changed detail reference'):
            self.run_check()

    def test_colour_management_is_checked_before_pixel_identity(self):
        from PIL.PngImagePlugin import PngInfo
        from struct import pack
        f = self.source / '000004.png'
        with Image.open(f) as im:
            original = im.copy()
        info = PngInfo()
        info.add(b'gAMA', pack('>I', 45455))
        original.save(f, pnginfo=info)
        self.assertEqual(self.run_check()['status'], 'BACKGROUND_STABLE')
        self.output = self.root / 'wrong.json'
        info = PngInfo()
        info.add(b'gAMA', pack('>I', 100000))
        original.save(f, pnginfo=info)
        with self.assertRaisesRegex(ValueError, 'sRGB'):
            self.run_check()
        self.assertFalse(self.output.exists())

    def test_clean_reveal(self):
        r = self.run_check()
        self.assertEqual(r['status'], 'BACKGROUND_STABLE')
        self.assertEqual(r['frames'][8]['motion_pixels'], 0)
        self.assertEqual(r['visual_review'], 'REQUIRED')

    def test_reported_frames_hold_the_wrong_water(self):
        wrong = [326, 327, 328, 329, 332, 333]
        for frame in wrong:
            # Identical bad frames in both V2 and V3 cannot be found by A/B.
            self.change(frame, (3, 8, 26, 14), (28, 64, 152, 255))
        r = self.run_check()
        self.assertEqual(r['failed_frames'], wrong)
        self.assertEqual(r['issue_counts'], dict(outside_matte=6, changed_probe=6))
        self.assertEqual(r['frames'][5]['bounds'], [3, 8, 26, 14])
        self.assertEqual(r['frames'][8]['peak'], 13)
        self.spec.write_text(json.dumps(self.plan), encoding='utf8')
        p = subprocess.run([sys.executable, '-B', str(Path(__file__).with_name('plate_guard.py')),
                            self.spec, self.source, self.root/'via-cli.json'], capture_output=True)
        self.assertEqual(p.returncode, 1)
        self.assertIn(b'BLOCKED', p.stdout)
        self.assertEqual(json.loads((self.root/'via-cli.json').read_bytes())['failed_frames'], wrong)

    def test_single_alpha_pixel_and_disoccluded_fingertip(self):
        self.change(326, (12, 4, 13, 5), (28, 64, 139, 254))
        r = self.run_check()
        self.assertEqual(r['failed_frames'], [326])
        self.assertEqual(r['frames'][2]['peak_at'], [12, 4])
        self.assertEqual(r['frames'][2]['outside_changed'], 1)

    def test_oversized_or_invented_exemptions(self):
        Image.new('L', (32, 16), 255).save(self.mattes/'000002.png')
        m = Image.new('L', (32, 16))
        m.putpixel((4, 8), 255)
        m.save(self.mattes/'000012.png')
        r = self.run_check()
        self.assertEqual(r['failed_frames'], [325, 335])
        self.assertEqual(r['frames'][11]['issues'], ['masked_probe'])

    def test_unlocked_plate(self):
        self.plan['plate_sha256'] = 'a'*64
        with self.assertRaisesRegex(ValueError, 'plate hash'):
            self.run_check()

    def test_uncertain_matte_and_canvas(self):
        for size, val in [((32, 16), 1), ((31, 16), 0)]:
            Image.new('L', size, val).save(self.mattes/'000002.png')
            with self.assertRaises(ValueError):
                self.run_check()
        self.assertFalse(self.output.exists())

    def test_probes_cannot_silently_skip_a_frame(self):
        self.plan['probes'][0]['frames'] = [2, 12]
        with self.assertRaisesRegex(ValueError, 'independent visible probe'):
            self.run_check()

    def test_missing_mask_and_overwrite_protection(self):
        (self.mattes/'000006.png').unlink()
        with self.assertRaisesRegex(ValueError, 'missing or extra'):
            self.run_check()
        self.output.write_bytes(b'preserved')
        with self.assertRaises(FileExistsError):
            self.run_check()
        self.assertEqual(self.output.read_bytes(), b'preserved')


if __name__ == '__main__':
    unittest.main()
