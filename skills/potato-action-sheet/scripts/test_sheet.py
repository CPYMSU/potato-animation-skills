from pathlib import Path
import json
import tempfile
import unittest

from PIL import Image, ImageDraw

from sheet import build


class SheetTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.plan = json.loads((Path(__file__).resolve().parents[1]/'walk.json').read_text())
        self.src = self.base/'sheet.png'
        self.cfg = self.base/'plan.json'
        self.out = self.base/'out'
        self.hips = self.base/'hips.json'
        self.hips.write_text(json.dumps({'width':3,'cells':[
            [[6,6,26,26],[16,10],[11,21],[21,21]]]*12}))
        self.im = Image.new('RGBA', (128,96))
        self.paint = ImageDraw.Draw(self.im)
        for i in range(12):
            x, y = i%4*32, i//4*32
            self.paint.rectangle((x+8,y+7,x+24,y+24), (20+i,100,50,255))

    def make(self, **kw):
        self.im.save(self.src)
        self.cfg.write_text(json.dumps(self.plan))
        return build(self.src, self.cfg, self.out, **kw)

    def bad(self, reason, **kw):
        with self.assertRaisesRegex(ValueError, reason):
            self.make(**kw)
        self.assertFalse(self.out.exists())

    def test_cycle(self):
        info = self.make(hips=self.hips)
        self.assertEqual((info['frames'],info['seconds']), (24,1))
        self.assertEqual(info['cells'][-1]['frames'],[23,24])
        with Image.open(self.out/'005.png') as p:
            self.assertEqual(p.getpixel((8,7)),(24,100,50,255))
        self.assertTrue((self.out/'index.html').is_file())
        with self.assertRaises(ValueError):
            self.make()

    def test_break(self):
        self.paint.line((0,15,31,15),fill=0)
        self.bad('disconnected', hips=self.hips)

    def test_thin(self):
        self.paint.line((0,15,31,15),fill=0)
        self.paint.point((16,15),(20,100,50,255))
        self.bad('thin hip', hips=self.hips)

    def test_mask(self):
        mask = self.base/'mask.png'
        self.im.getchannel('A').save(mask)
        self.im = self.im.convert('RGB')
        self.bad('grayscale')
        self.assertIn('mask_sha256',self.make(mask=mask))

    def test_duplicates(self):
        self.paint.rectangle((8,7,24,24),(21,100,50,255))
        self.bad('duplicate')

    def test_empty(self):
        self.paint.rectangle((8,7,24,24),0)
        self.bad('empty pose')

    def test_offset(self):
        self.plan['offsets'][0]=[-8,0]
        self.bad('clipped')
        self.plan['offsets'][0]=[-2,1]
        self.make()
        with Image.open(self.out/'001.png') as p:
            self.assertEqual(p.getbbox(),(6,8,23,26))

    def test_gutter(self):
        self.paint.point((31,10),'white')
        self.bad('gutter')

    def test_excluded(self):
        self.plan['margin']=6
        self.im=Image.new('RGBA',(140,108))
        with Image.new('RGBA',(1,1),'white') as pixel:
            for i in range(12):
                self.im.putpixel((20+i%4*32,20+i//4*32),(i,0,0,255))
            self.im.paste(pixel,(0,0))
        self.bad('excluded')

    def test_invalid_grid(self):
        self.plan['gap']=1
        self.bad('grid')

    def test_hold(self):
        self.plan['holds'][2]=0
        self.bad('holds')

    def test_48(self):
        self.plan.update(cols=8,rows=6,phases=self.plan['phases']*4,
                         holds=[4]*48,offsets=[[0,0]]*48)
        self.im=Image.new('RGBA',(256,192))
        for i in range(48):
            self.im.putpixel((12+i%8*32,12+i//8*32),(i,0,0,255))
        self.assertEqual(self.make()['seconds'],8)
