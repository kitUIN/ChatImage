import { computed } from 'vue'
import { useData } from 'vitepress'

export function useDocs() {
  const { frontmatter: meta, theme, hash } = useData()
  const lang = computed(() => meta.value.lang || 'zh')
  const version = computed(() => meta.value.version || theme.value.defaultVersion)
  const edition = computed(() => theme.value.versions[version.value])
  const current = computed(() => edition.value.pages[meta.value.id])
  const pages = computed(() => Object.entries(edition.value.pages).map(([id, page]) => ({ id, ...page })))
  const t = (zh, en) => lang.value === 'zh' ? zh : en
  const groupName = id => t(...theme.value.groups[id])

  function url(id, v = version.value, l = lang.value) {
    const base = '/' + l + '/' + v + '/'
    if (!id) return base
    if (id === 'releases') return v === theme.value.defaultVersion ? '/' + l + '/releases/' : base + 'releases/'
    const e = theme.value.versions[v]
    const path = e.pages[id]?.path ?? e.removed[id]
    return path ? base + path + '/' : base
  }

  function switchTo(v, l) {
    const { id, aggregate } = meta.value
    if (id === 'releases') {
      if (aggregate && v === version.value) return '/' + l + '/releases/' + hash.value
      return url(null, v, l) + 'releases/'
    }
    const target = theme.value.versions[v].pages[id]
    const keep = target?.anchors[l].includes(hash.value.slice(1))
    return url(id, v, l) + (keep ? hash.value : '')
  }

  return { meta, lang, version, edition, current, pages, theme, hash, t, groupName, url, switchTo }
}
