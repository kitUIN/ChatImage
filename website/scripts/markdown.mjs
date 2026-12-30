import { address } from './versions.mjs'

export function sections(text, id) {
  const result = [{ anchor: '', title: '', text: '' }]
  let fence = false
  for (const line of text.split(/\r?\n/)) {
    if (/^(```|~~~)/.test(line)) fence = !fence
    if (!fence && /^#{2,6} /.test(line)) {
      const match = line.match(/^#+ (.+) \{#([\w-]+)\}\s*$/)
      if (!match) throw Error('Missing stable heading ID: ' + id + ' ' + line)
      result.push({ anchor: match[2], title: match[1], text: '' })
    } else {
      result.at(-1).text += ' ' + line.replace(/\[([^\]]+)\]\([^)]+\)/g, '$1').replace(/[`*|]/g, '')
    }
  }
  return result
}

export function resolveLinks(text, lang, version, pages, id) {
  return text.replace(/\]\((?:doc:([\w.-]+)|(?=#))(#[^)]*)?\)/g, (_, target = id, hash = '') => {
    const page = pages.get(target)
    if (!page || (hash && !page.anchors.includes(hash.slice(1)))) {
      throw Error(`Broken link in ${lang}/${version}/${id}: ${target}${hash}`)
    }
    return '](' + address(lang, version, page) + hash + ')'
  })
}

export function toolSections(page, data, lang) {
  if (page.k16) {
    return [{
      anchor: 'results', title: lang === 'zh' ? '双客户端测试结果' : 'Two-client test results',
      text: data.rows.map(row => [row.id, row.minecraft, row.server, row.build, row.loader,
        row.loaderVersion, row.date, row.blocker?.[lang]].filter(Boolean).join(' ')).join(' ')
    }]
  }
  if (page.id === 'reference.config') {
    return [
      { anchor: 'generator', title: lang === 'zh' ? '配置生成器' : 'Config generator', text: 'JSON' },
      ...(data?.fields ?? []).map(field => ({
        anchor: field.key, title: field.key, text: field.title[lang] + ' ' + field.description[lang]
      }))
    ]
  }
  if (page.id === 'compatibility') {
    return [
      { anchor: 'matrix', title: 'Minecraft', text: [...new Set(data.rows.map(row => row.minecraft))].join(' ') },
      ...data.integrations.map(group => ({
        anchor: group.id, title: group.title[lang],
        text: [group.note[lang], ...(group.projects ?? []).flatMap(project => [project.name, project.id])]
          .filter(Boolean).join(' '),
      })),
    ]
  }
  return []
}
