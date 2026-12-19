"""Small local fixtures, no installed GPU or paid service required."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image
from reel import execute


class ReelTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.parent=Path(temp.name)
        self.src=self.parent/'reel.json'
        self.dest=self.parent/'trial'
        self.exe=self.parent/'mock_backend'
        self.exe.write_bytes(b'test only')
        self.model=self.parent/'weights'
        self.model.mkdir()
        (self.model/'m').write_bytes(b'not a model')
        self.plan=dict(fps=24,range=[300,319],cuts=[310],protected=[[300,300],[310,312]],layers=[])
        for i,name in enumerate(['A','B']):
            base=self.parent/name
            base.mkdir()
            for f in [1,3]:
                Image.new('RGB',(33,44),(i+16,f,50)).save(base/f'{f}.png')
            data=dict(shot=name,fps=24,frames=3,protected=[],keys=[[1,'1.png','mid'],[3,'3.png','end']])
            (base/'shot.json').write_text(json.dumps(data))
            self.plan['layers'].append(dict(plan=f'{name}/shot.json',track='main',foreground_only=True,
                                            starts=[303,307] if not i else [314]))
        self.a,self.b=self.plan['layers']

    def run_reel(self, write=True):
        self.src.write_text(json.dumps(self.plan))
        return execute(self.src,self.dest if write else None,self.exe,self.model,gpu=1)

    def fake(self,args,**kwargs):
        self.assertEqual(args[-4:], ['-g','1','-s','0.5'])
        with Image.open(args[2]) as left:
            size=left.size
        Image.new('RGB',size,(19,2,50)).save(args[6])

    def test_recurrence(self):
        with patch('interpolate.subprocess.run',side_effect=self.fake) as engine:
            result=self.run_reel()
            self.assertEqual(engine.call_count,2)
        self.assertEqual(result['candidate_frames'],[304,308,315])
        self.assertEqual(result['planned_midpoints'],2)
        self.assertTrue(all(layer['foreground_only'] for layer in result['layers']))
        self.assertEqual(result['status'],'HUMAN_REVIEW_PENDING')
        self.assertTrue((self.dest/'reel.json').is_file())
        with self.assertRaisesRegex(ValueError,'new output'):
            self.run_reel()

    def test_plan_only(self):
        with patch('interpolate.subprocess.run') as engine:
            self.assertEqual(self.run_reel(False)['status'],'PLAN_ONLY')
            engine.assert_not_called()
        self.assertFalse(self.dest.exists())

    def test_plate_by_default_even_when_last_job_is_unbound(self):
        del self.b['foreground_only']
        with patch('interpolate.subprocess.run') as engine:
            for ready in [False,True]:
                with self.assertRaisesRegex(ValueError,'missing plate_guard'):
                    self.run_reel(ready)
            engine.assert_not_called()
        self.assertFalse(self.dest.exists())
        self.b.update(foreground_only=False)
        with self.assertRaisesRegex(ValueError,'missing plate_guard'):
            self.run_reel(False)

    def test_exception_is_explicit_and_never_bypasses_existing_locks(self):
        for value in [1,'true',None]:
            self.b.update(foreground_only=value)
            with self.assertRaisesRegex(ValueError,'boolean'):
                self.run_reel(False)
        self.b.update(foreground_only=True)
        shot=self.parent/self.b['plan']
        spec=json.loads(shot.read_text())
        shot.write_text(json.dumps(dict(spec,mid_layer='foreground')))
        with self.assertRaisesRegex(ValueError,'locked plate'):
            self.run_reel(False)
        shot.write_text(json.dumps(spec))
        shot.with_name('plate-lock.json').write_text('{}')
        with self.assertRaisesRegex(ValueError,'missing plate_guard'):
            self.run_reel(False)

    def test_bound_layer_evidence_and_background_mismatch(self):
        self.plan['layers']=[self.b]
        del self.b['foreground_only']
        folder=self.parent/'B'
        def sha(path):
            return hashlib.sha256(path.read_bytes()).hexdigest()
        base=Image.new('RGB',(33,44),(17,1,50))
        base.save(folder/'plate.png')
        mask=Image.new('L',base.size)
        mask.paste(255,(0,0,3,4))
        (folder/'masks').mkdir()
        for i in (1,2,3):
            mask.save(folder/'masks'/f'{i:06d}.png')
        base.putpixel((1,1),(17,3,50))
        base.save(folder/'3.png')
        lock=folder/'plate-lock.json'
        lock.write_text(json.dumps(dict(shot='B',global_start=314,range=[1,3],plate='plate.png',
                                       plate_sha256=sha(folder/'plate.png'),mattes='masks',
                                       max_motion_pixels=20,probes=[dict(id='corner',frames=[1,3],
                                                                      roi=[6,1,28,39])])))
        plan=folder/'shot.json'
        spec=json.loads(plan.read_text())
        spec.update(protected=[[1,3]],keys=[[1,'1.png','hold'],[3,'3.png','end']],
                    plate_guard=dict(path=lock.name,sha256=sha(lock),
                                     mattes_sha256=hashlib.sha256(
                                         bytes.fromhex(sha(folder/'masks'/'000001.png'))*3).hexdigest()))
        plan.write_text(json.dumps(spec))
        info=self.run_reel()
        self.assertFalse(info['layers'][0]['foreground_only'])
        for variant in ['original','candidate']:
            self.assertTrue((self.dest/'0001'/variant/'background.json').is_file())
        self.b.update(foreground_only=True)
        self.dest=self.parent/'broken'
        base.putpixel((10,16),(17,4,50))
        base.save(folder/'3.png')
        with self.assertRaisesRegex(ValueError,'blocked at'):
            self.run_reel()
        self.assertFalse((self.dest/'reel.json').exists())

    def test_other_track_same_time(self):
        self.b.update(starts=[303],track='rear')
        self.assertEqual(self.run_reel(False)['candidate_frames'],[304,308])

    def test_preflight_before_any_gpu(self):
        self.b['starts']=[309]
        with patch('interpolate.subprocess.run') as engine:
            with self.assertRaisesRegex(ValueError,'cut'):
                self.run_reel()
            engine.assert_not_called()
        self.assertFalse(self.dest.exists())

    def test_protection_includes_neighbours(self):
        for first in [314,315,316]:
            with self.subTest(first=first):
                self.plan['protected']=[[first,first]]
                with self.assertRaisesRegex(ValueError,'protected'):
                    self.run_reel()

    def test_missing_last_shot(self):
        self.b['plan']='missing/shot.json'
        with self.assertRaisesRegex(ValueError,'local'):
            self.run_reel()

    def test_duplicate_lane(self):
        self.b['starts']=[303]
        with self.assertRaisesRegex(ValueError,'overlap'):
            self.run_reel()

    def test_stop_on_error(self):
        with patch('interpolate.subprocess.run',side_effect=OSError('mock failed')):
            with self.assertRaises(OSError):
                self.run_reel()
        self.assertFalse((self.dest/'reel.json').exists())

    def test_bad_inputs(self):
        for key,value in [('cuts',[309,309]),('fps',48),('range',[True,1]),('protected',[[0,500]])]:
            old=self.plan[key]
            with self.subTest(key=key):
                self.plan[key]=value
                with self.assertRaises(ValueError):
                    self.run_reel()
            self.plan[key]=old


if __name__=='__main__':
    unittest.main()
