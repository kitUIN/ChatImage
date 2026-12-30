import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { datasets } from '../data/index.mjs'
import { search } from '../catalog/search.mjs'
import { toolSections } from '../scripts/markdown.mjs'
import { defaults, createConfig, selectRows, validValue } from '../.vitepress/theme/reference/model.mjs'
import { IN_GAME_KEYS, JSON_TO_SIM, SIM_TO_JSON, jsonToSimValue, simToJsonValue } from '../.vitepress/theme/reference/configState.mjs'

const { config, compatibility } = datasets['2.0.0']
const { rows } = compatibility

test('the 2.0.0 configuration snapshot has the exact case-sensitive JSON keys and defaults', () => {
  const json = createConfig(config, defaults(config))
  assert.deepEqual(JSON.parse(json), {
    cachePath: 'ChatImageCache', MaxFileSize: 10240, limitWidth: 125, limitHeight: 125,
    paddingLeft: 1, paddingRight: 1, paddingTop: 1, paddingBottom: 1,
    gifRate: 1, nsfw: false, cqCode: true, checkImageUri: true, dragImage: true,
    dragUseCicode: true, pasteImageUseCicode: true, autoUseFileName: false, experimentalTextComponentCompatibility: true,
    timeout: 60, maxTextureMemoryMB: 128, maxMemoryMB: 64, diskCacheEnabled: true, maxDiskCacheMB: 1024,
  })
  assert.equal(config.fields.length, 22)
  for (const field of config.fields) {
    assert.ok(config.groups.some(group => group.id === field.group))
    assert.ok(validValue(field, field.example), field.key)
    assert.ok(field.title.zh && field.title.en && field.description.zh && field.description.en)
  }
})

