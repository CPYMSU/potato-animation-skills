import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from PIL import Image
from kling45 import export, packet
from studio import build, probe


class Kling(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.src=Path(__file__).resolve().parents[1]/"kling45.json"
        shutil.copytree(self.src.parent/"05-kling",self.root/"05-kling")
        self.data=json.loads(self.src.read_text(encoding="utf8"))

    def test_first_last(self):
        a,p=packet(self.data,self.root)
        self.assertEqual((a["status"],a["resolution"],a["duration"]),("missing_reference","480p Draft",10))
        self.assertNotIn("8–10 秒",p)
        self.data["shots"][0]["timing"]="windows"
        self.assertEqual(p,packet(self.data,self.root)[1])
        self.assertNotIn(".png",p)
        (self.root/"art").mkdir()
        for path in ("art/wheatfield.png","end.png"):
            Image.new("RGB",(32,18)).save(self.root/path)
        self.data["last_frame"]="end.png"
        a,p=packet(self.data,self.root,True)
        self.assertEqual((len(a["frames"]),a["status"],a["resolution"]),(2,"prepared_offline","1080p"))
        Image.new("RGB",(10,100)).save(self.root/"end.png")
        with self.assertRaises(ValueError):
            packet(self.data,self.root)

    def test_isolated_copy(self):
        shot=self.data["shots"][0]
        self.data["style"]="INTERNAL"
        shot.update(performance="INTERNAL",camera="INTERNAL",opening="INTERNAL",
                    ending="INTERNAL",sound=[[1,"INTERNAL"]])
        shot["beats"][0][3]="INTERNAL"
        settings,text=packet(self.data,self.root)
        self.assertNotIn("INTERNAL",text)
        self.assertEqual(settings["editorial"][0]["beats"],shot["beats"])
        path=self.root/"05-kling/wheatfield_01.json"
        self.assertEqual(text.strip(),json.loads(path.read_text(encoding="utf8"))["prompt"])
        self.data["shots"].append(dict(shot,shot="other"))
        with self.assertRaisesRegex(ValueError,"One shot"):
            packet(self.data,self.root)
        self.data["shots"].pop()
        for bad in (dict(shot="other",prompt="wrong"),
                    dict(shot=shot["shot"],prompt="ok",lore="secret"),
                    dict(shot=shot["shot"],prompt="")):
            path.write_text(json.dumps(bad))
            with self.assertRaises(ValueError):
                packet(self.data,self.root)
        path.unlink()
        with self.assertRaisesRegex(ValueError,"Missing"):
            packet(self.data,self.root)

    def test_limits(self):
        self.data.pop("first_frame")
        self.data["mode"]="text"
        shot=self.data["shots"][0]
        for n in (48,72,73,1080,1104):
            shot["frames"]=n
            shot["beats"]=[[1,n,"hold","test"]]
            if n in (72,1080):
                self.assertEqual(packet(self.data,self.root)[0]["duration"],n//24)
            else:
                with self.assertRaises(ValueError):
                    packet(self.data,self.root)
        self.data["intermediate_frames"]=[]
        with self.assertRaisesRegex(ValueError,"Only Keyframes"):
            packet(self.data,self.root)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"Needs FFmpeg")
    def test_import(self):
        video=self.root/"original.mp4"
        mix=self.root/"mix.wav"
        subprocess.run(["ffmpeg","-v","error","-f","lavfi","-i","color=s=64x36:r=24:d=10",
                        "-f","lavfi","-i","anullsrc=r=16000:cl=mono:d=10","-map","0:v",str(video),
                        "-map","1:a",str(mix)],check=True)
        job=self.root/"version"
        export(self.src,job,video=video,mix=mix)
        out=build(job/"film.json",self.root/"work")
        self.assertEqual(int(probe(out,"v:0")["nb_frames"]),240)
        self.assertEqual(probe(out,"a:0")["codec_type"],"audio")
        with self.assertRaises(ValueError):
            export(self.src,job)
        self.data["shots"][0]["frames"]=72
        self.data["shots"][0]["beats"]=[[1,72,"hold","test"]]
        other=self.root/"short.json"
        other.write_text(json.dumps(self.data))
        with self.assertRaisesRegex(ValueError,"duration mismatch"):
            export(other,self.root/"bad",video=video)
        self.assertFalse((self.root/"bad").exists())
