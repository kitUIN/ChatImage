import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { parseGIF } from 'gifuct-js'
import { cabin, scenarios, previewGifPatch, samples } from '../scenarios/index.mjs'
import { encode, parseHover, parseMessage, httpUrl } from '../.vitepress/theme/simulator/message.mjs'
import { initial, insertFiles, snapshot, uploadLimitMiB, publishAttachments } from '../.vitepress/theme/simulator/session.mjs'
import { fileLimit, playbackRate, displayValue, frameDelay, fraction, sliderValue } from '../.vitepress/theme/simulator/settings.mjs'

const images = (raw, settings) => parseMessage({ raw }, settings).parts.filter(p => p.src)

test('bilingual examples are usable without any external image requests', () => {
  assert.equal(Object.keys(scenarios).length, 11)
  assert.deepEqual(JSON.parse(JSON.stringify(scenarios)), scenarios)
  for (const lang of ['zh', 'en']) {
    for (const [id, scene] of Object.entries(scenarios)) {
      const state = initial({ ...scene, id }, lang)
      assert.ok(scene.steps.length && scene[lang].hint)
      if (id === 'book') {
        const images = state.book.pages.map(parseHover)
        assert.deepEqual(images.map(part => part.src), ['/media/cabin.png', '/media/pines.png'])
        assert.ok(!images[0].nsfw && images[1].nsfw)
        state.book.pages[0].hover = 'edited'
        assert.equal(initial(scene, lang).book.pages[0].hover, scene[lang].pages[0].hover)
        assert.notEqual(scene[lang].pages[0].hover, 'edited')
        continue
      }
      if (id === 'playground') {
        assert.equal(state.draft, '')
        assert.deepEqual(state.history, [])
        state.draft = scene[lang].mix
      }
      for (const message of [...state.history, snapshot(state)]) {
        const { parts, problem } = parseMessage(message)
        assert.equal(problem, '', id)
        const pictures = parts.filter(p => p.src)
        assert.ok(pictures.length, id)
        for (const picture of pictures) {
          assert.equal(!!picture.external, false)
          assert.ok([...samples.values()].includes(picture.src))
          const bytes = readFileSync(new URL('../shared' + picture.src, import.meta.url))
          if (id === 'gif') assert.ok(parseGIF(bytes).frames.filter(f => f.image).length > 1)
        }
      }
    }
  }
})

test('book hover only replaces a single complete CICode and preserves the page caption', () => {
  const code = encode({ url: cabin, name: 'Image name', nsfw: true })
  const text = 'See the cabin'
  const image = parseHover({ text, hover: code })
  assert.equal(image.text, text)
  assert.equal(image.src, '/media/cabin.png')
  assert.equal(image.nsfw, true)
  for (const hover of ['', cabin, '/chatimage url ' + cabin, '[CQ:image,url=' + cabin + ']',
    ' ' + code, code + ' ', code + '\n', code + code, 'Example ' + code, code.slice(0, -1),
    '[[CICode,url=' + cabin + ',name=first\nsecond]]', '[[CICode,url=file:///test.png]]',
    '[[CICode,url=' + cabin + ',broken]]']) {
    assert.deepEqual(parseHover({ text, hover }), { text, notice: hover })
  }
})

test('generator round trips delimiters, query parameters, suffixes and confirmation', () => {
  const url = 'https://example.org/view?q=a,b&n=%2B'
  const name = 'house, A &#44; ] ]]]'
  const code = encode({ url, name, pre: '【', suf: '】', nsfw: true })
  const result = images(code)[0]
  assert.equal(result.src, url)
  assert.equal(result.text, '【' + name + '】')
  assert.ok(result.external && result.nsfw)
  assert.equal(images('[[CICode,prefix=(,suffix=),url=' + cabin + ']]')[0].text, '(Image)')
})

