import test from 'node:test'
import assert from 'node:assert/strict'
import { complete, suggestions } from '../.vitepress/theme/simulator/commands.mjs'

const atEnd = text => suggestions(text, text.length)

test('only command literals are selectable, with a case-insensitive prefix and sorted subcommands', () => {
  for (const text of ['', 'chatimage', 'hi /ch', '/chatimage', '/chatimage unknown', '/chatimage send', '/chatimage help ']) {
    assert.equal(atEnd(text), null, text)
  }
  assert.equal(suggestions('/chatimage', 0), null)
  assert.deepEqual(atEnd('/').options, ['chatimage'])
  assert.deepEqual(complete(atEnd('/ChA'), 0), { text: '/chatimage', cursor: 10 })
  assert.deepEqual(atEnd('/chatimage ').options, ['help', 'reload', 'send', 'url'])
  assert.deepEqual(atEnd('/chatimage  s').options, ['send'])
})

test('tab cycling preserves existing arguments and respects the 256 character input limit', () => {
  const draft = '/chatimage  "Cabin" https://example.org/a.png'
  const menu = suggestions(draft, 11)
  assert.deepEqual(complete(menu, 0), { text: '/chatimage help "Cabin" https://example.org/a.png', cursor: 15 })
  assert.deepEqual(complete(menu, 2), { text: '/chatimage send "Cabin" https://example.org/a.png', cursor: 15 })
  assert.deepEqual(complete(menu, 3), { text: '/chatimage url "Cabin" https://example.org/a.png', cursor: 14 })
  assert.equal(suggestions('/ ' + 'x'.repeat(246), 1), null)
  assert.equal(complete(suggestions('/ ' + 'x'.repeat(245), 1), 0).text.length, 256)
})

test('parameter hints follow quoted names and never offer a URL, local file or placeholder to insert', () => {
  for (const name of ['', 'Cabin', '"未 完成', '"A B"']) {
    assert.deepEqual(atEnd('/chatimage send ' + name), { start: 16, usage: '<name> <url>' })
  }
  const prefix = '/chatimage send "山间 小屋" '
  assert.deepEqual(atEnd(prefix), { start: prefix.length, usage: '<url>' })
  assert.deepEqual(atEnd(prefix + 'ci-draft://private.png'), { start: prefix.length, usage: '<url>' })
  assert.deepEqual(atEnd('/chatimage url https://x.test/'), { start: 15, usage: '<url>' })
})
