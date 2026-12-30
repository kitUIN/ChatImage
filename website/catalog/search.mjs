import { tags } from './pages.mjs'

export function matchesTags(selected, values) {
  return Object.values(tags).every(group => {
    const wanted = group.filter(tag => selected.includes(tag))
    const specified = group.some(tag => values.includes(tag))
    return !wanted.length || !specified || wanted.some(tag => values.includes(tag))
  })
}

function normalize(input) {
  return input.normalize('NFKC').toLowerCase().replace(/\bwin\b/g, 'windows').replace(/\bmac\b/g, 'macos')
}

// Each document owns all its sections. Score matching anchors inside that document only.
export function search(documents, query, filters = []) {
  const tokens = normalize(query).trim().split(/\s+/).filter(Boolean)
  const hits = match(documents, tokens, filters)
  if (hits.length || !/\p{Script=Han}/u.test(query) || !Intl.Segmenter) return hits
  const words = new Intl.Segmenter('zh', { granularity: 'word' }).segment(normalize(query))
  return match(documents, [...words].filter(part => part.isWordLike).map(part => part.segment), filters)
}

function match(documents, tokens, filters) {
  const hits = []
  for (const doc of documents) {
    const alternative = !matchesTags(filters, doc.tags) && filters.map(tag => doc.alternatives?.[tag]).find(Boolean)
    if (!matchesTags(filters, [...doc.tags, ...Object.keys(doc.alternatives ?? {})])) continue
    let score = 0
    const title = normalize(doc.title)
    const keywords = normalize([doc.keywords, ...doc.tags].join(' '))
    const sections = doc.sections.map(({ title, text }) => [normalize(title), normalize(text)])
    const weights = sections.map(() => 0)
    for (const token of tokens) {
      const points = sections.map(([name, body], index) => {
        const value = name === token ? 18 : name.includes(token) ? 9 : body.includes(token) ? 3 : 0
        weights[index] += value
        return value
      })
      const best = Math.max(title === token ? 32 : title.includes(token) ? 16 : 0,
        keywords.includes(token) ? 10 : 0, ...points)
      if (!best) { score = -1; break }
      score += best
    }
    if (score < 0) continue
    const section = doc.sections[weights.indexOf(Math.max(...weights))]
    const topicMatch = tokens.every(t => title.includes(t) || keywords.includes(t))
    const anchor = alternative || (section?.anchor && (Math.max(...weights) >= 9 || !topicMatch) ? section : null)
    hits.push({
      ...doc, score, section: anchor?.title, href: doc.url + (anchor ? '#' + anchor.anchor : '')
    })
  }
  return hits.sort((a, b) => b.score - a.score)
}
