import { test } from 'node:test'
import assert from 'node:assert/strict'
import { statuses } from '../data/test-cases.mjs'
import { counts, exportReport, matches, reports, comparisons, latest } from '../data/reports.mjs'
import { coinstall } from '../data/2.0.0/coinstalls.mjs'
import { mc121 } from '../data/2.0.1/mc121.mjs'

const rows = reports['2.0.1']

test('1.21.7–1.21.11 results are merged into 2.0.1 with exact loaders and digests', () => {
  assert.deepEqual(Object.keys(reports), ['2.0.0', '2.0.1'])
  assert.equal(rows.some(row => row.sourceBuild), false)
  assert.equal(new Set(mc121.map(row => row.id)).size, 17)
  assert.equal(mc121.filter(row => row.play === 'solo').length, 11)
  const servers = mc121.filter(row => row.play === 'mod')
  assert.equal(servers.length, 6)
  assert.ok(servers.every(r => r.group === 'native' && r.checks.includes('N05') &&
    ['S02', 'N06', 'R01'].every(check => !r.checks.includes(check))))
  for (const row of mc121) {
    assert.ok(rows.includes(row))
    const [file] = row.files
    assert.match(file.sha, /^[a-f0-9]{64}$/)
    assert.equal(row.group, 'native')
    assert.equal(row.java, 21)
    assert.equal(row.date, '2027-01-02')
    assert.equal(row.status, 'pass')
  }
  assert.equal(rows.find(r => r.id === 'F11c.minimal').files[0].sha.slice(0, 12), '224b023182c4')
  assert.equal(rows.find(r => r.id === 'N07c.minimal').files[0].sha.slice(0, 12), '471c3e28d55a')
  assert.equal(rows.find(r => r.id === 'N09.minimal').files[0].sha.slice(0, 12), '821c05d4b66e')
  assert.equal(rows.find(r => r.id === 'N11.minimal').files[0].sha.slice(0, 12), '767ddfee8324')
  const exported = JSON.parse(exportReport('2.0.1', mc121, 'en', 'json'))
  assert.ok(exported.every(r => r.version === '2.0.1' && !/source/i.test(r.notes)))
  assert.deepEqual(exported.filter(r => r.minecraft === '1.21.7' && r.environment === 'solo')
    .map(r => r.loaderVersion), ['21.7.0-beta', '21.7.1-beta', '21.7.25-beta'])
  assert.deepEqual(exported.filter(r => r.minecraft === '1.21.11' && r.loader === 'Fabric' && r.environment === 'solo' && r.scenario.includes('minimal'))
    .map(r => r.loaderVersion), ['0.17.3', '0.18.1', '0.20.1'])
})

test('add-on notes are scoped to the recorded environment and release', () => {
  const f = { mc: '1.20.1', play: 'Paper', loader: 'Forge', addon: 'compatibility.plugins.essentialsx-chat', release: '2.0.0', os: 'Windows' }
  const note = extra => coinstall({ ...f, ...extra }, (zh, en) => en)
  assert.match(note({}), /essentials.chat.url/)
  assert.match(note({ release: '2.0.1' }), /only 2.0.0/)
  assert.match(note({ loader: 'Fabric' }), /No add-on summary/)
  assert.match(note({ addon: 'oculus', play: 'mod' }), /NeutralV41/)
})

