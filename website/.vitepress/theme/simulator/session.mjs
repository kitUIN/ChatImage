import { cabin, samples } from '../../../scenarios/index.mjs'
import { encode } from './message.mjs'
import { defaultLimitMiB } from './settings.mjs'

// Never serialize this map, even to sessionStorage. A reload discards files,
// edited drafts and permissions. SSR renders a separate, pristine example.
const sessions = new Map()
const preferences = new Map()
const permissions = new Map()
function permissionsFor(version) {
  if (!permissions.has(version)) permissions.set(version, new Set())
  return permissions.get(version)
}
export const dimensions = { width: 125, height: 125, paddingLeft: 1, paddingRight: 1, paddingTop: 1, paddingBottom: 1 }
export const defaultPreferences = {
  ...dimensions, links: true, cq: true, gifRate: 1,
  autoUseFileName: false, fileLimitMiB: defaultLimitMiB,
  nsfw: false, timeout: 60, dragImage: true, dragUseCicode: true,
  experimentalTextComponentCompatibility: true
}
const preferenceListeners = new Set()

export function getPreferences(version) {
  return { ...(preferences.get(version) ?? {}) }
}

export function subscribePreferences(listener) {
  preferenceListeners.add(listener)
  return () => preferenceListeners.delete(listener)
}

// The End screen edits the simulated client, across its scenes. In contrast,
// the teaching controls above chat can override one example independently.
export function saveSetting(version, field, value) {
  if (!preferences.has(version)) preferences.set(version, {})
  preferences.get(version)[field] = value
  for (const [key, state] of sessions) {
    if (key.startsWith(version + '/')) state.config[field] = value
  }
  for (const listener of preferenceListeners) listener(version, field, value)
}

export function resetPreferences(version) {
  const existing = preferences.get(version)
  preferences.delete(version)
  if (existing) {
    for (const [key, state] of sessions) {
      if (!key.startsWith(version + '/')) continue
      for (const field of Object.keys(existing)) {
        state.config[field] = field === 'gifRate' ? (state.defaultGifRate ?? 1) : defaultPreferences[field]
      }
    }
  }
  for (const listener of preferenceListeners) listener(version, null, null)
}

function exampleMessage(raw, split) {
  const message = { raw, files: new Map(), time: Date.now() }
  // Model a chat plugin that styled the file name separately from the URL.
  const at = split ? raw.indexOf('/media/') : -1
  if (at >= 0) {
    const end = at + '/media/'.length
    message.components = [raw.slice(0, end), raw.slice(end)]
  }
  return message
}

export function initial(scenario, lang) {
  const { draft = '', messages = [], token, pages } = scenario[lang]
  return {
    draft,
    book: pages ? { index: 0, pages: pages.map(page => ({ ...page })) } : null,
    files: new Map(token ? [[token, samples.get(cabin)]] : []),
    history: messages.map((raw, i) => exampleMessage(raw, scenario.id === 'cicode' && i === 0)),
    config: {
      ...defaultPreferences, server: 'on', gifRate: scenario.gifRate ?? 1
    },
    defaultGifRate: scenario.gifRate ?? 1,
    generator: scenario.controls.includes('generator') ? {
      url: cabin, name: lang === 'zh' ? '小屋' : 'Cabin', pre: '[', suf: ']', nsfw: false
    } : null,
    permissions: new Set(),
    timeout: scenario.id === 'retry',
    dirty: false
  }
}

export function session(key, scenario, lang, reset = false) {
  if (typeof window === 'undefined') return initial(scenario, lang)
  if (reset || !sessions.has(key)) {
    const state = initial(scenario, lang)
    const version = key.split('/')[0]
    if (!reset) Object.assign(state.config, preferences.get(version))
    state.permissions = permissionsFor(version)
    sessions.set(key, state)
  }
  return sessions.get(key)
}

export function copyToPlayground(key, source, confirm) {
  if (sessions.get(key)?.dirty && !confirm()) return false
  sessions.set(key, {
    draft: source.draft, files: new Map(source.files), config: { ...source.config },
    history: source.history.map(message => ({ ...message, files: new Map(message.files) })),
    dirty: true, timeout: false, permissions: permissionsFor(key.split('/')[0])
  })
  return true
}

// Only selected files can turn a token into a preview. Keep a snapshot on each
// message so selecting a different file with the same name cannot replace it.
export function snapshot({ draft, files }) {
  return { raw: draft, files: new Map([...files].filter(([token]) => draft.includes(token))) }
}

function randomId(length) {
  const bytes = crypto.getRandomValues(new Uint8Array(length))
  return Array.from(bytes, b => b.toString(16).padStart(2, '0')).join('')
}

// Simulate STORED locally. Keep the selected files on the draft for Edit and
// recall, and only resolve a simulated reference within the published message.
export function publishAttachments(draft) {
  const files = new Map()
  const raw = draft.raw.replace(/ci-draft:\/\/[a-f0-9]{26}(\.\w+)/g, (token, ext) => {
    if (!draft.files.has(token)) return token
    const ref = 'ci://' + randomId(16) + ext
    files.set(ref, draft.files.get(token))
    return ref
  })
  return { raw, files }
}

export function uploadLimitMiB(config) {
  return config.server === 'local' ? config.fileLimitMiB : defaultLimitMiB
}

function displayName(file, source) {
  // Browsers often give a clipboard bitmap a synthetic "image.png" name.
  if (source === 'paste' && /^image\.png$/i.test(file.name)) return ''
  const name = file.name.slice(0, Math.max(0, file.name.lastIndexOf('.')))
  return name.trim() && !/[\\/\r\n]|ci-draft:|file:/i.test(name) ? name : ''
}

export function insertFiles(current, files, from, to, source = 'drop') {
  if (source === 'drop' && !current.config.dragImage) return null
  const command = current.draft.trimStart().startsWith('/chatimage ')
  if (command && files.length !== 1) return null
  const code = !command && (source !== 'drop' || current.config.dragUseCicode)
  const additions = new Map()
  for (const file of files) {
    const ext = file.name.match(/\.(png|jpe?g|jfif|gif|bmp|ico|webp)$/i)?.[1] ?? file.type?.split('/')[1] ?? 'png'
    const token = 'ci-draft://' + randomId(13) + '.' + ext.toLowerCase()
    additions.set(token, file)
  }
  const tokens = [...additions.keys()]
  let value = code ? tokens.map(url => encode({ url })).join('') : tokens.join(' ')
  const available = 256 - current.draft.length + (to - from)
  if (code && current.config.autoUseFileName) {
    const named = tokens.map(url => encode({ url, name: displayName(additions.get(url), source) })).join('')
    if (named.length <= available) value = named
  }
  if (!command && !code) {
    if (from > 0 && !/\s/.test(current.draft[from - 1])) value = ' ' + value
    if (to < current.draft.length && !/\s/.test(current.draft[to])) value += ' '
  }
  if (value.length > available) return null
  for (const [token, file] of additions) current.files.set(token, file)
  current.draft = current.draft.slice(0, from) + value + current.draft.slice(to)
  return from + value.length
}
