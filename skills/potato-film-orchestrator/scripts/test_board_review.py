import json
import shutil
import tempfile
from pathlib import Path
import unittest
from PIL import Image
from kling45 import export


class Board(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root=Path(t.name)
        shutil.copytree(Path(__file__).resolve().parents[1]/"05-kling", self.root/"05-kling")
        self.src=self.root/"shot.json"
        self.data=json.loads((Path(__file__).resolve().parents[1]/"kling45.json").read_text(encoding="utf8"))
        self.data.pop("first_frame")
        self.board=dict(opening={"item":"iron"},locks={"item":"iron"},ending={"progress":4},
                        panels=[],forbidden=["late"],needs_intermediate=True)
        self.multi=dict(model="Kling 4.0",resolution="1080p",files=[],verified_limit=4)
        s=self.data["shots"][0]
        for i,(a,b,kind,action) in enumerate(s["beats"],1):
            path=f"{i}.png"
            Image.new("RGB",(16,16),(i,0,0)).save(self.root/path)
            self.multi["files"].append(path)
            self.board["panels"].append(dict(id=str(i),image=path,beat=[s["shot"],a,b],
                meaning="test",visible=action,cast=["lead"],after={"progress":i}))

    def deliver(self,name,receipt=None):
        for path,data in [("shot",self.data),("board",self.board),("multi",self.multi)]:
            (self.root/(path+".json")).write_text(json.dumps(data))
        dest=self.root/name
        export(self.src,dest,board=self.root/"board.json",receipt=receipt,
               multi=self.root/"multi.json" if self.multi else None)
        return json.loads((dest/"preflight.json").read_text())

    def test_bind_inputs(self):
        self.assertEqual(self.deliver("a")["status"],"blocked")
        self.assertFalse((self.root/"a/prompt.txt").exists())
        r=json.loads((self.root/"a/review-template.json").read_text())
        r.update(silent_read=True,payload_checked=True)
        for c in r["checks"].values():
            c.update(matches_action=True,cast_and_props_correct=True,observation="fixture")
        receipt=self.root/"review.json"
        receipt.write_text(json.dumps(r))
        self.assertEqual(self.deliver("b",receipt)["status"],"reviewed_offline")
        self.assertTrue((self.root/"b/prompt.txt").exists())
        Image.new("RGB",(16,16),"blue").save(self.root/"2.png")
        self.assertEqual(self.deliver("c",receipt)["status"],"blocked")

    def test_reject_story_and_continuity(self):
        self.board["segment"]=2
        self.board["panels"][0]["cast"].append("late")
        self.board["panels"][1]["after"]["item"]="claw"
        self.multi["files"].reverse()
        self.multi["verified_limit"]=2
        issues=" ".join(self.deliver("blocked")["issues"])
        for fragment in ["提前","固定設定","上一段","順序","超限"]:
            self.assertIn(fragment,issues)

    def test_keyframes_not_multiref(self):
        self.multi=None
        self.data.update(first_frame="1.png",last_frame="4.png")
        self.assertIn("中間動作圖"," ".join(self.deliver("blocked")["issues"]))