test('malformed or disabled tags never expose their inner URLs', () => {
  for (const raw of [
    '[[CICode,url=' + cabin + ',nsfw=bad]]',
    '[[CICode,name=' + cabin + ']]',
    '[[CICode,url=' + cabin + ',url=' + cabin + ']]',
    '[[CICode,url=' + cabin + ',broken]]',
    '[[CICode,url=' + cabin + ',nsfw=true',
    '[CQ:image,file=' + cabin + ']',
    '[CQ:image,url=' + cabin + ']',
    '[CQ:image,url=' + cabin
  ]) {
    assert.deepEqual(parseMessage({ raw }, { cq: false }).parts, [{ text: raw }])
  }
  assert.equal(parseMessage({ raw: '[[CICode,name=x]]' }).problem, 'missing')
  const cq = '[CQ:image,file=x,url=https://example.org/a&#44;b?x=1&amp;y=2]'
  assert.equal(images(cq)[0].src, 'https://example.org/a,b?x=1&y=2')
})

test('mixed text, URLs and tags keep their order and can be reinterpreted', () => {
  const first = encode({ url: cabin, name: 'House' })
  const raw = 'A ' + first + 'B example.org/other.JPG?a=f%20c! C ' + encode({ url: cabin, name: 'Home' })
  assert.deepEqual(images(raw).map(p => p.text), ['[House]', '[Image]', '[Home]'])
  assert.deepEqual(images(raw, { links: false }).map(p => p.text), ['[House]', '[Home]'])
  assert.deepEqual(images('foo.jpg https://example.org/photo.png.exe https://example.org/foo.webp.exe'), [])
  const webp = 'https://example.org/photo.WeBp?size=large'
  assert.equal(images(webp)[0].src, webp)
  assert.deepEqual(images(webp, { links: false }), [])
  assert.equal(images('[CQ:image,file=' + cabin + '] ' + first).length, 1)
})

test('commands accept Brigadier names and do not read local paths', () => {
  assert.equal(images('/chatimage send "小 屋" ' + cabin)[0].text, '[小 屋]')
  assert.equal(images('/chatimage url ' + cabin, { links: false, label: '图片' })[0].text, '[图片]')
  for (const url of ['javascript:alert(1)', 'file:///tmp/sample.png', 'blob:example.org',
    'C:\\Temp\\image.png', 'https://example.org:0/a', 'https://user:pw@example.org/', 'ci://ref.png']) {
    assert.equal(httpUrl(url), undefined)
    assert.equal(images('/chatimage url ' + url).length, 0)
    assert.equal(images(encode({ url })).length, 0)
  }
})

test('draft files are isolated from strings, same-name files and snapshots in other sessions', () => {
  const first = initial(scenarios.playground, 'zh')
  const second = initial(scenarios.playground, 'zh')
  const files = [{ name: 'image.png' }, { name: 'image.png' }]
  insertFiles(first, files, 0, 0)
  assert.match(first.draft, /^(\[\[CICode,url=ci-draft:\/\/[a-f0-9]{26}\.png\]\]){2}$/)
  assert.equal(first.files.size, 2)
  const msg = snapshot(first)
  first.files.clear()
  assert.equal(second.draft, '')
  assert.equal(images(msg.raw).length, 0)
  assert.deepEqual(parseMessage(msg).parts.filter(p => p.local).map(p => p.src), files)
})

test('file drop detection and CICode wrapping are independent of paste and file picker', () => {
  const state = initial(scenarios.playground, 'zh')
  const png = { name: 'private.png' }
  assert.equal(state.config.nsfw, false)
  assert.equal(state.config.timeout, 60)
  assert.ok(state.config.dragImage && state.config.dragUseCicode)
  state.config.dragImage = state.config.dragUseCicode = false
  state.draft = 'keep'
  assert.equal(insertFiles(state, [png], 0, 4, 'drop'), null)
  assert.equal(state.draft, 'keep')
  assert.equal(state.files.size, 0)
  for (const source of ['picker', 'paste']) {
    insertFiles(state, [png], 0, state.draft.length, source)
    assert.match(state.draft, /^\[\[CICode,url=ci-draft:\/\/[a-f0-9]{26}\.png\]\]$/)
    assert.equal(parseMessage(snapshot(state)).parts[0].src, png)
  }
})

