"""Exercise the public compositor with synthetic pixels in a temporary folder."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from PIL import Image

from compose import compose


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


class ComposeTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / 'shot 01'
        self.root.mkdir()
        self.manifest = self.root / 'manifest.json'
        self.out = self.root / 'out'

        # Blue plate, red mover and an opaque foreground detail covering its right edge.
        plate = self.png('plate', 'RGB', [(0, 0, 255)] * 4)
        red = (255, 0, 0, 255)
        hidden = (255, 120, 0, 0)  # RGB under zero alpha must not leak.
        first = self.layer_frame('first', [red, red, hidden, hidden], [255, 255, 0, 0])
        second = self.layer_frame('second', [hidden, hidden, (255, 0, 0, 128), hidden],
                                  [0, 0, 128, 0])
        front = self.layer_frame('front', [hidden, (0, 255, 0, 255), hidden, hidden],
                                 [0, 255, 0, 0])
        self.data = {
            'plate': plate, 'frames': 2,
            'layers': [
                {'id': 'actor', 'kind': 'character', 'frames': [first, second]},
                {'id': 'rail', 'kind': 'foreground', 'frames': [front, front]},
            ],
        }
        self.approved = self.save()

    def png(self, name, mode, values):
        path = self.root / (name + '.png')
        image = Image.new(mode, (len(values), 1))
        image.putdata(values)
        image.save(path)
        return {'path': path.name, 'sha256': digest(path)}

    def layer_frame(self, name, rgba, caps):
        mask = self.png(name + '-mask', 'L', caps)
        return dict(self.png(name, 'RGBA', rgba), mask=mask['path'], mask_sha256=mask['sha256'])

    def save(self):
        self.manifest.write_text(json.dumps(self.data), encoding='utf-8')
        return digest(self.manifest)

    def reject(self, message, approved=None):
        with self.assertRaisesRegex(ValueError, message):
            compose(self.manifest, approved or self.save(), self.out)
        self.assertFalse(self.out.exists(), 'partial output escaped the temporary directory')

    def test_cli_deterministic_pixels(self):
        expected = [
            [(255, 0, 0), (0, 255, 0), (0, 0, 255), (0, 0, 255)],
            [(0, 0, 255), (0, 255, 0), (128, 0, 127), (0, 0, 255)],
        ]
        original = {p: digest(p) for p in self.root.iterdir()}
        for out in (self.out, self.root / 'again'):
            script = Path(__file__).with_name('compose.py').resolve()
            subprocess.run([sys.executable, '-B', str(script), str(self.manifest),
                            self.approved, str(out)], cwd=self.root.parent, check=True)
            self.assertEqual(sorted(p.name for p in out.iterdir()),
                             ['000001.png', '000002.png', 'report.json'])
            for i, pixels in enumerate(expected, 1):
                with Image.open(out / f'{i:06d}.png') as result:
                    self.assertEqual((result.mode, result.size), ('RGB', (4, 1)))
                    self.assertEqual([result.getpixel((x, 0)) for x in range(4)], pixels)
            report = json.loads((out / 'report.json').read_text(encoding='utf-8'))
            self.assertEqual(report, dict(status='REVIEW_REQUIRED',
                                          manifest_sha256=self.approved, frames=2))
        self.assertEqual({p: digest(p) for p in original}, original)

    def test_manifest_reordered_after_approval(self):
        self.data['layers'].reverse()
        self.save()
        self.reject('hash mismatch', self.approved)

    def test_input_hashes(self):
        for name in ('plate.png', 'second.png', 'second-mask.png'):
            with self.subTest(name=name):
                path = self.root / name
                original = path.read_bytes()
                path.write_bytes(original + b'!')
                self.reject('hash mismatch', self.approved)
                path.write_bytes(original)

    def test_alpha_limit_on_later_frame(self):
        for caps in ([0, 0, 0, 0], [0, 0, 127, 0], [1, 1, 1, 1]):
            with self.subTest(caps=caps):
                mask = self.png('caps', 'L', caps)
                self.data['layers'][0]['frames'][1].update(mask=mask['path'], mask_sha256=mask['sha256'])
                self.reject('full canvas' if min(caps) else 'alpha outside')

    def test_wrong_image_mode_or_size(self):
        self.data['plate'] = self.png('gray', 'L', [0] * 4)
        self.reject('invalid image')
        self.data['plate'] = self.png('small', 'RGB', [(0, 0, 255)])
        self.reject('canvas mismatch')

    def test_invalid_layers(self):
        actor = self.data['layers'][0]
        for field, value, error in [('id', 'rail', 'duplicate layer'),
                                    ('kind', 'unlisted', 'invalid layer kind'),
                                    ('frames', actor['frames'][:1], 'missing layer frames')]:
            with self.subTest(field=field):
                self.data['layers'][0] = dict(deepcopy(actor), **{field: value})
                self.reject(error)

    def test_invalid_frame_count(self):
        for frames in (0, -1, True, 2.0):
            with self.subTest(frames=frames):
                self.data['frames'] = frames
                self.reject('invalid frame count')

    def test_existing_output_untouched(self):
        self.out.mkdir()
        keep = self.out / 'existing'
        keep.write_bytes(b'keep')
        with self.assertRaisesRegex(ValueError, 'fresh output'):
            compose(self.manifest, self.approved, self.out)
        self.assertEqual(list(self.out.iterdir()), [keep])
        self.assertEqual(keep.read_bytes(), b'keep')


if __name__ == '__main__':
    unittest.main()
