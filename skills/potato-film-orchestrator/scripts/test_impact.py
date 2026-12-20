import json
import shutil
from pathlib import Path
import tempfile
import unittest
from PIL import Image

from kling45 import export, packet


class Impact(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root=Path(folder.name)
        home=Path(__file__).resolve().parents[1]
        shutil.copytree(Path(__file__).resolve().parents[1]/"05-kling", self.root/"05-kling")
        self.src=self.root/"shot.json"
        self.src.write_bytes((home/"impact15.json").read_bytes())
        self.board=home/"impact15-board.json"
        self.data=json.loads(self.src.read_text(encoding="utf8"))
        self.shot=self.data["shots"][0]

    def test_order_and_mix(self):
        settings,text=packet(self.data,self.root)
        self.assertEqual(settings["duration"],15)
        self.assertEqual(set(settings["frames"]),{"First frame","Last frame"})
        self.assertNotIn("3.333",text)
        self.assertNotIn("秒",text)
        self.assertIn("同伴撤開",text)
        self.assertEqual(settings["editorial"][0]["beats"][0][1],48)
        self.assertNotIn("配樂。接觸給",text)
        out=self.root/"job"
        self.assertEqual(export(self.src,out,board=self.board)["status"],"blocked")
        notes=json.loads((out/"mix-cues.json").read_text(encoding="utf8"))
        self.assertEqual([x["frame"] for x in notes],[81,218])
        self.assertFalse((out/"prompt.txt").exists())

    def test_invalid_hits(self):
        hit=self.shot["impacts"][0]
        for key,value in (("contact",[60,"too early"]),("contact",[75,"not protected"]),
                          ("recoil",[79,"before"]),("level","peak"),("stakes",""),
                          ("result",[90,"same panel"]),("direction","")):
            with self.subTest(key=key):
                old=hit[key]
                hit[key]=value
                with self.assertRaises(ValueError):
                    packet(self.data,self.root)
                hit[key]=old

    def test_review_required_once(self):
        (self.root/"art").mkdir()
        for i in range(1,8):
            Image.new("RGB",(16,16),(i,0,0)).save(self.root/f"art/{i:02d}.png")
        export(self.src,self.root/"a",board=self.board)
        r=json.loads((self.root/"a/review-template.json").read_text(encoding="utf8"))
        r.update(silent_read=True,payload_checked=True)
        for c in r["checks"].values():
            c.update(matches_action=True,cast_and_props_correct=True,observation="fixture")
        receipt=self.root/"r.json"
        receipt.write_text(json.dumps(r))
        self.assertEqual(export(self.src,self.root/"b",board=self.board,receipt=receipt)["status"],"blocked")
        for c in r["impact_checks"].values():
            c.update(contact_readable=True,force_and_reaction=True,result_visible=True,evidence="fixture")
        receipt.write_text(json.dumps(r))
        self.assertEqual(export(self.src,self.root/"c",board=self.board,receipt=receipt)["status"],"reviewed_offline")
