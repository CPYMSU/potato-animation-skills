"""Run with python -B test_audit.py. Set POTATO_REVIEW_BROWSER=chromium for offline Node Playwright."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from PIL import Image

from audit import scan


class AuditTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.source = self.root / '原圖 #1%'
        self.source.mkdir()
        self.ref = self.root / 'approved.png'
        self.spec = self.root / 'plan.json'
        self.dest = self.root / 'review'
        self.base = Image.new('RGBA', (64, 48), (8, 0, 230, 255))
        self.base.save(self.ref)
        for number in (43, 44, 45):
            self.base.save(self.frame(number))
        self.rule = dict(id='手指', roi=[5, 5, 60, 38], frames=[43, 45],
                         reference=self.ref.name, threshold=0, pixels=0)
        self.plan = dict(range=[43, 45], fps=24, checks=[self.rule])

    def frame(self, n):
        return self.source / f'{n:06d}.png'

    def run_plan(self, dest=None):
        self.spec.write_text(json.dumps(self.plan), encoding='utf-8-sig')
        return scan(self.spec, self.source, dest or self.dest)

    def test_static_patch_thin_line_and_alpha(self):
        # A stable rectangle never changes between adjacent frames.
        for i in (43, 44, 45):
            image = self.base.copy()
            image.paste((8, 255, 230, 255), (15, 15, 26, 24))
            image.putpixel((60, 23), (0, 0, 0, 255))  # right edge excluded
            if i == 44:
                image.paste((8, 0, 230, 1), (5, 5, 6, 38))
            if i == 45:
                image.putpixel((59, 37), (8, 0, 230, 254))
            image.save(self.frame(i))
        self.plan['checks'].append(dict(self.rule, id='接縫', roi=[5, 5, 6, 38], frames=[44, 44]))
        self.plan['checks'].append(dict(self.rule, id='殘影', roi=[59, 37, 60, 38]))
        result = self.run_plan()
        self.assertEqual(result['warnings'], [[43, '手指'], [44, '手指'], [44, '接縫'],
                                             [45, '手指'], [45, '殘影']])
        items = [row['checks'][0] for row in result['frames']]
        self.assertEqual([item['changed'] for item in items], [99, 132, 100])
        self.assertEqual([item['bounds'] for item in items],
                         [[15, 15, 26, 24], [5, 5, 26, 38], [15, 15, 60, 38]])
        self.assertEqual(items[0]['peak'], 255)
        self.assertEqual(items[0]['peak_at'], [15, 15])
        self.assertEqual(result['frames'][2]['checks'][1]['peak'], 1)

    def test_sync_and_budget(self):
        refs = self.root / 'approved'
        refs.mkdir()
        for i in (43, 44, 45):
            frame = Image.new('RGB', self.base.size, (0, i, 0))
            frame.save(refs / f'{i}.png')
            frame.putpixel((5, 5), (0, i, 10))  # threshold is inclusive
            for x in range(1, i-42):
                frame.putpixel((x+5, 5), (0, i, 11))
            frame.save(self.frame(i))
        self.rule.update(reference=refs.name, threshold=10, pixels=1)
        result = self.run_plan()
        self.assertEqual(result['warnings'], [[45, '手指']])
        self.assertEqual([r['checks'][0]['changed'] for r in result['frames']], [0, 1, 2])
        self.assertEqual(result['frames'][1]['checks'][0]['bounds'], [6, 5, 7, 6])

    def test_evidence_paths_manual_and_reuse(self):
        self.plan['checks'].append(dict(id='</script>', roi=[0, 0, 64, 48], frames=[44, 44]))
        result = self.run_plan()
        self.assertEqual(result, json.loads((self.dest / 'audit.json').read_text(encoding='utf8')))
        self.assertEqual(result['status'], 'REVIEW_REQUIRED')
        self.assertEqual(result['manual'], ['</script>'])
        self.assertFalse(result['warnings'])
        self.assertEqual(result['spec_sha256'], sha256(self.spec.read_bytes()).hexdigest())
        row = result['frames'][0]
        self.assertEqual(row['sha256'], sha256(self.frame(43).read_bytes()).hexdigest())
        self.assertEqual(row['checks'][0]['reference_sha256'], sha256(self.ref.read_bytes()).hexdigest())
        self.assertIn('%20%231%25', row['src'])
        html = (self.dest / 'index.html').read_text(encoding='utf8')
        self.assertNotIn('/*FRAMES*/', html)
        self.assertEqual(html.count('</script>'), 1)
        with self.assertRaises(FileExistsError):
            self.run_plan()

    def test_manual_and_partial_checks(self):
        del self.rule['reference']
        self.rule.update(frames=[44, 44], pixels=1)
        with self.assertRaisesRegex(ValueError, 'reference'):
            self.run_plan()
        self.rule.update(pixels=0, id='手　指')
        result = self.run_plan()
        self.assertEqual(result['manual'], ['手　指'])
        self.assertEqual([len(row['checks']) for row in result['frames']], [0, 1, 0])
        self.assertNotIn('warning', result['frames'][1]['checks'][0])

    def test_bad_plan(self):
        for key, bad in [('id', ''), ('id', 2), ('id', 'x\nx'), ('roi', [-1, 0, 1, 2]),
                         ('roi', [False, 0, 1, 2]), ('roi', [1, 2]), ('roi', [5, 0, 5, 1]),
                         ('roi', [1, 2, 65, 6]), ('roi', [1, 2, 5, 49]),
                         ('frames', [42, 45]), ('frames', [44, 46]), ('frames', [45, 44]),
                         ('reference', None), ('reference', ' '), ('refernce', 'typo'),
                         ('threshold', True), ('threshold', 255), ('threshold', -1),
                         ('pixels', -1), ('pixels', 55*33), ('pixels', .5)]:
            self.plan['checks'] = [{**self.rule, key: bad}]
            with self.subTest(key=key, value=bad), self.assertRaises(ValueError):
                self.run_plan()
        self.plan['checks'] = [self.rule, self.rule.copy()]
        with self.assertRaises(ValueError):
            self.run_plan()
        self.plan['checks'] = [self.rule]
        for key, bad in [('fps', True), ('fps', 0), ('range', [-1, 45]), ('range', [45, 44]),
                         ('range', {'a': 1, 'b': 2}), ('checks', []), ('checks', [None])]:
            before = self.plan[key]
            self.plan[key] = bad
            with self.subTest(key=key, value=bad), self.assertRaises(ValueError):
                self.run_plan()
            self.plan[key] = before
        self.assertFalse(self.dest.exists())
        self.spec.write_text('{"fps":24,"fps":1}', encoding='utf8')
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            scan(self.spec, self.source, self.dest)

    def test_sequence(self):
        self.frame(44).unlink()
        with self.assertRaisesRegex(ValueError, 'missing'):
            self.run_plan()
        self.base.save(self.frame(44))
        self.base.save(self.frame(46))
        with self.assertRaisesRegex(ValueError, 'extra'):
            self.run_plan()
        self.frame(46).rename(self.source / '45.PNG')
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            self.run_plan()
        self.assertFalse(self.dest.exists())

    def test_self_reference_and_incomplete_references(self):
        for path in (self.source, self.frame(44)):
            self.rule['reference'] = str(path)
            with self.assertRaisesRegex(ValueError, 'self'):
                self.run_plan()
        self.rule['reference'] = 'refs'
        refs = self.root / 'refs'
        refs.mkdir()
        self.base.save(refs / '43.png')
        self.base.save(refs / '45.png')
        with self.assertRaisesRegex(ValueError, 'missing reference'):
            self.run_plan()
        (refs / '44.png').hardlink_to(self.frame(44))
        with self.assertRaisesRegex(ValueError, 'self'):
            self.run_plan()
        self.assertFalse(self.dest.exists())

    def test_input_format(self):
        target = self.frame(45)
        self.base.convert('RGB').save(target, format='JPEG')
        with self.assertRaisesRegex(ValueError, 'PNG'):
            self.run_plan()
        self.base.save(target, save_all=True, append_images=[Image.new('RGBA', self.base.size)])
        with self.assertRaisesRegex(ValueError, 'PNG'):
            self.run_plan()
        Image.new('I;16', self.base.size).save(target)
        with self.assertRaisesRegex(ValueError, 'PNG'):
            self.run_plan()
        exif = Image.Exif()
        exif[274] = 6
        self.base.save(target, exif=exif)
        with self.assertRaisesRegex(ValueError, 'orientation'):
            self.run_plan()
        self.base.save(target)
        blob = target.read_bytes()
        for i in (-1, -15):
            target.write_bytes(blob[:i]+bytes([blob[i]^255])+blob[i+1:] if i < -1 else blob[:-1])
            with self.assertRaisesRegex(ValueError, 'PNG'):
                self.run_plan()
        Image.new('RGB', (63, 48)).save(target)
        with self.assertRaisesRegex(ValueError, 'size mismatch'):
            self.run_plan()
        target.replace(self.ref)
        self.base.save(target)
        with self.assertRaisesRegex(ValueError, 'reference size mismatch'):
            self.run_plan()
        self.assertFalse(self.dest.exists())

    def test_cli(self):
        self.spec.write_text(json.dumps(self.plan), encoding='utf8')
        cmd = [sys.executable, '-B', str(Path(__file__).with_name('audit.py')),
               str(self.spec), str(self.source)]
        def invoke(output, *options):
            return subprocess.run([*cmd, str(self.root / output), *options], capture_output=True, check=False)
        self.assertEqual(invoke('valid', '--fail-on-warning').returncode, 0)
        Image.new('RGB', self.base.size).save(self.frame(44))
        self.assertEqual(invoke('warn').returncode, 0)
        self.assertEqual(invoke('strict', '--fail-on-warning').returncode, 1)
        self.assertTrue((self.root / 'strict/index.html').is_file())
        self.assertEqual(invoke('strict').returncode, 2)
        self.frame(44).unlink()
        self.assertEqual(invoke('missing').returncode, 2)

    @unittest.skipUnless(os.environ.get('POTATO_REVIEW_BROWSER'), 'optional Node Playwright')
    def test_offline_review(self):
        self.base.putpixel((11, 13), (255, 0, 0, 0))
        self.base.save(self.frame(44))
        self.plan['checks'] += [dict(self.rule, id='同格', roi=[11, 13, 12, 14]),
                                dict(id='</script>', roi=[5, 5, 60, 38], frames=[45, 45])]
        self.run_plan()
        html = self.dest / 'index.html'
        Image.new('RGB', (30, 22)).save(self.dest / 'resized.png')
        script = r"""
