// Called by test_review.py with a disposable cut and an output path.
'use strict'
const assert = require('node:assert/strict')
const fs = require('node:fs')
const {pathToFileURL} = require('node:url')
const url = pathToFileURL(process.argv[2]).href
const name = process.env.POTATO_REVIEW_BROWSER

async function test(page) {
  page.setDefaultTimeout(5000)
  const errors = []
  page.on('pageerror', err => errors.push(err.message))
  await page.route(/^https?:/, route => { errors.push(route.request().url()); return route.abort() })
  const show = n => page.locator('#frame[data-frame="'+n+'"]').waitFor()
  const count = async n => assert.equal(await page.textContent('#count'), '本人看過 '+n+' / 6 格')
  const download = async () => {
    const [file] = await Promise.all([page.waitForEvent('download'), page.click('#export')])
    await file.saveAs(process.argv[3])
    return JSON.parse(fs.readFileSync(process.argv[3], 'utf8'))
  }
  const load = async (data, ok) => {
    await page.$eval('#message', el => { el.textContent = '' })
    await page.setInputFiles('#load', {
      name:'review.json', mimeType:'application/json', buffer:Buffer.from(JSON.stringify(data))
    })
    await page.waitForFunction(() => document.querySelector('#message').textContent)
    assert.match(await page.textContent('#message'), ok ? /已合併/ : /無法匯入/)
  }

  // An explicit empty crop in a bookmark must override the first (cropped) rule.
  await page.goto(url+'#frame=40&check=&zoom=fit')
  await show(40)
  assert.equal(await page.inputValue('#focus'), '')
  assert.equal((await page.locator('#frame').boundingBox()).width, 64)
  assert(await page.isDisabled('#swap'))
  await page.click('#play')
  await show(41)
  await page.locator('#frame').hover()
  await page.mouse.down()
  const held = await page.getAttribute('#frame', 'data-frame')
  assert.equal(await page.textContent('#play'), '播放')
  await page.mouse.up()
  await page.locator('#remark').waitFor()
  assert.equal(await page.inputValue('#ranges'), held)
  await page.keyboard.press('Escape')
  await count(0)
  assert(await page.isDisabled('#export'))

  await page.goto(url+'#frame=42&check=crop&zoom=2')
  await show(42)
  await page.locator('#frame[style*="width: 96px"]').waitFor()
  const earlier = page.locator('#layer[src$="earlier/42.png"]')
  await page.click('#swap')
  await earlier.waitFor()
  assert(await page.isHidden('#cur'))
  await page.click('#swap')
  await earlier.waitFor({state:'detached'})
  assert(await page.isVisible('#cur'))
  await page.click('#swap')
  await earlier.waitFor()
  // A click at (11,15) in the 2x crop starting at (10,12) pins source pixel (15,19).
  await page.click('#frame', {position:{x:11, y:15}})
  assert.match(await page.textContent('#pin'), /15, 19/)
  // Both arrows must move the caret, even if pressing both would return to the same frame.
  await page.keyboard.type('rim')
  for (const key of ['Space','o','ArrowLeft','l','ArrowRight','w']) await page.keyboard.press(key)
  assert.equal(await page.inputValue('#remark'), 'rim low')
  assert.equal(await page.textContent('#play'), '播放')
  await show(42)
  for (const invalid of ['40–41', '42–46', '43–42']) {
    await page.fill('#ranges', invalid)
    await page.click('#save')
    assert(await page.isVisible('#editor'))
  }
  await page.fill('#ranges', '４５、41–42，42至43')
  await page.click('#save')
  await count(0)
  await page.click('#count')
  await page.fill('#watched', '40-41、43')
  await page.click('#seen')
  await page.fill('#watched', '41')
  await page.click('#undoSeen')
  await page.click('#resume')
  await show(41)
  await page.reload()
  await page.locator('#items article').waitFor()
  await count(2)
  const saved = await download()
  assert.deepEqual(saved.notes, [{frame:42, ranges:[[41,43],[45,45]], point:[15,19],
                                 view:'before', check:'crop', text:'rim low'}])
  assert.deepEqual(saved.seen, [[40,40],[43,43]])
  assert.deepEqual(Object.keys(saved).sort(),
    ['fps','frames','label','notes','review_id','schema','seen','size'])

  // Reimport on an empty page, then try merging invalid records. No partial mutation.
  await page.evaluate(() => localStorage.clear())
  await page.reload()
  await show(42)
  await count(0)
  await load(saved, true)
  await load(saved, true)
  const note = saved.notes[0]
  await load({...saved, review_id:'0'.repeat(64)}, false)
  await load({...saved, seen:[[40,46]]}, false)
  for (const change of [{point:[64,2]}, {ranges:[[41,41]]}, {frame:41}, {text:'x'.repeat(2401)}]) {
    const notes = [{...note, text:'extra'}, {...note, ...change}]
    await load({...saved, seen:[[40,45]], notes}, false)
  }
  await page.click('#items article > button')
  await page.locator('#point').waitFor()
  assert.equal(await page.inputValue('#focus'), '')
  assert.equal(await page.inputValue('#view'), 'single')
  assert.deepEqual(await download(), saved)
  assert.deepEqual(errors, [])
}

async function main() {
  const browser = await require('playwright')[name].launch({args:name==='chromium'?['--disable-gpu']:[]})
  try {
    await test(await browser.newPage({offline:name==='chromium'}))
  } finally {
    await browser.close()
  }
}
main().catch(err => { console.error(err); process.exitCode = 1 })
