import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from PIL import Image
from composite import compose
from continuity import compare
from interpolate import run


def misses(folder):
    rows = json.loads((folder/'report.json').read_text())['frames']
    return [r['frame'] for r in rows if not r['reused']]


class Pipeline(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.model = self.root/'model'
        self.model.mkdir()
        (self.model/'test.param').write_bytes(b'fixture')
        self.exe = self.root/'mock.exe'
        self.exe.write_bytes(b'test runner')
        self.plan = self.root/'shot.json'
        self.plan.write_bytes((Path(__file__).resolve().parents[1]/'example.json').read_bytes())
        for f, name, _ in json.loads(self.plan.read_text())['keys']:
            Image.new('RGB', (32, 24), (f, 0, 0)).save(self.root/name)

        def mock(args, **opts):
            Image.new('RGB', (32, 24), 'white').save(args[6])
        backend = patch('interpolate.subprocess.run', side_effect=mock)
        self.proc = backend.start()
        self.addCleanup(backend.stop)
        self.first = self.root/'v1'
        self.next = self.root/'v2'
        self.render(self.first)
        self.proc.reset_mock()

    def render(self, out, reuse=None):
        run(self.plan, out, self.exe, self.model, reuse=reuse)

    def test_changed_key(self):
        Image.new('RGB', (32, 24), 'blue').save(self.root/'003.png')
        self.render(self.next, self.first)
        self.assertEqual(misses(self.next), [2, 3, 4])
        self.assertEqual(self.proc.call_count, 2)

    def test_unchanged(self):
        self.render(self.next, self.first)
        self.assertEqual(misses(self.next), [])
        self.proc.assert_not_called()

    def test_corrupted_cache(self):
        (self.first/'000002.png').write_bytes(b'bad')
        self.render(self.next, self.first)
        self.assertEqual(misses(self.next), [2])

    def test_runtime_change(self):
        run(self.plan, self.next, self.exe, self.model, reuse=self.first, revision='2')
        self.assertEqual(misses(self.next), [2, 4, 11])
        self.assertEqual(self.proc.call_count, 3)

    def test_protect_after_reuse(self):
        spec = json.loads(self.plan.read_text())
        spec['keys'][0][2] = 'hold'
        spec['protected'].append([1, 2])
        self.plan.write_text(json.dumps(spec))
        self.render(self.next, self.first)
        self.assertEqual(misses(self.next), [2])
        self.assertEqual((self.next/'000002.png').read_bytes(), (self.root/'001.png').read_bytes())
        self.proc.assert_not_called()

    def test_reuse_does_not_relabel_baseline(self):
        from interpolate import compare as verify_pair
        run(self.plan, self.next, reuse=self.first, baseline=True)
        self.assertEqual(misses(self.next), [2, 4, 11])
        self.assertEqual(verify_pair(self.plan, self.next, self.first)['mid'], [2, 4, 11])
        self.proc.assert_not_called()

    def test_model_change(self):
        (self.model/'weights').write_bytes(b'new')
        self.render(self.next, self.first)
        self.assertEqual(misses(self.next), [2, 4, 11])

    def test_effect(self):
        layer = self.root/'water'
        layer.mkdir()
        for i in range(1, 13):
            Image.new('RGBA', (32, 24)).save(layer/f'{i:06d}.png')
        compose(self.first, [layer], self.next)
        Image.new('RGBA', (32, 24), 'red').save(layer/'000007.png')
        compose(self.first, [layer], self.root/'v3', self.next)
        self.assertEqual(misses(self.root/'v3'), [7])
        self.proc.assert_not_called()

    def test_review(self):
        run(self.plan, self.next, baseline=True)
        rows = compare(self.next, self.first, self.root/'qa', [0, 0, 5, 5])
        self.assertEqual(rows[1]['flags'], ['fixed-region', 'transient'])
        self.assertTrue((self.root/'qa/triplet-000002.png').exists())
        (self.first/'000006.png').write_bytes(b'bad')
        with self.assertRaisesRegex(ValueError, 'tampered'):
            compare(self.next, self.first, self.root/'qa2')


if __name__ == '__main__':
    unittest.main()
