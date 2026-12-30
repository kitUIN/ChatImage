import { samples } from '../../../scenarios/index.mjs'

// Match ChatImageCode's plain-text grammar separately from explicit image codes.
const link = /(?<![\w@./:-])(?:https?:\/\/(?:[\w.-]+|\[[\da-f:.]+\])|[\w.-]+\.[a-z]{2,})(?::\d{1,5})?\/[^\s<>"?#]*?\.(?:png!thumbnail|bmp|png|jpe?g|gif|ico|webp)(?![\w/]|\.\w)(?:[?#][\w%=&+~./:?#@$!*-]*)?/gi
const command = /^\/chatimage +(?:url|send +("(?:[^"\\]|\\["\\])*"|'(?:[^'\\]|\\['\\])*'|[\w.+-]+)) +(.+)$/

export function httpUrl(input) {
  const value = input.trim()
  if (!/^https?:\/\//i.test(value) || /[%](?![\da-f]{2})|[\\<>"\x00-\x1f]/i.test(value)) return
  try {
    const url = new URL(value)
    if (url.port !== '0' && !url.username && !url.password) return url.href
  } catch {
    // Unparseable hosts and out-of-range ports stay plain text.
  }
}

function escape(value) {
  const safe = value.replaceAll('&#', '&#38;#').replaceAll(',', '&#44;')
  return safe.includes(']]') || safe.endsWith(']') ? safe.replaceAll(']', '&#93;') : safe
}

export function encode({ url, name = '', pre = '[', suf = ']', nsfw = false }) {
  let result = '[[CICode,url=' + escape(url)
  if (name) result += ',name=' + escape(name)
  if (pre !== '[') result += ',pre=' + escape(pre)
  if (suf !== ']') result += ',suf=' + escape(suf)
  if (nsfw) result += ',nsfw=true'
  return result + ']]'
}

function parseTag(raw, ci) {
  const fields = { pre: '[', suf: ']' }
  for (const field of raw.split(',')) {
    const split = field.indexOf('=')
    const key = split < 0 ? '' : field.slice(0, split).trim()
    const value = field.slice(split + 1)
    if (!ci) {
      if (key !== 'url') continue
      fields.url = value.replaceAll('&#44;', ',').replaceAll('&#91;', '[')
        .replaceAll('&#93;', ']').replaceAll('&amp;', '&')
      break
    }
    const decoded = value.replaceAll('&#44;', ',').replaceAll('&#93;', ']').replaceAll('&#38;#', '&#')
    switch (key) {
      case '': return { error: 'invalid' }
      case 'url':
        if (fields.url !== undefined) return { error: 'duplicate' }
        fields.url = decoded
        break
      case 'name': fields.name = decoded; break
      case 'pre': case 'prefix': fields.pre = decoded; break
      case 'suf': case 'suffix': fields.suf = decoded; break
      case 'nsfw':
        if (!/^(true|false)$/i.test(decoded.trim())) return { error: 'boolean' }
        fields.nsfw = decoded.trim().toLowerCase() === 'true'
    }
  }
  return fields
}

// A book's show_text must be exactly one CICode. Keep the visible caption
// separate from the chat label, including when name/pre/suf are present.
export function parseHover({ text, hover }) {
  if (hover.startsWith('[[CICode,') && hover.endsWith(']]') && !/[\r\n\u0085\u2028\u2029]/.test(hover)) {
    const { parts } = parseMessage({ raw: hover }, { links: false, cq: false })
    if (parts.length === 1 && parts[0].src) return { ...parts[0], text }
  }
  return { text, notice: hover }
}

export function parseMessage({ raw, files = new Map(), components }, {
  links = true, cq = true, label = 'Image', experimentalTextComponentCompatibility = true
} = {}) {
  const parts = []
  // ComponentScanner always reserves the entire match first. Scanning fragments
  // separately would expose a URL embedded in a split confirmation-only tag.
  const boundaries = []
  if (!experimentalTextComponentCompatibility && components) {
    let offset = 0
    for (const component of components) {
      offset += component.length
      if (offset < raw.length) boundaries.push(offset)
    }
  }
  let problem = ''
  function append(text) {
    if (text) parts.push({ text })
  }
  function image(text, { url, name, pre = '[', suf = ']', nsfw, error }, index = 0) {
    if (boundaries.some(end => index < end && index + text.length > end)) return append(text)
    if (!error && files.has(url)) {
      parts.push({ text: pre + (name ?? label) + suf, url, src: files.get(url), local: true, nsfw })
      return
    }
    const src = url && httpUrl(url)
    if (!src || error) {
      problem ||= error || (url?.trim() ? 'address' : 'missing')
      return append(text)
    }
    parts.push({ text: pre + (name ?? label) + suf, url: src, src: samples.get(src) ?? src, external: !samples.has(src), nsfw })
  }
  function plain(text, offset) {
    let start = 0
    if (links) {
      for (const match of text.matchAll(link)) {
        append(text.slice(start, match.index))
        const url = match[0]
        image(url, { url: url.includes('://') ? url : 'https://' + url }, offset + match.index)
        start = match.index + url.length
      }
    }
    append(text.slice(start))
  }

  if (/^\/chatimage(?: |$)/.test(raw)) {
    const match = command.exec(raw)
    if (!match) return { parts: [{ text: raw }], problem: 'command' }
    let name = match[1]
    if (name && /^['"]/.test(name)) name = name.slice(1, -1).replace(/\\(.)/g, '$1')
    image(raw, { url: match[2], name })
  } else {
    // Reserve each full tag before validation. An inner URL must never leak out
    // of a disabled CQCode or an invalid or incomplete confirmation request.
    let start = 0
    const tokens = /\[\[CICode,|\[CQ:image,|ci-draft:\/\/[a-f0-9]{26}\.\w+|ci:\/\/[a-f0-9]{32}\.\w+/g
    for (let match; (match = tokens.exec(raw));) {
      const token = match[0]
      plain(raw.slice(start, match.index), start)
      if (token.startsWith('ci://') && (!links || !files.has(token))) {
        append(token)
      } else if (token.startsWith('ci')) {
        image(token, { url: token }, match.index)
      } else {
        const ci = token === '[[CICode,'
        const end = ci ? ']]' : ']'
        let pos = raw.indexOf(end, tokens.lastIndex)
        if (pos === -1) {
          append(raw.slice(match.index))
          problem ||= 'incomplete'
          start = raw.length
          break
        }
        if (ci) while (raw[pos + 2] === ']') pos++
        const fields = raw.slice(tokens.lastIndex, pos)
        tokens.lastIndex = pos + end.length
        const text = raw.slice(match.index, tokens.lastIndex)
        if (ci || cq) image(text, parseTag(fields, ci), match.index)
        else append(text)
      }
      start = tokens.lastIndex
    }
    plain(raw.slice(start), start)
  }
  return { parts, problem }
}
