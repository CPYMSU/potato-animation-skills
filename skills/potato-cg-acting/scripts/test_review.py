"""Temporary review cut. Optionally set POTATO_REVIEW_BROWSER to chromium or webkit."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from PIL import Image

from audit import scan
from feedback import prepare, read


class ReviewTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.source = self.root / 'frames'
        self.before = self.root / 'earlier'
        self.source.mkdir()
        self.before.mkdir()
        self.base = Image.new('RGB', (64, 48), 'green')
        self.ref = self.root / 'ref.png'
        self.base.save(self.ref)
        for n in range(40, 46):
            self.base.save(self.source / f'{n}.png')
        self.old = self.before / '42.png'
        Image.new('RGB', self.base.size, 'blue').save(self.old)
        self.plan = dict(label='Cut B', range=[40, 45], fps=24, before=self.before.name,
                         checks=[dict(id='crop', roi=[10, 12, 58, 44], frames=[41, 43],
                                      reference=self.ref.name)])

    def build(self, name='review'):
        spec = self.root / 'plan.json'
        spec.write_text(json.dumps(self.plan), encoding='utf8')
        return scan(spec, self.source, self.root / name)

    def test_identity_and_partial_comparison(self):
        cut = self.build()
        self.assertEqual(cut['status'], 'REVIEW_REQUIRED')
        self.assertEqual(cut['warnings'], [])
        self.assertEqual([r['frame'] for r in cut['frames'] if 'before' in r], [42])
        self.assertEqual(cut['review_id'], self.build('other/path')['review_id'])
        for path in (self.old, self.ref, self.source / '40.png'):
            with self.subTest(path=path.name):
                original = path.read_bytes()
                Image.new('RGB', self.base.size, 'red').save(path)
                self.assertNotEqual(cut['review_id'], self.build(path.stem)['review_id'])
                path.write_bytes(original)
        self.plan['fps'] = 25
        self.assertNotEqual(cut['review_id'], self.build('retimed')['review_id'])

    def test_invalid_comparison(self):
        Image.new('RGB', (63, 48)).save(self.old)
        with self.assertRaisesRegex(ValueError, 'size'):
            self.build()
        self.old.rename(self.before / '46.png')
        with self.assertRaisesRegex(ValueError, 'subset'):
            self.build()
        self.plan['before'] = self.source.name
        with self.assertRaisesRegex(ValueError, 'self'):
            self.build()

    def test_feedback_bounds_and_version(self):
        cut = self.build()
        note = dict(frame=42, ranges=[[41, 43]], point=None, view='before', check='', text='edge')
        record = dict(schema='potato-human-review/1', review_id=cut['review_id'], label='Cut B',
                      frames=[40, 45], size=[64, 48], fps=24, notes=[note], seen=[])
        issue = prepare(cut, record)['issues'][0]
        self.assertIn('check=&', issue['open_in_review'])
        for bad in [dict(review_id='0'*64), dict(fps=25), dict(schema='unknown'), dict(seen=[[40, 46]])]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                prepare(cut, {**record, **bad})
        for bad in [dict(point=[64, 0]), dict(point=[False, 2]), dict(frame=41),
                    dict(ranges=[[43, 44]]), dict(ranges=[[41, 42], [42, 43]]),
                    dict(view='ref'), dict(check='missing'), dict(text=' ')]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                prepare(cut, dict(record, notes=[dict(note, **bad)]))
        cut['frames'][2]['before_sha256'] = '0'*64
        with self.assertRaisesRegex(ValueError, 'version'):
            prepare(cut, record)

    @unittest.skipUnless(os.environ.get('POTATO_REVIEW_BROWSER'), 'optional Node Playwright')
    def test_browser_round_trip(self):
        cut = self.build()
        review = self.root / 'review'
        notes = self.root / 'notes.json'
        output = self.root / 'issues.json'
        subprocess.run(['node', Path(__file__).with_suffix('.js'), review / 'index.html', notes],
                       check=True, timeout=30)
        cmd = [sys.executable, '-B', Path(__file__).with_name('feedback.py'),
               review / 'audit.json', notes, output]
        subprocess.run(cmd, check=True, timeout=10)
        result = read(output)
        self.assertEqual(result['status'], 'REVIEW_REQUIRED')
        self.assertEqual(result['review_id'], cut['review_id'])
        self.assertEqual(result['reported_seen'], [[40, 40], [43, 43]])
        issue, = result['issues']
        self.assertEqual(issue['frame_sha256'], cut['frames'][2]['sha256'])
        self.assertEqual(issue['ranges'], [[41, 43], [45, 45]])
        self.assertEqual(issue['point'], [15, 19])
        self.assertEqual(issue['text'], 'rim low')
        self.assertEqual(issue['open_in_review'], 'index.html#frame=42&check=crop&zoom=fit&view=before')
        output.unlink()
        wrong = dict(read(notes), review_id='0'*64)
        for blob in ('{', json.dumps(wrong)):
            notes.write_text(blob, encoding='utf8')
            self.assertEqual(subprocess.run(cmd, capture_output=True, timeout=10).returncode, 2)
            self.assertFalse(output.exists())


if __name__ == '__main__':
    unittest.main()
