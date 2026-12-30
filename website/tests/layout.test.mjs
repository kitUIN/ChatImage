import test from 'node:test'
import assert from 'node:assert/strict'
import { textWidth, wrapParts, commandParts } from '../.vitepress/theme/simulator/layout.mjs'

const joinText = parts => parts.map(part => part.text).join('')

test('1.20.1 chat advances place the measured image label at GUI x=90', () => {
  assert.equal(4 + textWidth('<ChatImageTest> '), 90)
  assert.equal(textWidth('[chart.png]'), 56)
  assert.equal(textWidth('[小屋]'), 26)
  assert.equal(textWidth('「图」'), 27)
  assert.equal(textWidth('il t@'), 20)
  assert.equal(textWidth(''), 0)
})

test('word wrapping can break in an earlier part without copying its style onto the indent', () => {
  const file = { name: 'test.png' }
  const parts = [{ text: 'go ' }, { text: '[屋]', src: file, local: true }]
  const rows = wrapParts(parts, 24)
  assert.deepEqual(rows, [
    [{ text: 'go', index: 0 }],
    [{ text: ' ', index: -1 }, { text: '[屋]', src: file, local: true, index: 1 }]
  ])
  assert.equal(rows[1][1].src, file)
  assert.equal(parts[0].text, 'go ')
})

test('mixed labels retain distinct hit indices across hard wraps', () => {
  const image = { text: 'abcd', src: '/media/cabin.png' }
  const rows = wrapParts([image, { text: 'e' }, image], 18)
  assert.deepEqual(rows.map(joinText), ['abc', ' dea', ' bcd'])
  assert.deepEqual(rows.map(row => row.map(part => part.index)), [[0], [-1, 0, 1, 2], [-1, 2]])
  assert.deepEqual(rows.flat().filter(p => p.src).map(p => p.text), ['abc', 'd', 'a', 'bcd'])
})

test('long URLs never lose characters, including when the first glyph is wider than the screen', () => {
  const url = 'https://chatimage.kituin.fun/media/cabin.png?foo=12345'
  const rows = wrapParts([{ text: url }], 33)
  assert.ok(rows.length > 1)
  const original = rows.map(row => joinText(row.filter(part => part.index !== -1)))
  assert.equal(original.join(''), url)
  assert.ok(original.every(text => textWidth(text) <= 33))
  assert.deepEqual(wrapParts([{ text: '屋🌲' }], 0).map(joinText), ['屋', ' 🌲'])
})

test('explicit newlines preserve blank lines and reset the soft indent', () => {
  assert.deepEqual(wrapParts([], 320), [[]])
  const parts = [{ text: 'abc\n' }, { text: '\nde\n' }]
  assert.deepEqual(wrapParts(parts, 12).map(joinText), ['ab', ' c', '', 'de', ''])
  assert.deepEqual(wrapParts([{ text: 'ab ' }], 12).map(joinText), ['ab'])
})

test('command input colors literals, quoted name and URL without changing the draft', () => {
  assert.deepEqual(commandParts('小屋'), [{ text: '小屋', color: '#e0e0e0' }])
  assert.deepEqual(commandParts('/chatimage send "我的 小屋" https://x.test/a.png'), [
    { text: '/chatimage send ', color: '#aaaaaa' },
    { text: '"我的 小屋"', color: '#55ffff' },
    { text: ' ', color: '#aaaaaa' },
    { text: 'https://x.test/a.png', color: '#ffff55' }
  ])
  assert.equal(commandParts('/chatimage url https://x.test/a.png').at(-1).color, '#55ffff')
  assert.equal(commandParts('/chatimage send "missing').at(-1).color, '#ff5555')
  for (const draft of ['/', '/chatimage help', '/chatimage reload', '/chatimage send A   ',
    "/chatimage send 'A B' https://x.test/a.png", '/chatimage other', '/chatimage send "A\\"B"  url']) {
    assert.equal(joinText(commandParts(draft)), draft)
  }
})
