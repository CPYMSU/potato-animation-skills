import html
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from check_board import check, BoardError, unique_keys
from board_view import page
from comic_view import comic

ROOT = Path(__file__).resolve().parent.parent


class BoardChecks(unittest.TestCase):
    def setUp(self):
        self.b = json.loads((ROOT/'example.json').read_text('utf8'))
        self.entry = self.b['shots'][0]['beats'][1]
        self.person = self.entry['plan']['people']['apprentice']

    def fail_check(self, fragment):
        with self.assertRaisesRegex(BoardError, fragment):
            check(self.b)

    def test_example_matches_handoff(self):
        self.assertEqual(check(self.b)['bundle'], '船長')
        self.assertEqual(check(self.b)['knot'], '繫好')
        self.assertEqual(self.b['range'], [0,239])

    def test_shot_gap(self):
        self.b['shots'][1]['frames'][0] += 1
        self.fail_check('連續')

    def test_missing_event(self):
        self.b['shots'][0]['beats'].pop()
        self.fail_check('缺漏')

    def test_required_before(self):
        self.b['initial']['captain'] = '碼頭'
        self.fail_check('船上')

    def test_two_people(self):
        self.entry['visible'] = ['captain']
        self.fail_check('同框')

    def test_face(self):
        self.person['toward'] = [80,41]
        self.fail_check('faces')

    def test_wrong_eyes(self):
        self.person['gaze'] = [77,43]
        self.fail_check('looks')

    def test_back_required(self):
        self.entry['plan']['camera'] = [91,41]
        self.entry['plan']['aim'] = [24,41]
        self.entry['plan']['people']['captain']['view'] = 'front'
        self.person['view'] = 'back'
        self.b['events'][1]['require_pose']['apprentice']['view'] = 'back'
        check(self.b)
        self.person['view'] = 'front'
        self.fail_check('機位看到 back')

    def test_text_overrides_inconsistent_pose(self):
        self.b['events'][1]['require_pose']['apprentice']['view'] = 'back'
        self.fail_check('須為 back')

    def test_prevent_hidden_camera(self):
        self.entry['plan']['half_angle'] = 8
        self.fail_check('取景角外')

    def test_diagram_axis(self):
        self.entry['plan']['axis'] = [[1,6],[1,6]]
        self.fail_check('重合')

    def test_gaze_target_missing(self):
        self.person['looks'] = 'unknown'
        self.fail_check('找不到對象')

    def test_grip(self):
        self.b['shots'][2]['beats'][0]['mode']='mid'
        self.fail_check('保護')

    def test_unknown_speaker(self):
        self.b['lines'][0]['speaker']='unknown'
        self.fail_check('發聲者')

    def test_directive(self):
        self.b['lines'][0]['direction']=''
        self.fail_check('direction')

    def test_duplicate_key(self):
        with self.assertRaises(BoardError):
            json.loads('{"name":1,"name":2}', object_pairs_hook=unique_keys)

    def test_escape(self):
        self.b['title']='</title><script>1</script>'
        self.entry['plan']['axis'] = [[10,40],[90,40]]
        out=page(self.b,ROOT)
        self.assertNotIn('<script', out)
        self.assertIn(html.escape(self.b['title']), out)
        self.assertIn('待作者審看',out)
        self.assertEqual(out.count('<svg '),3)
        self.assertIn('またね。',out)

    def test_embed_only_within_folder(self):
        for file in ('../private.png', 'file:///C:/a.png', 'https://example.org/i.jpg',
                     'C:\\private.png', '/dir/thing.png', 'missing.png'):
            with self.subTest(file=file), self.assertRaises(BoardError):
                self.entry['image']=file
                page(self.b, ROOT)

    def test_read_copy(self):
        self.b['lines'][0]['frames'] = self.b['range']
        self.b['lines'][0]['words'] = '<script>hi</script>'
        output = comic(self.b, ROOT)
        self.assertIn('文字格稿', output)
        self.assertNotIn('<script>', output)
        self.assertEqual(output.count('&lt;script&gt;hi'), 1)
        self.assertEqual(output.count('<figure '), len(self.b['events']))
        self.assertEqual(output.count('<blockquote>'), len(self.b['lines']))
        with self.assertRaisesRegex(BoardError, '待畫'):
            comic(self.b, ROOT, True)

    def test_no_missing_or_external_art(self):
        for shot in self.b['shots']:
            for beat in shot['beats']:
                beat['image'] = 'https://example.org/panel.jpg'
        with self.assertRaises(BoardError):
            comic(self.b, ROOT, True)

    def test_cli_new_file(self):
        with tempfile.TemporaryDirectory() as t:
            output=Path(t)/'camera.html'
            args=[sys.executable,'-B',str(ROOT/'scripts'/'check_board.py'),
                  str(ROOT/'example.json'),'--html',str(output)]
            first=subprocess.run(args,capture_output=True)
            self.assertEqual(0,first.returncode,first.stderr)
            self.assertIn(b'HUMAN_REVIEW_PENDING',first.stdout)
            digest=output.read_bytes()
            self.assertNotEqual(0,subprocess.run(args,capture_output=True).returncode)
            self.assertEqual(output.read_bytes(),digest)


if __name__=='__main__':
    unittest.main()
