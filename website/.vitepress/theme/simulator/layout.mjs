import { commandHead, nameToken } from './commands.mjs'

// Minecraft 1.20.1 advances in GUI units, including the gap after a glyph.
function advance(char) {
  if (char === '\n' || char === '\u200c') return 0
  if ("!',.:;i|".includes(char)) return 2
  if ('`l'.includes(char)) return 3
  if (' "()*I[]t{}'.includes(char)) return 4
  if ('<>fk'.includes(char)) return 5
  if ('@~'.includes(char)) return 7
  if (/[\u3000-\u30ff\u3200-\u9fff\uf900-\ufaff\uff01-\uff5e]/u.test(char)) return 9
  if (/[\uac00-\ud7af]/u.test(char)) return 8
  return 6
}

export function textWidth(text) {
  let width = 0
  for (const char of text) width += advance(char)
  return width
}

// Font.split and MultiLineLabel don't add the continuation space used in chat.
export function wrapText(text, width) {
  return wrapParts([{ text }], width).map(line => line.filter(p => p.index >= 0).map(p => p.text).join(''))
}

export function wrapParts(parts, width = 320) {
  const limit = Math.max(1, width)
  const glyphs = []
  parts.forEach(({ text }, index) => {
    for (const char of text) glyphs.push({ char, index })
  })

  const lines = []
  let continuation = false
  let start = 0
  while (start < glyphs.length) {
    let end = start
    let used = 0
    let space = -1
    // The line breaker sees one styled stream. A space in an earlier part
    // can still be the right break when a label or URL overflows.
    for (; end < glyphs.length; end++) {
      const { char } = glyphs[end]
      if (char === '\n') break
      if (char === ' ') space = end
      const next = used + advance(char)
      if (used > 0 && next > limit) {
        if (space >= 0) end = space
        break
      }
      used = next
    }

    // ComponentRenderUtils adds an unstyled indent *after* measuring the line.
    const line = continuation ? [{ text: ' ', index: -1 }] : []
    for (let i = start; i < end; i++) {
      const { char, index } = glyphs[i]
      const last = line.at(-1)
      if (last?.index === index) last.text += char
      else line.push({ ...parts[index], text: char, index })
    }
    lines.push(line)
    const separator = glyphs[end]?.char
    continuation = separator !== '\n'
    start = end + (separator === ' ' || separator === '\n' ? 1 : 0)
  }
  if (!lines.length || glyphs.at(-1)?.char === '\n') lines.push([])
  return lines
}

// Match ImageCommands' Brigadier literals, string name and greedy URL.
const literal = '#aaaaaa'
const first = '#55ffff'
const second = '#ffff55'
const unparsed = '#ff5555'

export function commandParts(text) {
  if (!text.startsWith('/')) return [{ text, color: '#e0e0e0' }]
  const match = commandHead.exec(text)
  const head = match?.[0] ?? '/'
  const parts = [{ text: head, color: literal }]
  const rest = text.slice(head.length)
  if (!rest) return parts
  const name = match?.[1] === 'send' && nameToken.exec(rest)?.[0]
  if (!name) {
    parts.push({ text: rest, color: match?.[1] === 'url' ? first : unparsed })
    return parts
  }
  parts.push({ text: name, color: first })
  const tail = rest.slice(name.length)
  const url = tail.trimStart()
  if (tail.length > url.length) parts.push({ text: tail.slice(0, tail.length - url.length), color: literal })
  if (url) parts.push({ text: url, color: second })
  return parts
}
