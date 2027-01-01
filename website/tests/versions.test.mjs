import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { topic } from '../catalog/pages.mjs'
import { releases, defaultVersion } from '../catalog/releases.mjs'
import { address, resolveVersions, sourceFor } from '../scripts/versions.mjs'
import { sections, resolveLinks } from '../scripts/markdown.mjs'
import { matchesTags, search } from '../catalog/search.mjs'

const [baseline, latest] = releases
const next = (version, base, changes = []) => ({ version, base, changes, state: 'preview' })
const resolve = (...items) => resolveVersions([baseline, latest, ...items], defaultVersion, true)
const id = 'guide.local-images'
const quick = 'start.quick'
const byNumber = (list, version) => list.find(v => v.version === version)
const read = file => readFileSync(new URL('../' + file, import.meta.url), 'utf8')

test('public selection ignores previews and follows an explicit default, even on a maintenance branch', () => {
  assert.equal(defaultVersion, '2.0.1')
  assert.deepEqual(resolveVersions([...releases, next('2.0.2', defaultVersion)], defaultVersion).map(v => v.version), ['2.0.1', '2.0.0'])
  const maintenance = { ...next('2.0.10', '2.0.0'), state: 'public' }
  const list = [baseline, maintenance, { ...next('2.0.2', '2.0.0'), state: 'public' }]
  assert.deepEqual(resolveVersions(list, baseline.version).map(v => v.version), ['2.0.10', '2.0.2', '2.0.0'])
  const current = resolveVersions(list, maintenance.version).at(-1)
  assert.equal(address('en', current.version, current.pages.get(id)), '/en/2.0.0/guide/local-images/')
})

test('2.0.1 publishes both translations and inherits the game GIF speed', () => {
  const [newer, older] = resolve()
  assert.deepEqual(newer.diff.edited, ['reference.commands', 'compatibility.clients.fabric',
    'compatibility.clients.neoforge', 'compatibility.reports', 'compatibility.issues'])
  assert.deepEqual(newer.diff.added, ['compatibility.reports.mc121', 'faq.timeout'])
  assert.ok(!older.pages.has('compatibility.reports.mc121'))
  assert.deepEqual(newer.diff.metadata, ['guide.paste'])
  for (const key of [id, quick, 'guide.paste', 'guide.gif']) {
    assert.equal(newer.pages.get(key).source, '2.0.0')
  }
  assert.ok(older.pages.get('guide.paste').tags.includes('macOS'))
  assert.ok(!newer.pages.get('guide.paste').tags.includes('macOS'))
  assert.equal(older.scenarios.get('gif').gifRate, 1)
  assert.equal(newer.scenarios.get('gif').gifRate, 1)
  assert.equal(newer.scenarios.get('cicode').revision, older.version)
  assert.equal(newer.data, '2.0.0')
  assert.equal(sourceFor(newer.pages.get(id), 'en').stale, false)
  assert.equal(sourceFor(newer.pages.get('reference.commands'), 'en').stale, false)
  assert.equal(sourceFor(newer.pages.get('reference.commands'), 'en').version, newer.version)
  assert.equal(sourceFor(newer.pages.get('faq.timeout'), 'en').translated, true)
})

test('zero-body patch release follows its own branch, not the highest version', () => {
  const versions = resolve(
    next('2.1.0', '2.0.1', [{ ...topic('faq.new', '新', 'New'), body: true }]),
    next('2.0.2', '2.0.1')
  )
  const patch = byNumber(versions, '2.0.2')
  assert.equal(patch.diff.reused.length, patch.pages.size)
  assert.equal(patch.pages.get(id).source, '2.0.0')
  assert.equal(patch.pages.get('reference.commands').source, '2.0.1')
  assert.ok(!patch.pages.has('faq.new'))
  assert.equal(patch.data, '2.0.0')
})

