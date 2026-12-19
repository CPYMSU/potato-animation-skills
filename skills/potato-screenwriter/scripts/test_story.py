import json
from pathlib import Path
import unittest

from check_story import check

ROOT = Path(__file__).resolve().parents[1]


class StoryTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / 'example.json').read_bytes())
        self.first, self.last = self.data['scenes']
        self.beat = self.first['beats'][2]
        self.board = json.loads((ROOT.parent / 'potato-storyboard/example.json').read_bytes())

    def test_board(self):
        self.assertEqual(check(self.data, self.board), [])
        self.board['lines'].reverse()
        self.assertTrue(check(self.data, self.board))

    def test_bridge(self):
        self.last['bridge']['mode'] = 'excerpt'
        self.assertFalse(check(self.data))
        del self.last['bridge']['why']
        self.assertIn('missing bridge', check(self.data)[0])

    def test_knowledge_before_update(self):
        self.beat['need'] = {'audience.delivery': 'suspect'}
        self.assertIn('got unknown', check(self.data)[0])

    def test_early(self):
        self.beat['then']['audience.delivery'] = 'known'
        self.assertIn('early reveal', check(self.data)[0])

    def test_initial(self):
        self.data['initial']['audience.delivery'] = 'known'
        self.assertIn('initial', check(self.data)[0])

    def test_defer(self):
        del self.last['beats'][0]['pay']
        self.assertTrue(check(self.data))
        self.data['defer'] = {'rush':'chapter two'}
        self.assertFalse(check(self.data))

    def test_invalid(self):
        self.beat['pay'] = 'missing'
        with self.assertRaises(ValueError):
            check(self.data)

    def test_line(self):
        del self.first['beats'][1]['intent']
        with self.assertRaises(ValueError):
            check(self.data)

    def test_misspelled_disclosure(self):
        self.beat['then']['audience.delivery'] = 'know'
        with self.assertRaises(ValueError):
            check(self.data)