test('2.0.1 snapshot merges final verified results without retry or process states', () => {
  assert.equal(rows, latest)
  assert.equal('retry' in statuses, false)
  const tested = rows.filter(row => ['pass', 'fail'].includes(row.status))
  assert.equal(tested.length, 1017)
  assert.equal(new Set(rows.map(row => row.id)).size, rows.length)
  assert.deepEqual(counts(rows), { pass: 1017, fail: 0, hold: 0, missing: 0 })
  for (const [group, expectedCount] of [['native', 227], ['bukkit', 135], ['solo', 301], ['network', 354]]) {
    assert.equal(tested.filter(r => r.group === group).length, expectedCount)
  }
  assert.equal(tested.filter(r => r.mode === 'single-preview').length, 6)
  assert.equal(rows.find(r => r.id === 'V10.single-minimal.V10').status, 'pass')
  assert.match(rows.find(r => r.id === 'V10.single-minimal.V10').files[0].jar, /\+1\.20\.2\+/)
  assert.equal(rows.find(r => r.id === 'V10.network-full.V10').files[0].sha.slice(0, 12), '8c0d9d531112')
  assert.equal(rows.find(r => r.id === 'P12.K16.V10').files[1].jar, 'ChatImage-2.0.1+1.20.2+fabric.jar')
  assert.equal(rows.find(r => r.id === 'P12.K16.V10').files[1].sha.slice(0, 12), '8c0d9d531112')
  assert.equal(rows.find(r => r.id === 'P27.K16.V25').files[1].sha.slice(0, 12), '74db75f4c0fa')
  assert.equal(rows.find(r => r.id === 'V09.network-full.V09').files[0].sha.slice(0, 12), '2b56b59ffae0')
  assert.equal(rows.find(r => r.id === 'V25.single-settings.V25').status, 'pass')
  assert.equal(rows.find(r => r.id === 'L16.K16.V48').status, 'pass')
  assert.equal(rows.find(r => r.id === 'V31.single-view.V31').checks.length, 5)
  assert.equal(rows.find(r => r.id === 'V12.single-minimal.V12').java, 21)
  assert.equal(rows.find(r => r.id === 'V12.mod-server').java, 17)
})

test('Latest and beta results retain the exact client used for each deployment', () => {
  const find = id => rows.find(row => row.id === id)
  assert.equal(find('V32.single.V32').loaderVersion, '38.0.17')
  assert.equal(find('V36.single-preview.V36').status, 'pass')
  assert.equal(find('V43.R07.V43').status, 'pass')
  assert.equal(find('V60.network-full.V60').loaderVersion, '26.4.1.7-beta')
  for (const id of ['V32', 'V33', 'V34']) {
    assert.equal(find(`${id}.single-view.${id}`).files[0].sha.slice(0, 12), 'ae390424d175')
  }
  for (const id of ['V40.single.V40', 'V40.mod-server', 'V40.network-full.V40']) {
    const row = find(id)
    assert.equal(row.status, 'pass')
    assert.equal(row.loaderVersion, '46.0.14')
    assert.equal(row.files[0].jar, 'ChatImage-2.0.1+1.20.1+forge.jar')
    assert.equal(row.files[0].sha.slice(0, 12), 'a0c4831f8acc')
  }
  for (const id of ['P10.K16.V40', 'L10.K16.V40']) {
    const row = find(id)
    assert.equal(row.status, 'pass')
    assert.equal(row.hold, undefined)
    assert.equal(row.loaderVersion, '46.0.14')
    assert.equal(row.files[1].sha.slice(0, 12), 'd4de68e3f960')
  }
  assert.match(find('V32.single.V32').note.zh, /修复包/)
  assert.equal(find('V55.single-settings.V55').files[0].sha.slice(0, 12), '2059d12323d9')
  assert.equal(find('V55.single-life.V55').files[0].sha.slice(0, 12), '2059d12323d9')
  assert.equal(find('V55.network-full.V55').files[0].sha.slice(0, 12), 'e49ff225f4f1')
  assert.equal(find('P23.K16.V55').files[1].sha.slice(0, 12), '1105ceb2b915')
  assert.equal(find('P23.K16.V55').files[1].jar, find('V55.single-settings.V55').files[0].jar)
})

test('Forge 47 checks retain the exact build without duplicating scenarios', () => {
  const forge = rows.filter(r => r.id.split('.')[0] === 'V41')
  assert.equal(forge.length, 14)
  assert.ok(forge.every(r => r.files.length === 1 && r.files[0].sha.startsWith('d4de68e3f960')))
  const covered = forge.flatMap(row => row.checks)
  assert.equal(covered.length, 36)
  assert.equal(new Set(covered).size, 36)
  const json = exportReport('2.0.1', forge, 'en', 'json')
  assert.match(json, /d4de68e3f960/)
  assert.doesNotMatch(json, /685fe5af2313|1d7c2b3d997c/)
  assert.doesNotMatch(json, /recheck|retry|LAUNCH_VERIFIED|ticket|challenge|receipt|batchId/)
})

