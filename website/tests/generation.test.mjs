import { test } from 'node:test'
import assert from 'node:assert/strict'
import { spawnSync } from 'node:child_process'
import { appendFileSync, cpSync, existsSync, mkdirSync, mkdtempSync, readFileSync, realpathSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { dirname, join } from 'node:path'
import { pages } from '../catalog/pages.mjs'

test('generate a zero-body maintenance release, detect shared edits and reject missing or broken sources', t => {
  const parent = realpathSync(tmpdir())
  const repo = mkdtempSync(join(parent, 'chatimage-docs-'))
  t.after(() => {
    if (dirname(realpathSync(repo)) === parent) rmSync(repo, { recursive: true, force: true })
  })
  const root = join(repo, 'website')
  const icon = 'origin/src/main/resources/logo.png'
  cpSync(new URL('../../' + icon, import.meta.url), join(repo, icon))
  for (const name of ['catalog', 'content', 'data', 'releases', 'scenarios', 'scripts', 'shared']) {
    cpSync(new URL('../' + name, import.meta.url), join(root, name), { recursive: true })
  }
  const generate = (preview = true) => spawnSync(process.execPath,
    ['scripts/generate.mjs', ...(preview ? ['--preview'] : [])], {
      cwd: root, env: { ...process.env, DOCS_PREVIOUS_REPORT: '' }, encoding: 'utf8'
    })
  const output = path => join(root, '.generated', path)
  const read = path => readFileSync(output(path), 'utf8')
  const report = () => JSON.parse(read('report.json'))
  appendFileSync(join(root, 'catalog/releases.mjs'), `
    releases.push({ version: '2.0.2', base: '2.0.1', state: 'preview' })
  `)
  mkdirSync(join(root, 'releases/2.0.2'))
  for (const lang of ['zh', 'en']) writeFileSync(join(root, 'releases/2.0.2', lang + '.md'), 'Maintenance release')
  const result = generate()
  assert.equal(result.status, 0, result.stderr)
  assert.equal(report().releases['2.0.2'].reused.length, pages.length + 2) // 2.0.1 adds a report and faq.timeout
  assert.match(read('en/2.0.2/guide/book/index.md'), /content\/2.0.0\/en\/guide\/book.md/)
  assert.equal(report().releases['2.0.2'].data, '2.0.0')
  const local = read('zh/2.0.2/guide/local-images/index.md')
  assert.match(local, /content\/2.0.0\/zh\/guide\/local-images.md/)
  assert.match(local, /\/zh\/2.0.2\/server\/setup\/#check/)
  assert.match(read('zh/2.0.2/reference/commands/index.md'), /content\/2.0.1\/zh\/reference\/commands.md/)
  assert.doesNotMatch(read('zh/2.0.2/releases/index.md'), /2\.0\.1 文档预览/)
  const shared = join(root, 'content/2.0.0/zh/guide/local-images.md')
  appendFileSync(shared, '\nShared correction\n')
  assert.equal(generate().status, 0)
  assert.deepEqual(report().impacted.sort(), ['2.0.0', '2.0.1', '2.0.2'].map(v => '/zh/' + v + '/guide/local-images/'))
  assert.equal(generate(false).status, 0)
  const nav = JSON.parse(read('navigation.json'))
  assert.equal(nav.defaultVersion, '2.0.1')
  assert.deepEqual(Object.keys(nav.versions), ['2.0.1', '2.0.0'])
  for (const lang of ['zh', 'en']) {
    assert.deepEqual(nav.versions['2.0.1'].pages['compatibility.issues'].anchors[lang], ['leaves'])
    assert.match(read(lang + '/2.0.1/compatibility/issues/index.md'), /neoforge:vanilla_filter/)
    assert.ok(existsSync(output(lang + '/2.0.1/faq/timeout/index.md')))
    assert.doesNotMatch(read(lang + '/2.0.1/releases/index.md'), /仅供演示|预览版|preview only|demo release/i)
  }
  assert.ok(!existsSync(output('zh/2.0.2')))
  assert.ok(!existsSync(output('public/search/zh/2.0.2.json')))
  appendFileSync(shared, '\n[bad](doc:faq#absent)\n')
  assert.match(generate().stderr, /Broken link/)
  rmSync(shared)
  assert.match(generate().stderr, /ENOENT/)
  assert.ok(existsSync(output('zh/2.0.0/guide/local-images/index.md')))
})
