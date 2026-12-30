import { readFileSync, readdirSync, existsSync } from 'node:fs'
import { resolve, relative, sep } from 'node:path'

const navigation = JSON.parse(readFileSync('.generated/navigation.json', 'utf8'))
const dist = resolve(navigation.preview ? '.vitepress/dist-preview' : '.vitepress/dist')
const aliases = JSON.parse(readFileSync('.generated/redirects.json', 'utf8'))
const pages = new Map()
const links = []
for (const file of readdirSync(dist, { recursive: true })) {
  if (!file.endsWith('index.html')) continue
  const url = '/' + file.split(sep).join('/').slice(0, -'index.html'.length)
  const html = readFileSync(resolve(dist, file), 'utf8').replace(/<script\b[^>]*>[\s\S]*?<\/script>/g, '')
  const ids = new Set()
  for (const [, id] of html.matchAll(/\sid="([^"]+)"/g)) {
    if (ids.has(id)) throw Error(`Duplicate HTML id: ${url}#${id}`)
    ids.add(id)
  }
  pages.set(url, ids)
  for (const [, href] of html.matchAll(/<(?:a|img)\s[^>]*?\b(?:href|src)="([^"]+)"/g)) {
    if (/^(?:https?:|mailto:|data:|\/\/)/.test(href)) continue
    links.push([url, href])
  }
}

function check(from, href) {
  const { pathname, hash } = new URL(href, 'http://localhost' + from)
  const target = aliases[pathname] ?? pathname
  const file = resolve(dist, '.' + target)
  if (!pages.has(target) && (relative(dist, file).startsWith('..') || !existsSync(file))) {
    throw Error(`Broken static link: ${from} → ${href}`)
  }
  if (hash && !pages.get(target)?.has(decodeURIComponent(hash.slice(1)))) {
    throw Error(`Missing rendered anchor: ${from} → ${href}`)
  }
}
for (const [from, href] of links) check(from, href)
for (const [version, release] of Object.entries(navigation.versions)) {
  for (const lang of ['zh', 'en']) {
    const index = JSON.parse(readFileSync(resolve(dist, 'search', lang, version + '.json'), 'utf8'))
    if (index.length !== Object.keys(release.pages).length || new Set(index.map(d => d.id)).size !== index.length) {
      throw Error('Search index does not match catalog: ' + lang + '/' + version)
    }
    for (const doc of index) {
      const entry = release.pages[doc.id]
      if (doc.url !== `/${lang}/${version}/${entry.path}/` || !pages.has(doc.url)) throw Error('Incorrect search URL: ' + doc.url)
      for (const id of entry.anchors[lang]) check('/', doc.url + '#' + id)
    }
  }
}
console.log(`Verified ${pages.size} static entries, ${links.length} links and all search anchors.`)
