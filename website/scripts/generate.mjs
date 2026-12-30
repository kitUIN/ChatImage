import { mkdirSync, readFileSync, writeFileSync, cpSync, rmSync, existsSync } from 'node:fs'
import { dirname, resolve, relative, sep } from 'node:path'
import { fileURLToPath } from 'node:url'
import { createHash } from 'node:crypto'
import { defaultVersion, releases } from '../catalog/releases.mjs'
import { groups, legacy } from '../catalog/pages.mjs'
import { datasets } from '../data/index.mjs'
import { languages, address, home, resolveVersions, sourceFor } from './versions.mjs'
import { sections, resolveLinks, toolSections } from './markdown.mjs'

const root = fileURLToPath(new URL('../', import.meta.url))
const out = resolve(root, '.generated')
const preview = process.argv.includes('--preview')
const editions = resolveVersions(releases, defaultVersion, preview)
const origin = 'https://chatimage.kituin.fun'
const nav = { defaultVersion, preview, versions: {}, groups }
const report = { releases: {}, sources: {}, fingerprints: {}, unchanged: [], impacted: [] }
const output = new Map()
const redirects = new Map()
const search = new Map()
const files = new Map()
const digest = obj => createHash('sha256').update(JSON.stringify(obj)).digest('hex')
const json = obj => JSON.stringify(obj, null, 2)
const previousPath = process.env.DOCS_PREVIOUS_REPORT || resolve(out, 'report.json')
if (process.env.DOCS_PREVIOUS_REPORT && !existsSync(previousPath)) throw Error('Previous release report not found')
const previous = existsSync(previousPath) ? JSON.parse(readFileSync(previousPath, 'utf8')) : null

function put(url, meta, markdown = '') {
  if (output.has(url) || redirects.has(url)) throw Error('Duplicate URL: ' + url)
  const head = [['link', { rel: 'canonical', href: origin + (meta.canonical ?? url) }]]
  if (meta.preview || meta.unavailable || meta.stale) head.push(['meta', { name: 'robots', content: 'noindex' }])
  output.set(url, '---\n' + json({ ...meta, url, head }) + '\n---\n\n' + markdown.trim() + '\n')
}

function redirect(from, to) {
  if (output.has(from) || redirects.has(from) || !output.has(to)) throw Error('Invalid redirect: ' + from + ' → ' + to)
  redirects.set(from, to)
}

function readBody(file) {
  const absolute = resolve(root, file)
  if (!absolute.startsWith(root)) throw Error('Invalid source: ' + file)
  const text = readFileSync(absolute, 'utf8').trim()
  if (!text) throw Error('Empty source: ' + file)
  // Local illustrations follow the source revision, even when the route moves.
  return text.replace(/(!\[[^\]]*\]\()([^)]+)\)/g, (_, before, asset) => {
    if (asset.startsWith('/media/')) {
      if (!existsSync(resolve(root, 'shared' + asset))) throw Error('Missing image: ' + asset)
      return before + asset + ')'
    }
    const source = resolve(dirname(absolute), asset)
    const name = relative(root, source).split(sep).join('/')
    if (!/^(content|shared)\/[\w./-]+\.(png|jpe?g|webp|gif|svg)$/i.test(name) || !existsSync(source)) {
      throw Error('Invalid source image: ' + asset)
    }
    files.set(name, source)
    return before + '/illustrations/' + name + ')'
  })
}

