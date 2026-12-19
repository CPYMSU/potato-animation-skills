import json
from pathlib import Path
import tempfile
import unittest
from PIL import Image

try:
    import numpy as np
except ImportError:
    np=None


@unittest.skipIf(np is None,"Optional mask dependencies")
class AutomaticMasks(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root=Path(folder.name)
        self.src=self.root/"reverse.json"
        self.src.write_text(json.dumps({"drawings":["1.png","2.png","3.png"],"holds":[2,3,4]}))
        for i in range(1,4):
            Image.new("RGB",(32,24)).save(self.root/f"{i}.png")

    def test_semantic_tracks_to_timeline(self):
        from auto_masks import associate,emit
        from studio import plan
        samples=[]
        for i in range(3):
            p=np.zeros((24,32),bool)
            p[3:15,2+i:10+i]=True
            b=np.zeros_like(p)
            b[1:4,20:24]=True
            samples.append([("person",p,.9),("bird",b,.8)] if i!=1 else [("person",p,.8)])
        film=emit(self.src,self.root/"job",associate(samples,3),"fixture",{})
        _,_,r=plan(film,self.root/"work")
        self.assertEqual(r["frames"],9)
        self.assertEqual(len(r["registered"]["recovered"]["tracks"]),3)
        groups=json.loads((film.parents[1]/"reverse.json").read_text())["groups"]
        self.assertIsNone(groups["bird_02"][1])
        self.assertTrue(groups["bird_02"][2])

    def test_toon_and_alpha(self):
        from auto_masks import components_from_labels
        a=np.zeros((3,6,8,2))
        a[:,2:4,1:4,1]=1
        result=list(components_from_labels(a,3,2,(32,24)))
        self.assertEqual(len(result),3)
        self.assertEqual(result[0][2].sum(),96)
        for i in range(3):
            im=Image.new("RGBA",(8,6))
            im.putpixel((1,1),(0,0,0,255))
            im.save(self.root/f"{i}.obj.1.png")
        self.assertEqual(next(components_from_labels(a,3,2,(32,24),self.root))[2].sum(),16)

    def test_no_silent_fallback(self):
        from auto_masks import emit,inputs
        with self.assertRaisesRegex(ValueError,"No masks"):
            emit(self.src,self.root/"missing",[],"fixture",{})
        self.assertFalse((self.root/"missing/layers").exists())
        self.src.write_text('{"groups":{"actor":[]}}')
        with self.assertRaisesRegex(ValueError,"Existing masks"):
            inputs(self.src)
