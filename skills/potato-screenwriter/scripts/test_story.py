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

    def test_menu_visible_from_start(self):
        self.data['reveal_terms'] = {'audience.delivery': ['只為送包', 'Only a delivery']}
        self.data['labels'] = [{'id':'ch2', 'surface':'chapter menu', 'text':'ＯＮＬＹ a　delivery'}]
        self.assertIn('ch2 (chapter menu)', check(self.data)[0])

    def test_menu_before_and_after_same_scene_reveal(self):
        row = {'id':'end', 'surface':'recap', 'text':'他留在岸上', 'reveals':['audience.delivery']}
        self.data['labels'] = [row]
        row['after'] = 'weight'
        self.assertIn('too early', check(self.data)[0])
        row['after'] = 'depart'
        self.assertFalse(check(self.data))

    def test_label_unconfirmed_secret(self):
        self.last['beats'][0]['then']['audience.delivery'] = 'suspect'
        self.last['beats'][1]['need']['audience.delivery'] = 'suspect'
        self.data['labels'] = [{'id':'hint', 'surface':'hint', 'text':'原因', 'after':'handoff',
                               'reveals':['audience.delivery']}]
        self.assertIn('too early', check(self.data)[0])

    def test_harmless_label(self):
        self.data['labels'] = [{'id':'still', 'surface':'alt', 'text':'船邊一個人'}]
        self.assertEqual(check(self.data), [])

    def test_typo_in_surface(self):
        row = {'id':'blurb', 'surface':'trailer', 'text':'碼頭'}
        for bad in ({'after':'missing'}, {'after':None}, {'reveals':['unknown']},
                    {'reveals':'audience.delivery'}, {'text':' '}):
            self.data['labels'] = [{**row, **bad}]
            with self.assertRaises(ValueError):
                check(self.data)
        self.data['labels'] = [row, row.copy()]
        with self.assertRaises(ValueError):
            check(self.data)

    def test_terms_require_a_registered_fact(self):
        for terms in ({'unlocked':['also']}, {'audience.delivery':['']}, {'audience.delivery':'word'}):
            self.data['reveal_terms'] = terms
            with self.assertRaises(ValueError):
                check(self.data)