const assert = require('node:assert/strict')
const url = require('node:url').pathToFileURL(process.argv[1]).href
const name = process.env.POTATO_REVIEW_BROWSER
;(async()=>{
  const browser = await require('playwright')[name].launch({
    args:name==='chromium'?['--disable-gpu']:[]})
  try {
    // WebKit's offline switch blocks file: too. Deny all network routes and record any attempt.
    const page = await browser.newPage({offline:name==='chromium'})
    await page.route(/^https?:/, route=>route.abort())
    page.setDefaultTimeout(5000)
    const errors=[]
    page.on('pageerror', err=>errors.push(err.message))
    page.on('request', req=>{if(!req.url().startsWith('file:'))errors.push(req.url())})
    const show = n=>page.locator('#frame[data-frame="'+n+'"]').waitFor()
    const css = (selector, key)=>page.$eval(selector,(img,k)=>getComputedStyle(img)[k],key)
    await page.goto(url+'#frame=44&check='+encodeURIComponent('同格')+'&zoom=2&view=diff')
    await show(44)
    assert.equal(await page.inputValue('#focus'),'同格')
    assert.equal(await css('#frame','width'),'2px')
    assert.equal(await css('#layer','mixBlendMode'),'difference')
    await page.goto(url+'#frame=777&check=unknown&view=unknown&zoom=invalid')
    await show(43)
    assert.equal(await page.inputValue('#focus'),'手指')
    assert.equal(await page.inputValue('#view'),'single')
    await page.goto(url)
    await show(43)
    assert.equal(await css('#frame','width'),'55px')
    assert.equal(await css('#cur','left'),'-5px')
    await page.click('#find')
    await show(44)
    assert.match(await page.textContent('#status'),/11, 13/)
    await page.click('#find')
    assert.equal(await page.inputValue('#focus'),'同格')
    await page.locator('#frame[style*="width: 1px"]').waitFor()
    await page.click('#find')
    assert.equal(await page.inputValue('#focus'),'手指')
    await page.selectOption('#zoom','2')
    await page.locator('#frame[style*="width: 110px"]').waitFor()
    await page.selectOption('#view','prev')
    await page.locator('#layer[src$="000043.png"]').waitFor()
    assert.equal(await css('#layer','opacity'),'0.5')
    await page.selectOption('#view','ref')
    await page.locator('#layer[src$="approved.png"]').waitFor()
    assert.equal(await css('#cur','visibility'),'hidden')
    await page.selectOption('#view','diff')
    await page.locator('#layer[style*="difference"]').waitFor()
    assert.equal(await css('#layer','mixBlendMode'),'difference')
    await page.selectOption('#focus','</script>')
    await show(45)
    assert.match(await page.textContent('#status'),/無對照/)
    await page.selectOption('#view','single')
    await page.click('#next'); await show(43)
    await page.keyboard.press('ArrowLeft'); await show(45)
    for(const speed of ['1','.25']){
      await page.selectOption('#speed',speed)
      const played=await page.evaluate(()=>new Promise(resolve=>{
        const el=document.querySelector('#frame'), play=document.querySelector('#play')
        const frames=[], start=performance.now()
        const observer=new MutationObserver(()=>{
          frames.push(Number(el.dataset.frame))
          if(frames.length===4){
            play.click(); observer.disconnect()
            resolve([frames, performance.now()-start])
          }
        })
        observer.observe(el, {attributes:true,attributeFilter:['data-frame']})
        play.click()
      }))
      assert.deepEqual(played[0],[43,44,45,43])
      assert(played[1] > 0.7 * 4000/(24*Number(speed)))
      console.log(name,speed+'x',Math.round(played[1])+'ms')
      if(speed==='1'){await page.click('#prev');await show(45)}
    }
    await page.setViewportSize({width:375,height:667})
    await page.selectOption('#zoom','fit')
    await page.selectOption('#focus','')
    await page.locator('#frame[style*="width: 64px"]').waitFor()
    assert(await page.evaluate(()=>document.body.scrollWidth<=innerWidth))
    await page.evaluate(()=>{data.frames[1].src='missing.png'})
    await page.click('#next')
    await page.waitForFunction(()=>document.querySelector('#status').textContent.includes('載入失敗'))
    assert.equal(await page.locator('#frame img').count(),0)
    await page.click('#next'); await show(45)
    await page.evaluate(()=>{data.frames[0].checks[0].reference='resized.png'})
    await page.selectOption('#focus','手指')
    await page.selectOption('#view','ref')
    await page.click('#next')
    await page.waitForFunction(()=>document.querySelector('#status').textContent.includes('載入失敗'))
    assert.equal(await page.locator('#frame img').count(),0)
    assert.deepEqual(errors,[])
  } finally { await browser.close() }
})().catch(err=>{console.error(err);process.exitCode=1})
"""
        proc = subprocess.run(['node', '-e', script, str(html)], timeout=30)
        self.assertEqual(proc.returncode, 0)


if __name__ == '__main__':
    unittest.main()
