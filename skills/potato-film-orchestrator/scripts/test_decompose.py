from io import BytesIO
import json
from pathlib import Path
import tempfile
import unittest
from PIL import Image
try:
    import numpy as np
except ImportError:
    np=None


@unittest.skipIf(np is None,"Optional NumPy for reverse compositing")
class Extraction(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.p=Path(self.temp.name)
        self.cfg=dict(drawings=["a.png","b.png","c.png"],holds=[1,2,3],threshold=0)
        for i,key in enumerate(self.cfg["drawings"]):
            im=Image.new("RGB",(16,16))
            im.putpixel((5+i,5),(255,0,0))
            im.save(self.p/key)

    def extract(self):
        from decompose import run
        src=self.p/"source.json"
        src.write_text(json.dumps(self.cfg))
        return run(src,self.p/"draft")

    def test_reassembly(self):
        from studio import plan,frames
        self.extract()
        cfg,paths,r=plan(self.p/"draft/film.json",self.p/"work")
        self.assertEqual(r["pending_art"],[])
        self.assertEqual(len(r["derived"]),4)
        buf=BytesIO()
        frames(cfg["shots"][0],cfg,paths,buf)
        expected=b""
        for i,key in enumerate(self.cfg["drawings"]):
            with Image.open(self.p/key) as im:
                expected+=im.tobytes()*(i+1)
        self.assertEqual(buf.getvalue(),expected)
        Image.new("RGB",(16,16),"blue").save(self.p/"draft/base.png")
        self.assertEqual(len(plan(self.p/"draft/film.json",self.p/"work")[2]["pending_art"]),1)
        with self.assertRaises(ValueError):
            self.extract()

    def test_groups_and_unseen(self):
        mask=Image.new("L",(16,16))
        mask.putpixel((3,3),255)
        mask.save(self.p/"mask.png")
        self.cfg["groups"]={"actor":["mask.png"]*3}
        report=self.extract()
        self.assertEqual(report["unresolved_pixels"],1)
        self.assertEqual(report["channels"],["residual","actor"])
        with Image.open(self.p/"draft/unknown.png") as im:
            self.assertEqual(im.getpixel((3,3)),255)

    def test_offsets(self):
        from decompose import offset
        a=np.random.default_rng(4).integers(0,256,(32,32,3),dtype=np.uint8)
        region=np.zeros((32,32),bool)
        region[4:-4,4:-4]=True
        self.assertEqual(offset(a,np.roll(a,(1,-2),axis=(0,1)),region,3)[:2],(-2,1))

    def test_protected_region(self):
        mask=Image.new("L",(16,16),255)
        mask.save(self.p/"protect.png")
        self.cfg["protect"]="protect.png"
        self.assertEqual(self.extract()["changed_fraction"],[0,0,0])