test('optional CICode names strip only the last extension, escape delimiters and fall back for the entire batch', () => {
  const state = initial(scenarios.playground, 'zh')
  assert.equal(state.config.autoUseFileName, false)
  state.config.autoUseFileName = true
  const files = [{ name: '海边.日落.WeBp' }, { name: 'x, y].gif' }]
  insertFiles(state, files, 0, 0)
  assert.match(state.draft, /\.webp,name=海边\.日落\]\]/)
  assert.match(state.draft, /name=x&#44; y&#93;/)
  assert.deepEqual(parseMessage(snapshot(state)).parts.map(p => p.text), ['[海边.日落]', '[x, y]]'])
  const before = 'a'.repeat(140)
  state.draft = before + 'replace'
  insertFiles(state, files, before.length, state.draft.length)
  assert.ok(state.draft.startsWith(before))
  assert.doesNotMatch(state.draft, /name=/)
  assert.deepEqual(parseMessage(snapshot(state)).parts.filter(p => p.local).map(p => p.src), files)
})

test('auto naming leaves clipboard bitmaps, bare references and command labels alone', () => {
  const state = initial(scenarios.playground, 'en')
  state.config.autoUseFileName = true
  const file = { name: 'summer.png' }
  insertFiles(state, [file], 0, 0, 'paste')
  assert.match(state.draft, /name=summer/)
  insertFiles(state, [{ name: 'image.png' }], 0, state.draft.length, 'paste')
  assert.doesNotMatch(state.draft, /name=/)
  state.config.dragUseCicode = false
  insertFiles(state, [file], 0, state.draft.length)
  assert.match(state.draft, /^ci-draft:\/\/[a-f0-9]{26}\.png$/)
  state.draft = '/chatimage send "A day out" '
  insertFiles(state, [file], state.draft.length, state.draft.length, 'picker')
  assert.equal(parseMessage(snapshot(state)).parts[0].text, '[A day out]')
})

