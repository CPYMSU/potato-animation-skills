import json
import shutil
import tempfile
import unittest
from io import BytesIO
from pathlib import Path
from PIL import Image

from cels import guide
from studio import plan, frames, build, probe


class Registered(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.src = root/"film.json"
        self.out = root/"work"
        self.cfg = json.loads((Path(__file__).resolve().parents[1]/"dialogue.json").read_text(encoding="utf8"))
        self.cfg["size"]=[32,32]
        layout=self.cfg["layouts"]["gate"]
        layout.update(horizon=10,blocks=[],anchors={"eyes":[12,7],"mouth":[14,14]})
        self.shot=self.cfg["shots"][0]
        (root/"art").mkdir()
        for key,a in self.cfg["assets"].items():
            if a["kind"]=="master":
                im=Image.new("RGB",(32,32))
            else:
                offset=1 if key=="closed" else 2
                a["peg"]=[offset,offset]
                im=Image.new("L" if "swatch" in a else "RGBA",(5,5))
                im.putpixel((offset,offset),255 if im.mode=="L" else (255,0,0,255))
            im.save(root/a["path"])

    def run_plan(self):
        self.src.write_text(json.dumps(self.cfg),encoding="utf8")
        return plan(self.src,self.out)

    def test_pins_palette_and_holds(self):
        cfg,paths,report=self.run_plan()
        self.assertIn("mouth",guide(cfg,"gate"))
        self.assertEqual(report["routes"]["gate_01"],"A+D(cels)")
        buf=BytesIO()
        frames(self.shot,cfg,paths,buf)
        raw=buf.getvalue()
        def at(i,x,y):
            j=(i*1024+y*32+x)*3
            return raw[j:j+3].hex()
        self.assertEqual(at(11,14,14),"4e2632")
        self.assertEqual(at(12,14,14),"ff0000")
        self.assertEqual(at(18,14,14),"4e2632")
        self.assertEqual(at(30,12,7),"ff0000")
        self.assertEqual(at(30,13,7),"000000")
        key=report["shots"][0]["key"]
        self.cfg["palettes"]["night"]["ink"]="#ffffff"
        self.assertEqual(self.run_plan()[2]["shots"][0]["key"],key)
        self.shot["palette"]="night"
        self.assertNotEqual(self.run_plan()[2]["shots"][0]["key"],key)

    def test_reject(self):
        for obj,field,bad in [(self.shot,"frames",47),(self.cfg["assets"]["closed"],"version","other"),
                              (self.cfg["assets"]["eyes"],"peg",[5,5]),(self.cfg["assets"]["gate"],"layout","other"),
                              (self.cfg["palettes"]["dusk"],"ink","red")]:
            before=obj[field]
            obj[field]=bad
            with self.assertRaises(ValueError):
                self.run_plan()
            obj[field]=before

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"Requires FFmpeg")
    def test_build(self):
        self.shot["camera"]={"from":[0,0,32,32],"to":[4,4,24,24],"reason":"focus"}
        self.run_plan()
        self.assertEqual(probe(build(self.src,self.out),"v:0")["nb_frames"],"48")
