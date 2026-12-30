import { groups, tags } from '../catalog/pages.mjs'

const knownTags = Object.values(tags).flat()
export const byVersion = (a, b) => b.localeCompare(a, 'en', { numeric: true })
export const languages = ['zh', 'en']
export const home = (lang, version) => `/${lang}/${version}/`
export const address = (lang, version, page) => home(lang, version) + page.path + '/'

function checkPath(path) {
  if (!/^[a-z0-9-]+(\/[a-z0-9-]+)*$/.test(path) || path.split('/').includes('index')) {
    throw Error('Invalid path: ' + path)
  }
}

// Resolve the graph before filtering previews. A published version may never inherit a draft.
export function resolveVersions(releases, defaultVersion, preview = false) {
  const index = new Map()
  for (const release of releases) {
    const { version, state } = release
    if (!/^\d+\.\d+\.\d+$/.test(version) || index.has(version)) throw Error('Invalid or duplicate version: ' + version)
    if (!['preview', 'public'].includes(state)) throw Error('Invalid release state: ' + version)
    index.set(version, release)
  }
  if (index.get(defaultVersion)?.state !== 'public') throw Error('Default must be public')
  const resolving = new Set()
  const resolved = new Map()

  function visit(version) {
    if (resolved.has(version)) return resolved.get(version)
    if (resolving.has(version)) throw Error('Inheritance cycle: ' + version)
    const release = index.get(version)
    if (!release) throw Error('Missing base: ' + version)
    resolving.add(version)
    const base = release.base && visit(release.base)
    if (release.state === 'public' && base?.state === 'preview') throw Error('Public version inherits preview: ' + version)

    const pages = new Map(base?.pages)
    const removed = new Map(base?.removed)
    const aliases = new Map(base?.aliases)
    const scenarios = new Map(base?.scenarios)
    for (const [id, patch] of Object.entries(release.scenarios ?? {})) {
      scenarios.set(id, { ...scenarios.get(id), ...patch, id, revision: version })
    }
    const changed = new Set()
    const diff = { added: [], edited: [], metadata: [], removed: [], reused: [], scenarios: Object.keys(release.scenarios ?? {}) }
    for (const change of release.changes ?? []) {
      const { id, remove, restore, body, en, ...meta } = change
      if (!/^[a-z0-9-]+(\.[a-z0-9-]+)*$/.test(id) || changed.has(id)) throw Error('Invalid or duplicate ID: ' + id)
      changed.add(id)
      const old = pages.get(id)
      if (remove) {
        if (!old) throw Error('Unknown removal: ' + id)
        removed.set(id, { page: old, last: base.version, alternative: remove })
        pages.delete(id)
        diff.removed.push(id)
        continue
      }
      if (!!restore !== removed.has(id)) throw Error('Explicit restoration required: ' + id)
      const previous = old ?? removed.get(id)?.page
      const page = { order: pages.size, ...previous, ...meta, id }
      if (body) page.source = body === true ? version : body
      // en records the Chinese revision this translation was checked against.
      if (en) page.translation = { source: version, matches: en }
      if (!page.source || !Object.hasOwn(groups, page.group) || !page.title?.zh || !page.title.en) {
        throw Error('Incomplete page: ' + id)
      }
      if (page.tags?.some(tag => !knownTags.includes(tag))) throw Error('Unknown tag: ' + id)
      if (previous && previous.path !== page.path) {
        aliases.set(previous.path, id)
        if (aliases.get(page.path) === id) aliases.delete(page.path)
      }
      if (body || en) page.revision = version
      pages.set(id, page)
      removed.delete(id)
      diff[!old ? 'added' : body || en ? 'edited' : 'metadata'].push(id)
    }
    const paths = new Set(aliases.keys())
    const ancestry = new Set([...(base?.ancestry ?? []), version])
    for (const page of [...pages.values(), ...[...removed.values()].map(item => item.page)]) {
      checkPath(page.path)
      if (paths.has(page.path)) throw Error('Route collision: ' + page.path)
      paths.add(page.path)
      if (!ancestry.has(page.source) || (page.translation && !ancestry.has(page.translation.matches))) {
        throw Error('Unknown source revision: ' + page.id)
      }
      if (page.scenario && !scenarios.has(page.scenario)) throw Error('Unknown scenario: ' + page.scenario)
      if (!changed.has(page.id) && pages.has(page.id)) diff.reused.push(page.id)
    }
    for (const { alternative } of removed.values()) {
      if (alternative !== true && !pages.has(alternative)) throw Error('Missing alternative: ' + alternative)
    }
    resolving.delete(version)
    const result = {
      version, state: release.state, data: release.data ?? base?.data, core: release.core ?? base?.core,
      codeRef: release.codeRef, base: release.base, ancestry, pages, scenarios, removed, aliases, diff
    }
    resolved.set(version, result)
    return result
  }

  return [...index.keys()].sort(byVersion).map(visit).filter(v => preview || v.state === 'public')
}

export function sourceFor(page, lang) {
  const english = lang === 'en' && page.translation
  const version = english ? page.translation.source : page.source
  return {
    version,
    stale: lang === 'en' && page.translation?.matches !== page.source,
    translated: !!english,
    file: `content/${version}/${english ? 'en' : 'zh'}/${page.id.replaceAll('.', '/')}.md`
  }
}