test('simulated STORED replaces draft addresses and URL detection only affects bare references', () => {
  const state = initial(scenarios.playground, 'en')
  const files = [{ name: 'a.png' }, { name: 'b.webp' }]
  insertFiles(state, files.slice(0, 1), 0, 0)
  state.config.dragUseCicode = false
  insertFiles(state, files.slice(1), state.draft.length, state.draft.length)
  const draft = snapshot(state)
  const message = publishAttachments(draft)
  assert.match(message.raw, /^\[\[CICode,url=ci:\/\/[a-f0-9]{32}\.png\]\] ci:\/\/[a-f0-9]{32}\.webp$/)
  assert.equal(message.raw.length, draft.raw.length)
  assert.match(draft.raw, /ci-draft:/)
  assert.deepEqual(parseMessage(message).parts.filter(p => p.src).map(p => p.src), files)
  const off = parseMessage(message, { links: false }).parts
  assert.deepEqual(off.filter(p => p.src).map(p => p.src), [files[0]])
  assert.match(off.at(-1).text, /^ci:\/\//)
  assert.deepEqual(images(message.raw), [])
})

test('the simulated server sets the multiplayer upload limit independently of the client', () => {
  const { config } = initial(scenarios['local-images'], 'en')
  assert.equal(config.fileLimitMiB, 10)
  for (const limit of [1, 5, 16]) {
    config.fileLimitMiB = sliderValue(fileLimit, fraction(fileLimit, limit))
    config.server = 'local'
    assert.equal(uploadLimitMiB(config), limit)
    config.server = 'on'
    assert.equal(uploadLimitMiB(config), 10)
    assert.equal(config.fileLimitMiB, limit)
  }
})

test('bare draft tokens are separated from neighbors and each other, except for command parameters', () => {
  const png = { name: 'first.PNG' }
  const gif = { name: 'second.gif' }
  const state = initial(scenarios.playground, 'en')
  state.config.dragUseCicode = false
  state.draft = 'left-right'
  const cursor = insertFiles(state, [png, gif], 4, 5, 'drop')
  assert.match(state.draft, /^left ci-draft:\/\/[a-f0-9]{26}\.png ci-draft:\/\/[a-f0-9]{26}\.gif right$/)
  assert.equal(state.draft.slice(cursor), 'right')
  assert.deepEqual(parseMessage(snapshot(state), { links: false }).parts.filter(p => p.local).map(p => p.src), [png, gif])
  state.draft = 'a b'
  insertFiles(state, [png], 2, 2, 'drop')
  assert.match(state.draft, /^a ci-draft:\/\/[a-f0-9]{26}\.png b$/)
  state.draft = '/chatimage url '
  insertFiles(state, [png], state.draft.length, state.draft.length, 'drop')
  assert.match(state.draft, /^\/chatimage url ci-draft:\/\/[a-f0-9]{26}\.png$/)
  assert.equal(parseMessage(snapshot(state)).parts[0].src, png)
  state.draft = 'x'.repeat(256)
  const count = state.files.size
  assert.equal(insertFiles(state, [png], 0, 0, 'drop'), null)
  assert.equal(state.files.size, count)
  assert.equal(state.draft, 'x'.repeat(256))
})

test('the first built-in CICode spans components, while re-sending the same raw text creates one component', () => {
  for (const lang of ['zh', 'en']) {
    const state = initial({ ...scenarios.cicode, id: 'cicode' }, lang)
    const original = state.history[0]
    assert.equal(original.components.join(''), original.raw)
    assert.equal(state.config.experimentalTextComponentCompatibility, true)
    assert.ok(parseMessage(original, state.config).parts.some(p => p.src))
    state.config.experimentalTextComponentCompatibility = false
    const parsed = parseMessage(original, state.config)
    assert.equal(parsed.parts.map(part => part.text).join(''), original.raw)
    assert.ok(parsed.parts.every(part => !part.src))
    assert.ok(parseMessage(snapshot(state), state.config).parts.some(part => part.src))
  }
})

test('a split match remains reserved without hiding intact matches in neighboring components', () => {
  const intact = encode({ url: cabin, name: 'OK' })
  for (const split of [encode({ url: cabin, nsfw: true }), '[CQ:image,url=' + cabin + ']', cabin]) {
    const cut = split === cabin ? 9 : split.indexOf(cabin)
    const components = [intact + ' ', split.slice(0, cut), split.slice(cut), ' ' + cabin]
    const msg = { components, raw: components.join('') }
    const parts = parseMessage(msg, { experimentalTextComponentCompatibility: false }).parts
    assert.equal(parts.map(part => part.text).join(''), '[OK] ' + split + ' [Image]')
    assert.equal(parseMessage(msg).parts.filter(part => part.src).length, 3)
  }
})

test('a preview override changes only the selected scenario revision', () => {
  const changed = initial({ ...scenarios.gif, ...previewGifPatch }, 'zh')
  assert.equal(changed.config.gifRate, 0.5)
  assert.equal(initial(scenarios.gif, 'zh').config.gifRate, 1)
  assert.equal(changed.draft, scenarios.gif.zh.draft)
})

test('playback rate scales frame delays and the slider rounds to 0.05×', () => {
  assert.deepEqual([0.1, 0.5, 1, 2, 4].map(rate => frameDelay(120, rate)), [1200, 240, 120, 60, 30])
  assert.equal(displayValue(playbackRate, 1), '1.00×')
  assert.equal(displayValue(playbackRate, 0.5), '0.50×')
  assert.equal(sliderValue(playbackRate, -1), 0.1)
  assert.equal(sliderValue(playbackRate, 0.5), 2.05)
  assert.equal(sliderValue(playbackRate, 1.1), 4)
  for (let i = 2; i <= 80; i++) {
    const rate = i / 20
    assert.equal(sliderValue(playbackRate, fraction(playbackRate, rate)), rate)
  }
})
