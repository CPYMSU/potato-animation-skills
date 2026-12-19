from pathlib import Path
import tempfile
import unittest

from PIL import Image

from lab import discover, ROOT, plan, write, trial, read, compare, transfer


class LabTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.d = Path(self.tmp.name)
        self.master = self.d/'master.png'
        Image.new('RGBA',(20,20),'red').save(self.master)
        self.spec = read(ROOT/'potato-action-sheet/walk.json')
        self.spec['phases'] = [f'wing test {i}' for i in range(12)]

    def inputs(self, mode, tag='a', uneven=False, tone=30):
        job = plan(self.spec, 'bird', 'test cycle', self.master, mode)
        request = self.d/(tag+'.json')
        write(request, job)
        files = []
        for j, item in enumerate(job['jobs']):
            im = Image.new('RGBA',(item['cols']*20+int(uneven),item['rows']*20))
            for i in range(item['last']-item['first']+1):
                x,y = i%item['cols']*20, i//item['cols']*20
                im.paste((tone,item['first']+i,40,255),(x+6,y+6,x+14,y+14))
            file = self.d/f'{tag}-{j}.png'
            im.save(file)
            files.append(file)
        return request,self.master,files,self.d/tag

    def test_modes(self):
        for m, count in [('sheet',1),('strips',2),('locked',12)]:
            args = self.inputs(m,m)
            r = trial(*args)
            self.assertEqual(r['jobs'],count)
            self.assertEqual(r['status'],'HUMAN_REVIEW_PENDING')
            self.assertEqual(compare([args[-1]])[0]['pending'],1)
            self.assertEqual(transfer([args[-1]],'human'),[])
            self.assertEqual(read(args[-1]/'play/timeline.json')['frames'],24)

    def test_padding(self):
        args=self.inputs('sheet',uneven=True)
        trial(*args)
        with Image.open(args[-1]/'atlas.png') as atlas:
            self.assertEqual(atlas.size,(84,60))

    def test_chroma(self):
        args=self.inputs('strips')
        r=trial(*args,chroma=[30,1,40])
        self.assertEqual(r['status'],'BLOCKED')
        self.assertEqual(r['repair'][0]['cell'],1)
        self.assertFalse((args[-1]/'play').exists())
        self.assertEqual(compare([args[-1]])[0]['blocked'],1)

    def test_incomplete(self):
        args=self.inputs('strips')
        args[2].pop()
        with self.assertRaisesRegex(ValueError,'one RGBA'):
            trial(*args)

    def test_wrong_master(self):
        args=self.inputs('sheet')
        self.master.write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError,'master'):
            trial(*args)

    def test_trial_reuse(self):
        a=self.inputs('sheet')
        b=self.inputs('sheet','b')
        trial(*a)
        trial(*b)
        with self.assertRaisesRegex(ValueError,'duplicate trial'):
            compare([a[-1],b[-1]])

    def test_transfer(self):
        args=self.inputs('sheet')
        r=trial(*args)
        write(args[-1]/'review.json',dict(trial_id=r['trial_id'],verdict='accepted',
                                          evidence='synthetic test only'))
        proposal=transfer([args[-1]],'human')[0]
        self.assertEqual(proposal['status'],'PILOT_REQUIRED')
        self.assertEqual(proposal['source']['subject'],'bird')
        self.assertIn('hip continuity',proposal['checks'])
        (args[-1]/'play/001.png').write_bytes(b'x')
        with self.assertRaisesRegex(ValueError,'changed playback'):
            compare([args[-1]])

    def test_stale(self):
        args=self.inputs('locked')
        trial(*args)
        write(args[-1]/'review.json',dict(trial_id='old',verdict='accepted',evidence='test'))
        with self.assertRaisesRegex(ValueError,'invalid review'):
            compare([args[-1]])

    def test_bad_pose(self):
        args=self.inputs('locked')
        args[2][1].write_bytes(args[2][0].read_bytes())
        result=trial(*args)
        self.assertEqual(result['status'],'BLOCKED')
        self.assertIn('duplicate',result['repair'][0]['reasons'][0])

    def test_no_overwrite(self):
        args=self.inputs('sheet')
        trial(*args)
        with self.assertRaisesRegex(ValueError,'new output'):
            trial(*args)

    def test_controlled(self):
        a=self.inputs('sheet')
        b=self.inputs('strips','b',tone=100)
        self.assertEqual(trial(*a)['case_id'],trial(*b)['case_id'])
        self.assertEqual(len(compare([a[-1],b[-1]])),2)

    def test_discovery(self):
        (self.d/'report.json').write_text('{}')
        args=self.inputs('sheet')
        trial(*args)
        self.assertEqual(discover(self.d),[args[-1]])
        self.assertEqual(transfer(discover(self.d),'human'),[])

    def test_changed_generation_settings(self):
        a=plan(self.spec,'human','walk',self.master,'sheet',cohort='version-a')
        b=plan(self.spec,'human','walk',self.master,'sheet',cohort='version-b')
        self.assertNotEqual(a['case_id'],b['case_id'])