// First pass resolves revisions and anchor sets. No link depends on iteration order.
for (const edition of editions) {
  const { version, pages, removed, scenarios, state, data } = edition
  const dataset = datasets[data]
  if (!dataset) throw Error('Missing versioned data: ' + data)
  report.releases[version] = {
    base: edition.base, core: edition.core, codeRef: edition.codeRef, data,
    ...edition.diff, stale: [], redirects: Object.fromEntries(edition.aliases)
  }
  const groupOrder = Object.keys(groups)
  const sorted = [...pages.values()].sort((a, b) =>
    groupOrder.indexOf(a.group) - groupOrder.indexOf(b.group) || a.order - b.order)
  const catalog = nav.versions[version] = { preview: state === 'preview', pages: {}, removed: {} }
  edition.locales = {}
  for (const lang of languages) {
    const localized = edition.locales[lang] = new Map()
    for (const page of sorted) {
      const source = sourceFor(page, lang)
      const body = readBody(source.file)
      const scenario = scenarios.get(page.scenario)
      let tool = page.id === 'reference.config' ? dataset.config : page.id === 'compatibility' ? dataset.compatibility : undefined
      if (page.k16) {
        const rows = dataset.k16.rows.filter(row => page.k16 === 'all' || row.server === page.k16)
        if (!rows.length) throw Error('Missing K16 results: ' + page.id)
        tool = { ...dataset.k16, rows }
      }
      const parts = [...sections(body, page.id), ...toolSections(page, tool, lang)]
      const anchors = parts.map(s => s.anchor).filter(Boolean)
      if (scenario?.anchor) anchors.push(scenario.anchor)
      if (anchors.length !== new Set(anchors).size) throw Error('Duplicate anchor: ' + source.file)
      const alternatives = page.alternatives && Object.fromEntries(
        Object.entries(page.alternatives).map(([tag, value]) => {
          if (!anchors.includes(value.anchor) || !value[lang]) throw Error('Invalid alternative: ' + page.id)
          return [tag, { title: value[lang], anchor: value.anchor }]
        })
      )
      const fingerprint = digest([page.title[lang], body, page.tags, alternatives, page.keywords, scenario, tool, source.stale, page.group, page.order])
      const url = address(lang, version, page)
      report.fingerprints[url] = fingerprint
      if (previous?.fingerprints[url] && previous.fingerprints[url] !== fingerprint) report.impacted.push(url)
      const consumers = report.sources[source.file] ??= []
      if (!consumers.includes(version)) consumers.push(version)
      if (source.stale) report.releases[version].stale.push(page.id)
      const inherited = editions.find(e => e.version === edition.base)?.pages.get(page.id)
      if (inherited && source.version === version && !source.stale &&
          readBody(sourceFor(inherited, lang).file) === body) report.unchanged.push(source.file)
      localized.set(page.id, { ...page, source, body, scenario, tool, parts, anchors, url, fingerprint, alternatives })
      const entry = catalog.pages[page.id] ??= {
        path: page.path, group: page.group, parent: page.parent, title: page.title, anchors: {}, scenario: page.scenario
      }
      entry.anchors[lang] = anchors
    }
  }
  for (const [id, info] of removed) catalog.removed[id] = info.page.path
}

// Second pass renders the text in its reading version and records navigation and attribution.
for (const edition of editions) {
  const { version, aliases, removed, state } = edition
  const isPreview = state === 'preview'
  for (const lang of languages) {
    const pages = edition.locales[lang]
    const common = { lang, version, preview: isPreview }
    const homeMeta = {
      ...common, home: true, title: lang === 'zh' ? '在聊天中分享图片' : 'Share images in chat'
    }
    const rootUrl = home(lang, version)
    const homeCanonical = version === defaultVersion ? (lang === 'zh' ? '/' : '/en/') : rootUrl
    put(rootUrl, { ...homeMeta, canonical: homeCanonical })
    if (version === defaultVersion) {
      put('/' + lang + '/', { ...homeMeta, canonical: homeCanonical })
      if (lang === 'zh') put('/', homeMeta)
      redirect(home(lang, 'latest'), rootUrl)
    }
    const documents = []
    search.set(lang + '/' + version, documents)
    for (const page of pages.values()) {
      const { id, source, url, title, tags, scenario, body, keywords, tool, parts, alternatives } = page
      const preferred = editions.find(e => e.version === defaultVersion).locales[lang].get(id)
      const canonical = preferred?.fingerprint === page.fingerprint ? preferred.url : url
      const markdown = resolveLinks(body, lang, version, pages, id)
      put(url, {
        ...common, id, title: title[lang], tags, scenario, tool, k16: page.k16, canonical, alternatives,
        source: source.version, file: source.file, stale: source.stale, translated: source.translated,
        consumers: report.sources[source.file]
      }, markdown)
      documents.push({ id, version, url, tags, title: title[lang], keywords, sections: parts, alternatives })
      if (version === defaultVersion) redirect(address(lang, 'latest', page), url)
    }
    for (const [id, { page, alternative, last }] of removed) {
      put(address(lang, version, page), { ...common, id, unavailable: true, title: page.title[lang], alternative, last })
    }
    // An unavailable topic has an explanatory landing page, never a future article.
    for (const other of editions) {
      for (const [id, page] of other.pages) {
        if (pages.has(id) || removed.has(id) || nav.versions[version].removed[id]) continue
        if (aliases.has(page.path) || [...pages.values()].some(p => p.path === page.path)) continue
        nav.versions[version].removed[id] = page.path
      }
    }
    for (const [id, path] of Object.entries(nav.versions[version].removed)) {
      if (removed.has(id)) continue
      const topic = editions.find(v => v.pages.has(id)).pages.get(id)
      put(rootUrl + path + '/', { ...common, id, unavailable: true, title: topic.title[lang] })
    }
    for (const [path, id] of aliases) {
      const destination = address(lang, version, pages.get(id) ?? removed.get(id).page)
      redirect(rootUrl + path + '/', destination)
      if (version === defaultVersion) redirect(home(lang, 'latest') + path + '/', destination)
    }
    const file = `releases/${version}/${lang}.md`
    const body = resolveLinks(readBody(file), lang, version, pages, 'releases')
    const release = edition.notes ??= {}
    release[lang] = body
    put(rootUrl + 'releases/', { ...common, id: 'releases', title: 'ChatImage ' + version, file }, body)
    if (version === defaultVersion) redirect(home(lang, 'latest') + 'releases/', rootUrl + 'releases/')
  }
}