test('server configuration examples keep the same nested defaults in both languages', () => {
  for (const lang of ['zh', 'en']) {
    const url = new URL(`../content/2.0.0/${lang}/server/attachments.md`, import.meta.url)
    const json = readFileSync(url, 'utf8').match(/```json\s+([^`]+)```/)?.[1]
    assert.deepEqual(JSON.parse(json), {
      MaxFileSize: 10240,
      serverCache: { directory: 'ChatImageCache/server', maxFiles: 1000 },
    })
  }
})

test('invalid fields and missing definitions prevent export', () => {
  const values = defaults(config)
  assert.equal(createConfig(undefined, values), null)
  assert.equal(createConfig({ fields: [] }, values), null)
  for (const [key, value] of [
    ['cachePath', '  '], ['cachePath', 'a\0b'], ['timeout', ''], ['gifRate', 4.01], ['gifRate', 0.09],
    ['gifRate', '1'], ['gifRate', NaN], ['gifRate', Infinity],
    ['limitWidth', 0], ['limitHeight', 1.5], ['timeout', 2147484], ['MaxFileSize', 0],
    ['maxMemoryMB', -1], ['maxDiskCacheMB', 2147483648], ['autoUseFileName', 'true'], ['nsfw', 'false'], ['cqCode', undefined],
  ]) {
    assert.equal(createConfig(config, { ...values, [key]: value }), null, key)
  }
  for (const gifRate of [0.1, 4 / 21, 0.5, 1, 2, 4]) {
    const changed = { ...values, autoUseFileName: true, MaxFileSize: 5120, timeout: 2147483,
      gifRate, diskCacheEnabled: false, maxMemoryMB: 0 }
    const output = createConfig(config, { ...changed, gifSpeed: 3, unknown: 'ignored' })
    assert.deepEqual(JSON.parse(output), changed)
  }
  assert.deepEqual(defaults(config), values)
})

test('settings simulator mapping covers 16 in-game fields, 6 JSON-only fields, and MiB/KiB conversion', () => {
  const keys = new Set(config.fields.map(f => f.key))
  assert.equal(IN_GAME_KEYS.size, 16)
  for (const [simKey, jsonKey] of Object.entries(SIM_TO_JSON)) {
    assert.ok(keys.has(jsonKey), `unknown json key ${jsonKey}`)
    assert.equal(JSON_TO_SIM[jsonKey], simKey)
  }
  const jsonOnly = config.fields.filter(f => !IN_GAME_KEYS.has(f.key)).map(f => f.key)
  assert.deepEqual(jsonOnly, [
    'pasteImageUseCicode', 'cachePath', 'maxTextureMemoryMB', 'maxMemoryMB', 'diskCacheEnabled', 'maxDiskCacheMB',
  ])
  assert.equal(simToJsonValue('fileLimitMiB', 5), 5120)
  assert.equal(jsonToSimValue('MaxFileSize', 5120), 5)
  assert.equal(jsonToSimValue('MaxFileSize', 100), 1)
  assert.equal(jsonToSimValue('MaxFileSize', 99999), 16)
})

test('the release snapshot keeps package declarations and build targets distinct', () => {
  const packages = rows.filter(row => !row.system)
  assert.equal(packages.length, 60)
  assert.equal(new Set(packages.map(row => row.jar)).size, 44)
  assert.equal(packages.filter(row => row.status === 'built').length, 44)
  assert.ok(packages.every(row => row.declared && !row.mismatch))
  const [forge] = selectRows(packages, '1.20.3', ['Forge'])
  assert.equal(forge.status, 'built')
  assert.equal(forge.jar, 'ChatImage-2.0.0+1.20.3+forge.jar')
  assert.equal(selectRows(packages, '1.20.1', ['Fabric'])[0].status, 'pending')
  assert.equal(selectRows(packages, '1.21', ['NeoForge'])[0].build, '1.21.0')
  assert.ok(rows.every(row => row.version === '2.0.0' && row.date && /^[0-9a-f]{64}$/.test(row.sha256)))
})

test('compatibility search distinguishes mods, plugin servers and reference-only projects', () => {
  const groups = compatibility.integrations
  assert.deepEqual(groups.map(group => group.id), ['mods', 'plugins', 'third-party'])
  assert.deepEqual(groups.filter(group => group.status).map(group => group.id), ['mods', 'plugins'])
  assert.ok(!groups[0].projects.some(project => project.name === 'McBot'))
  const chatPatches = groups[0].projects.filter(project => project.id === 'chatpatches')
  assert.equal(chatPatches.length, 1)
  assert.equal(chatPatches[0].url, 'https://modrinth.com/mod/chatpatches')
  assert.deepEqual(groups[2].projects.map(project => project.url), [
    'https://github.com/17TheWord/QueQiao',
    'https://github.com/TISUnion/ChatBridge',
    'https://github.com/CikeyQi/mc-plugin',
  ])
  for (const lang of ['zh', 'en']) {
    const page = { id: 'compatibility', title: 'Compatibility', keywords: '', tags: [], url: '/' }
    page.sections = toolSections(page, compatibility, lang)
    for (const [term, anchor] of [
      ['Chat Heads', 'mods'], ['Chat Patches', 'mods'], ['ChatPatches', 'mods'],
      ['Bukkit', 'plugins'], ['Leaves', 'plugins'], ['Mohist', 'plugins'],
      ['QueQiao', 'third-party'], ['ChatBridge', 'third-party'], ['mc-plugin', 'third-party'],
    ]) {
      assert.equal(search([page], term)[0]?.href, '/#' + anchor, lang + ' ' + term)
    }
  }
})

test('filter by exact game version, union within a group and intersection between groups', () => {
  const matching = selectRows(rows, '1.20.1', ['NeoForge', 'Forge', 'Linux', 'Windows'])
  assert.deepEqual(matching.map(row => row.side).sort(), ['both', 'client', 'client', 'server'])
  assert.ok(matching.every(row => row.loader === 'Forge' && row.system === 'Windows'))
  assert.equal(selectRows(rows, '', ['Forge', 'macOS']).length, 0)
  assert.equal(selectRows(rows, '1.20', ['Windows']).length, 0)
  assert.equal(selectRows(rows, '', []).length, rows.length)
  const build = rows.find(row => row.jar === matching[0].jar && row.status === 'built')
  assert.equal(new Set(matching.map(row => row.sha256)).size, 3)
  assert.ok(matching.every(row => row.sha256 !== build.sha256))
  assert.ok(matching.every(row => row.status === 'verified' && row.loaderVersion && row.java && row.note))
})

test('K16 preserves the tested client builds, dates and four blocked combinations', () => {
  const { rows, bukkitSha256 } = datasets['2.0.0'].k16
  const passed = rows.filter(row => !row.blocker)
  const blocked = rows.filter(row => row.blocker)
  assert.equal(rows.length, 73)
  assert.equal(new Set(rows.map(row => row.id)).size, rows.length)
  assert.equal(passed.length, 69)
  assert.match(bukkitSha256, /^[0-9a-f]{64}$/)
  for (const row of passed) {
    assert.match(row.date, /^2026-12-(29|30)$/)
    assert.match(row.sha256, /^[0-9a-f]{64}$/)
    assert.ok(row.jar.endsWith('+' + row.loader.toLowerCase() + '.jar'))
  }
  assert.equal(passed.filter(row => row.date === '2026-12-29').length, 7)
  assert.deepEqual(['original', 'hotfix', 'workspace'].map(origin =>
    passed.filter(row => row.origin === origin).length), [58, 4, 7])
  for (const [server, counts] of [['Paper', [23, 9, 10]], ['Leaves', [14, 6, 7]]]) {
    assert.deepEqual(['Fabric', 'Forge', 'NeoForge'].map(loader =>
      passed.filter(row => row.server === server && row.loader === loader).length), counts)
  }
  assert.deepEqual(blocked.map(r => r.id).sort(), ['L06.K16.V36', 'P06.K16.V36', 'P10.K16.V40', 'P23.K16.V55'])
  assert.ok(blocked.every(r => !r.date && !r.sha256 && !r.jar && r.blocker.zh && r.blocker.en))
  const v33 = passed.find(r => r.id === 'P03.K16.V33')
  assert.equal(v33.minecraft, '1.18.1')
  assert.equal(v33.jar, 'ChatImage-2.0.0+1.18.2+forge.jar')
  assert.equal(v33.sha256, passed.find(r => r.id === 'P04.K16.V34').sha256)
  assert.match(v33.sha256, /^dfbd57e84fab/)
})