test('moves preserve links, tombstones persist, and restoration must be explicit', () => {
  const move = next('2.0.2', '2.0.1', [{ id, path: 'guide/local' }])
  const remove = next('2.0.3', '2.0.2', [{ id, remove: quick }])
  const after = next('2.0.4', '2.0.3')
  const restore = next('2.0.5', '2.0.4', [{ id, restore: true }])
  const list = resolve(move, remove, after, restore)
  const moved = byNumber(list, '2.0.2')
  assert.equal(moved.aliases.get('guide/local-images'), id)
  assert.equal(moved.pages.get(id).source, '2.0.0')
  const missing = byNumber(list, '2.0.4')
  assert.equal(missing.removed.get(id).last, '2.0.2')
  assert.ok(!missing.pages.has(id))
  assert.equal(list[0].pages.get(id).path, 'guide/local')
  assert.equal(list.at(-1).pages.get(id).path, 'guide/local-images')
  assert.throws(() => resolve(move, remove, next('2.0.4', '2.0.3', [{ id, body: true }])), /restoration/)
})

test('cycles, missing ancestors, draft promotion, ID and path collisions stop the build', () => {
  assert.throws(() => resolve(next('3.0.0', '9.0.0')), /Missing base/)
  assert.throws(() => resolve(next('3.0.0', '3.0.1'), next('3.0.1', '3.0.0')), /cycle/)
  assert.throws(() => resolve(next('2.0.2', '2.0.1'), { ...next('3.0.0', '2.0.2'), state: 'public' }), /inherits preview/)
  assert.throws(() => resolve(next('3.0.0', '2.0.0', [{ id }, { id }])), /duplicate ID/)
  assert.throws(() => resolve(next('3.0.0', '2.0.0', [{ id, path: 'start/quick' }])), /collision/)
  assert.throws(() => resolve(next('3.0.0', '2.0.0', [{ id, path: '../escape' }])), /Invalid path/)
  assert.throws(() => resolveVersions([...releases, next('2.0.2', '2.0.1')], '2.0.2'), /must be public/)
})

test('both public languages have real, matching stable anchors and every scenario has static instructions', () => {
  for (const version of resolve()) for (const page of version.pages.values()) {
    const anchors = ['zh', 'en'].map(lang => {
      const body = read(sourceFor(page, lang).file)
      if (page.scenario) assert.ok(body.length > 100, page.id)
      return sections(body, page.id).map(s => s.anchor).sort()
    })
    assert.deepEqual(anchors[0], anchors[1], page.id)
  }
})

test('links resolve against the reading version and cannot silently lose an anchor or target', () => {
  const pages = new Map([[id, { path: 'guide/upload', anchors: ['send'] }]])
  assert.equal(resolveLinks('[local](doc:guide.local-images#send)', 'zh', '2.0.2', pages, quick),
    '[local](/zh/2.0.2/guide/upload/#send)')
  for (const bad of ['[x](doc:gone)', '[x](doc:guide.local-images#unknown)', '[x](#gone)']) {
    assert.throws(() => resolveLinks(bad, 'en', '2.0.2', pages, id), /Broken link/)
  }
  assert.throws(() => sections('## no anchor', id), /Missing stable/)
})

test('local search ranks anchors, recognizes aliases, and never filters out a generic topic', () => {
  const doc = {
    id, url: '/zh/2.0.0/guide/local-images/', title: '本地图片', keywords: '发图',
    tags: ['Windows', 'macOS', 'Fabric'], sections: [
      { anchor: 'paste', title: '剪贴板', text: '粘贴没反应' }, { anchor: 'upload', title: '发图', text: '发图' }
    ]
  }
  assert.equal(search([doc], '发图').length, 1)
  assert.equal(search([doc], '剪贴板')[0].href, doc.url + '#paste')
  assert.equal(search([doc], 'Win 本地图片').length, 1)
  assert.equal(search([doc], 'Mac').length, 1)
  assert.equal(matchesTags(['Fabric', 'Forge', 'Windows'], doc.tags), true)
  assert.equal(matchesTags(['Fabric', 'Linux'], doc.tags), false)
  assert.equal(matchesTags(['Fabric', 'Linux'], []), true)
})
