import json
import shutil
import tempfile
import unittest
import wave
from pathlib import Path
from studio import build, plan, probe
from PIL import Image


class Studio(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.file = self.root / "movie.json"
        self.out = self.root / "cache"
        Image.new("RGB",(32,32)).save(self.root/"bg.png")
        Image.new("RGBA",(16,8),"red").save(self.root/"walk.png")
        self.film = dict(fps=24, size=[32,32], assets={
            "bg":dict(kind="plate",path="bg.png"),
            "a":dict(kind="sheet",path="walk.png",cols=2,rows=1,holds=[2,1])},
            shots=[dict(id="one",plate="bg",frames=25),
                   dict(id="two",plate="bg",frames=23,layers=[dict(asset="a",loop=True,to=[20,0])])])
        self.save()

    def save(self):
        self.file.write_text(json.dumps(self.film))

    def test_lengths(self):
        for minutes in [1,5,10,30,60,120]:
            self.film["shots"] = [dict(id=f"s{i}",plate="bg",frames=24*10)
                                  for i in range(minutes*6)]
            self.save()
            r = plan(self.file,self.out)[2]
            self.assertEqual(r["seconds"], minutes*60)
            self.assertEqual(len(r["originals"]),2)

    def test_duplicate(self):
        self.film["shots"][1]["id"]="one"
        self.save()
        with self.assertRaises(ValueError):
            plan(self.file,self.out)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "Requires FFmpeg")
    def test_resume(self):
        (self.root/"walk.png").unlink()
        with self.assertRaisesRegex(ValueError,"Incomplete"):
            build(self.file,self.out)
        Image.new("RGBA",(16,8),"blue").save(self.root/"walk.png")
        self.assertEqual([j["state"] for j in plan(self.file,self.out)[2]["shots"]],["cached","ready"])
        result = build(self.file,self.out)
        self.assertEqual(result,build(self.file,self.out))
        self.assertEqual(probe(result,"v:0")["avg_frame_rate"],"24/1")
        Image.new("RGBA",(16,8),"green").save(self.root/"walk.png")
        self.assertEqual([j["state"] for j in plan(self.file,self.out)[2]["shots"]],["cached","ready"])
        shutil.copy(result,self.root/"old.mp4")
        with wave.open(str(self.root/"mix.wav"),"wb") as w:
            w.setparams((1,2,16000,0,"NONE",""))
            w.writeframes(bytes(32000))
        self.film["assets"].update(old=dict(kind="clip",path="old.mp4"),mix=dict(kind="audio",path="mix.wav"))
        self.film["audio"]="mix"
        self.film["shots"].insert(0,dict(id="old",clip="old",frames=48))
        self.save()
        final = build(self.file,self.out,3)
        self.assertEqual(probe(final,"v:0")["nb_frames"],"96")
        self.assertEqual(probe(final,"a:0")["codec_type"],"audio")
        self.assertTrue(result.exists())

    def test_whole_scene(self):
        from io import BytesIO
        from studio import frames
        grid = Image.new("RGB", (48,32))
        for i in range(24):
            x,y = (i%6)*8,(i//6)*8
            grid.paste((i,0,0),(x+1,y+1,x+7,y+7))
        grid.save(self.root/"grid.png")
        asset = dict(kind="scene",path="grid.png",cols=6,rows=4,inset=1,hold=24)
        shot = dict(id="field",scene="field",frames=576)
        self.film = dict(fps=24,size=[6,6],assets=dict(field=asset),shots=[shot])
        self.save()
        cfg, paths, r = plan(self.file,self.out)
        self.assertEqual((len(r["originals"]),r["seconds"]),(1,24))
        buf = BytesIO()
        frames(shot,cfg,paths,buf)
        self.assertEqual(buf.getvalue(),b"".join(bytes([i,0,0])*36*24 for i in range(24)))
        del asset["hold"]
        asset["holds"] = [23,25]*12
        self.save()
        self.assertNotEqual(plan(self.file,self.out)[2]["shots"][0]["key"],r["shots"][0]["key"])
        for field,value in [("inset",4),("cols",5),("holds",[2]*24)]:
            old=asset[field]
            asset[field]=value
            self.save()
            with self.assertRaises(ValueError):
                plan(self.file,self.out)
            asset[field]=old
        shot["layers"]=[]
        self.save()
        with self.assertRaises(ValueError):
            plan(self.file,self.out)

    def master_setup(self):
        self.film["assets"] = dict(bg=dict(kind="master",path="bg.png"),
                                   air=dict(kind="mask",path="air.png"))
        mask = Image.new("L",(32,32))
        mask.paste(255,(16,0,32,32))
        mask.save(self.root/"air.png")
        self.film["shots"] = [dict(id="field",master="bg",frames=6,
            motion=dict(mask="air",density=70,seed=8,wind=[30,-5],gust=.5)),
            dict(id="still",master="bg",frames=6)]
        self.save()

    def test_protection(self):
        from studio import frames
        from io import BytesIO
        self.master_setup()
        cfg,paths,r=plan(self.file,self.out)
        self.assertEqual(len(r["originals"]),1)
        self.assertEqual(r["routes"],{"field":"A+B","still":"A"})
        def pixels():
            buf=BytesIO()
            frames(cfg["shots"][0],cfg,paths,buf)
            return buf.getvalue()
        data=pixels()
        self.assertEqual(data,pixels())
        self.assertTrue(any(data))
        self.assertFalse(any(data[i:i+48]!=bytes(48) for i in range(0,len(data),96)))
        Image.new("L",(32,32)).save(self.root/"air.png")
        changed=plan(self.file,self.out)[2]
        self.assertNotEqual(r["shots"][0]["key"],changed["shots"][0]["key"])
        self.assertEqual(r["shots"][1]["key"],changed["shots"][1]["key"])

    def test_unsafe_camera_or_motion(self):
        self.master_setup()
        shot=self.film["shots"][0]
        for field,value in [("camera",dict(reason="focus",**{"from":[0,0,32,32],"to":[8,8,30,30]})),
                           ("layers",[]),("motion",dict(mask="bg")),("motion",dict(mask="air",gust=2))]:
            shot[field]=value
            self.save()
            with self.assertRaises(ValueError):
                plan(self.file,self.out)
            del shot[field]

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "Requires FFmpeg")
    def test_cinematic_build(self):
        self.master_setup()
        self.film["shots"][0]["camera"]={"from":[0,0,32,32],"to":[2,2,28,28],"reason":"reveal"}
        self.save()
        self.assertEqual(probe(build(self.file,self.out),"v:0")["nb_frames"],"12")
        (self.root/"air.png").unlink()
        self.assertEqual([j["state"] for j in plan(self.file,self.out)[2]["shots"]],["blocked","cached"])
