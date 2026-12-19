import tempfile
import unittest
from pathlib import Path
from PIL import Image, ImageDraw
from check import check


class ReviewTest(unittest.TestCase):
    def test_sequence(self):
        with tempfile.TemporaryDirectory() as folder:
            src = Path(folder)
            def run(name):
                return check(src, src/name, 43, 45, 44, 0, 0, 64, 64)
            base = Image.new('RGB', (64, 64))
            base.save(src/'43.png')
            base.save(src/'45.png')
            with self.assertRaisesRegex(ValueError, 'range'):
                run('missing')
            base.resize((32, 32)).save(src/'44.png')
            with self.assertRaisesRegex(ValueError, 'size'):
                run('size')
            for shape, expected in [('rectangle', [44, 45]), ('ellipse', [])]:
                frame = base.copy()
                getattr(ImageDraw.Draw(frame), shape)((10, 10, 42, 42), fill='white')
                frame.save(src/'44.png')
                self.assertEqual(run(shape), expected)
                self.assertTrue((src/shape/'sheet-000045.png').exists())
                self.assertTrue((src/shape/'report.json').exists())


if __name__ == '__main__':
    unittest.main()
