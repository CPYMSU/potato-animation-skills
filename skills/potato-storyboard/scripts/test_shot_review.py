import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from shot_review import audit, template

ROOT = Path(__file__).resolve().parents[1]


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.b = json.loads((ROOT/'example.json').read_bytes())
        self.r = json.loads((ROOT/'example.audit.json').read_bytes())

    def issues(self):
        return '\n'.join(audit([self.b], self.r))

    def test_clean(self):
        self.assertFalse(self.issues())

    def test_missing_and_reordered(self):
        self.r.pop(1)
        self.r.reverse()
        self.assertIn('coverage', self.issues())
        self.assertIn('1/F01B', self.issues())

    def test_stale_local(self):
        self.b['shots'][1]['first'] = 'different'
        self.assertEqual(self.issues().count('stale'), 2)

    def test_dialogue(self):
        self.r[0]['dialogue'] = {}
        self.assertIn('line', self.issues())
        self.b['lines'][0]['frames'] = [55, 87]
        self.assertIn('V1', template([self.b])[1]['dialogue'])

    def test_missing_change(self):
        self.r[2]['bridges'] = {}
        self.assertIn('in.bundle', self.issues())

    def test_dropped_state(self):
        del self.r[1]['start']['bundle']
        self.assertIn('dropped state', self.issues())

    def test_axis(self):
        self.r[-1]['start']['axis'] = self.r[-1]['end']['axis'] = 'reverse'
        self.assertIn('axis', self.issues())

    def test_deliberate_jump(self):
        r = self.r[-1]
        r['start']['time'] = r['end']['time'] = 'night'
        r['bridges']['time'] = 'harbor lights come on'
        self.assertIn('continuous cut', self.issues())
        r.update(cut='ellipsis', status='intentional', fix='night establishes the wait')
        self.assertFalse(self.issues())

    def test_ongoing_attack(self):
        self.r[-1]['end']['danger'] = 'attack'
        self.r[-1]['bridges']['in.danger'] = 'arrow arrives'
        self.assertIn('danger during', self.issues())
        self.r[-1]['pressure'] = 'shield holds until cut'
        self.assertFalse(self.issues())

    def test_chapter_local_clock(self):
        boards = [self.b, self.b]
        r = self.r + json.loads(json.dumps(self.r))
        for row, spec in zip(r, template(boards)):
            row.update({k: spec[k] for k in ('id', 'previous', 'version')})
        x = r[4]
        x.update(cut='memory', arrivals={})
        self.assertTrue(any('board.bundle' in m for m in audit(boards, r)))
        for key in ('boat', 'bundle'):
            x['bridges'][key] = x['bridges']['board.'+key] = 'replay from pier'
        self.assertFalse(audit(boards, r))

    def test_unreviewed(self):
        self.r[2]['status'] = 'pending'
        self.r[1]['purpose'] = 'TODO'
        self.assertIn('pending', self.issues())
        self.assertIn('purpose', self.issues())

    def test_entry(self):
        self.r[0]['arrivals'].pop('captain')
        self.assertIn('returning appearance', self.issues())

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            board = Path(tmp)/'input.json'
            board.write_bytes((ROOT/'example.json').read_bytes())
            side = board.with_suffix('.audit.json')

            def call(*args):
                return subprocess.run([sys.executable, '-B', ROOT/'scripts/check_board.py',
                                       board, *args], capture_output=True)
            self.assertNotEqual(call('--production').returncode, 0)
            self.assertEqual(call('--template', side).returncode, 0)
            self.assertNotEqual(call('--template', side).returncode, 0)
            self.assertNotEqual(call('--production').returncode, 0)
            side.write_bytes((ROOT/'example.audit.json').read_bytes())
            self.assertEqual(call('--production').returncode, 0)
            self.assertNotIn(b'DRAFT_ONLY', call().stdout)