for (const lang of languages) {
  const body = editions.map(v =>
    `## [${v.version}](${home(lang, v.version)}releases/)${v.state === 'preview' ? (lang === 'zh' ? ' · 演示' : ' · Demo') : ''} {#v${v.version.replaceAll('.', '-')}}\n\n${v.notes[lang]}`
  ).join('\n\n')
  put('/' + lang + '/releases/', {
    lang, version: defaultVersion, id: 'releases', aggregate: true,
    title: lang === 'zh' ? '更新日志' : 'Releases'
  }, body)
}

for (const [path, id] of Object.entries(legacy)) {
  const edition = editions.find(v => v.version === defaultVersion)
  redirect(path, address('zh', defaultVersion, edition.pages.get(id) ?? edition.removed.get(id)?.page))
}

function write(path, value) {
  const file = resolve(out, path)
  if (!file.startsWith(out + sep)) throw Error('Unexpected destination: ' + file)
  mkdirSync(dirname(file), { recursive: true })
  writeFileSync(file, value)
}

// Replace only the disposable tree and only after the entire graph passed validation.
const modIcon = readFileSync(resolve(root, '../origin/src/main/resources/logo.png'))
rmSync(out, { recursive: true, force: true })
write('navigation.json', json(nav))
write('report.json', json(report))
write('redirects.json', json(Object.fromEntries(redirects)))
cpSync(resolve(root, 'shared/media'), resolve(out, 'public/media'), { recursive: true })
write('public/media/logo.png', modIcon)
for (const [name, file] of files) write('public/illustrations/' + name, readFileSync(file))
for (const [url, content] of output) write(url.slice(1) + 'index.md', content)
for (const [scope, documents] of search) write('public/search/' + scope + '.json', JSON.stringify(documents))
for (const [from, to] of redirects) {
  write('public' + from + 'index.html', `<!doctype html><meta charset="utf-8"><title>ChatImage</title>
<meta name="robots" content="noindex"><link rel="canonical" href="${origin}${to}">
<script>location.replace("${to}"+location.hash)</script>
<meta http-equiv="refresh" content="0;url=${to}"><a href="${to}">ChatImage · ${defaultVersion}</a>`)
}
console.log(`Generated ${output.size} pages and ${redirects.size} redirects. Default: ${defaultVersion}.`)
for (const [version, info] of Object.entries(report.releases)) {
  console.log(`${version} +${info.added.length} ~${info.edited.length} -${info.removed.length} · metadata ${info.metadata.length} · reused ${info.reused.length} · translations pending ${info.stale.length}`)
}
if (report.unchanged.length) console.warn('Consider reusing unchanged files:', report.unchanged)
if (report.impacted.length) console.log('Updated routes:', report.impacted)
console.log('Source impact and all changes: .generated/report.json')