test('Bukkit results identify prerelease builds without counting prerequisites twice', () => {
  const plugins = rows.filter(r => r.group === 'bukkit')
  assert.equal(plugins.filter(r => r.mode === 'K15').length, 47)
  assert.equal(plugins.filter(r => r.mode === 'K16').length, 88)
  assert.equal(plugins.filter(r => r.id === 'P10').length, 1)
  const channels = { ALPHA: 13, BETA: 3, experimental: 8 }
  for (const [channel, count] of Object.entries(channels)) {
    const eligible = plugins.filter(r => r.channel === channel)
    assert.equal(eligible.length, count)
    const data = JSON.parse(exportReport('2.0.1', eligible, 'zh', 'json'))
    assert.ok(data.every(row => row.serverChannel === channel && row.status === 'pass'))
  }
  for (const row of plugins.filter(r => r.mode === 'K16')) {
    const server = plugins.find(r => r.id === row.id.split('.')[0])
    assert.equal(server.build, row.build)
    assert.equal(server.mc, row.mc)
    assert.equal(server.channel, row.channel)
  }
})

test('blocked candidates have no files, and passing records identify tested JARs', () => {
  for (const [version, records] of Object.entries(reports)) for (const r of records) {
    assert.ok(statuses[r.status])
    assert.equal(r.previous, undefined)
    if (['hold', 'missing'].includes(r.status)) {
      assert.equal(r.date, null)
      assert.deepEqual(r.files, [])
    } else {
      assert.ok(r.date)
      if (r.files.some(f => f.scope)) {
        assert.deepEqual(r.files.flatMap(f => f.scope).sort(), [...r.checks].sort())
      } else {
        assert.equal(r.files.length, r.mode === 'K16' ? 2 : 1)
      }
      for (const file of r.files) {
        assert.match(file.sha, /^[a-f0-9]{64}$/)
        assert.ok(file.jar.startsWith('ChatImage-' + version + '+'))
      }
    }
  }
  assert.equal(comparisons.length, 88)
  assert.equal(comparisons.filter(r => r.before).length, 73)
  for (const { before, after } of comparisons.filter(r => r.before)) {
    for (const key of ['mc', 'play', 'loader', 'mode']) assert.equal(before[key], after[key])
  }
})

test('filters distinguish loader-specific results, server prerequisites and missing OS records', () => {
  const f = { mc: '1.20.2', play: 'solo', loader: 'Fabric', os: 'Windows' }
  const select = overrides => rows.filter(r => matches(r, { ...f, ...overrides }))
  assert.equal(select({}).length, 7)
  assert.ok(select({}).every(r => r.status === 'pass'))
  assert.equal(select({ os: 'Linux' }).length, 0)
  assert.deepEqual(select({ play: 'Paper' }).map(r => r.mode), ['K15', 'K16'])
})

test('exports include results and hashes without retry history or test procedures', () => {
  const network = rows.filter(r => r.group === 'network')
  const json = exportReport('2.0.1', network, 'en', 'json')
  const parsed = JSON.parse(json)
  assert.equal(parsed.length, 354)
  assert.equal('previousStatus' in parsed[0], false)
  assert.equal('checks' in parsed[0], false)
  assert.doesNotMatch(json, /matrix-proof|[A-Z]:\\|ticket|nodeName|receipt|archive|challenge|fingerprint/)
  const csv = exportReport('2.0.1', network, 'zh', 'csv')
  assert.equal(csv.split('\r\n').length, 355)
  assert.ok(csv.includes('SHA-256') && csv.includes('并发发送'))
  const md = exportReport('2.0.0', reports['2.0.0'], 'en', 'md')
  assert.equal(md.split('\n').length, 79)
  assert.match(md, /dfbd57e84fab/)
})
