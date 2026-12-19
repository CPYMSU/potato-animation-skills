from copy import deepcopy
from pathlib import Path
import unittest
from direction import draft, load

ROOT = Path(__file__).resolve().parents[1]


class DraftTest(unittest.TestCase):
    def setUp(self):
        self.data = load(ROOT / 'example.json')
        self.shot = self.data['shots'][0]
        self.plan = load(ROOT.parent / 'potato-gpu-animation/example.json')
        self.plans = {self.plan['shot']: self.plan}

    def test_timeline(self):
        self.assertIn('0.500', draft(self.data, self.plans))
        self.assertNotIn('承接首幀', draft(self.data))

    def test_multi(self):
        self.data['mode'] = 'first'
        other = deepcopy(self.shot)
        other.update(shot='next', join='continue', opening=self.shot['ending'])
        self.data['shots'].append(other)
        self.assertEqual(draft(self.data).count('承接首幀'), 1)
        other['opening'] = '船仍在手裡。'
        with self.assertRaisesRegex(ValueError, 'continuity'):
            draft(self.data)
        other.update(join='cut', transition='切到此前的岸邊。')
        self.assertIn('此前', draft(self.data))

    def test_contact(self):
        self.plan['protected'] = [[7, 9]]
        with self.assertRaisesRegex(ValueError, 'unprotected'):
            draft(self.data, self.plans)

    def test_mid_endpoint(self):
        self.plan['protected'] = [[5, 9]]
        with self.assertRaisesRegex(ValueError, 'unsafe'):
            draft(self.data, self.plans)

    def test_timing(self):
        self.shot['beats'][1][0] = 7
        with self.assertRaisesRegex(ValueError, 'gap'):
            draft(self.data)

    def test_sound(self):
        self.shot['sound'][0][0] = 13
        with self.assertRaisesRegex(ValueError, 'sound'):
            draft(self.data)

    def test_hold(self):
        self.shot['beats'][0][2] = 'hold'
        with self.assertRaisesRegex(ValueError, 'unprotected'):
            draft(self.data, self.plans)

    def test_missing_plan(self):
        with self.assertRaisesRegex(ValueError, 'one timing'):
            draft(self.data, {})


if __name__ == '__main__':
    unittest.main()
