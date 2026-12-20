import json
import unittest
from pathlib import Path
from virtual_camera import plan


class CameraTests(unittest.TestCase):
    def test_timeline(self):
        config = json.loads((Path(__file__).resolve().parents[1]/"camera15.json").read_text())
        frames = plan(config, 1920, 1080, 360)
        self.assertEqual(len(frames), 360)
        self.assertEqual([s for s, _ in frames[217:220]], [218]*3)
        self.assertEqual(frames[-1], (360, [0,0,1,1]))
        self.assertEqual(frames[80][0], 81)

    def test_cut_and_protection(self):
        shot = {"keys":[[1,3,.5,.5,1], [2,6,.5,.5,1]]}
        second = {"keys":[[1,9,1,.5,2], [2,10,1,.5,2]]}
        config = {"id":"shot", "shots":[shot, second]}
        frames = plan(config, 320, 180, 10)
        self.assertEqual([s for s,_ in frames], [3,6,9,10])
        self.assertEqual(frames[2][1], [.5,.25,1,.75])
        shot["protect"] = [4]
        with self.assertRaisesRegex(ValueError, "skipped"):
            plan(config, 320, 180, 10)
        shot["protect"] = []
        second["safe"] = [[1,2,0,.4,.6,.6]]
        with self.assertRaisesRegex(ValueError, "cropped"):
            plan(config, 320, 180, 10)
