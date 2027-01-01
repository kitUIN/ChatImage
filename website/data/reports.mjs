import { compatibility } from './2.0.0/compatibility.mjs'
import { k16 } from './2.0.0/k16.mjs'
import { bukkit, native, plugins } from './2.0.1/tests.mjs'
import { runs } from './2.0.1/retests.mjs'
import { sourceBuilds, sourceReport } from './2.0.1/mc121.mjs'
import { scenarios, statuses, reasons, groups } from './test-cases.mjs'

export const snapshots = ['2.0.0', '2.0.1']
export const versionOrder = (a, b) => b.localeCompare(a, 'en', { numeric: true })
const file = ({ jar, sha }) => ({ jar, sha })
const current = '2.0.1'
const clients = new Map(native.map(c => [c.id, c]))
const normalizeStatus = status => status === 'retry' ? 'pass' : (status ?? 'hold')
export const isTested = status => status === 'pass' || status === 'fail'

// A grouped scenario can span two tested builds. Attribute each check only once.
function testedFiles(client, mode, checks, date) {
  if (!client.jar) return []
  const main = { jar: client.jar, sha: client.shaByMode?.[mode] ?? client.sha }
  const coverage = client.coverage
  if (!coverage) return [main]
  const covered = checks.filter(key => coverage.checks.includes(key))
  if (!covered.length) return [main]
  const build = { jar: client.jar, sha: coverage.sha }
  if (covered.length === checks.length) return [build]
  return [
    { ...build, date: coverage.date, scope: covered },
    { ...main, date, scope: checks.filter(key => !covered.includes(key)) },
  ]
}

const scopeLabels = {
  boot: ['启动', 'Startup'], world: ['进世界', 'World entry'], chat: ['聊天', 'Chat'],
  media: ['静图', 'Static images'], gif: ['GIF', 'GIF'], commands: ['命令', 'Commands'],
  parse: ['解析', 'Parsing'], confirm: ['确认', 'Confirmation'], layout: ['布局', 'Layout'],
  history: ['历史记录', 'History'], reload: ['配置重载', 'Reload'], recovery: ['错误恢复', 'Recovery'],
  cancel: ['取消', 'Cancel'], rejoin: ['重进世界', 'Rejoin'],
  N01: ['双端入服', 'Two-client login'], N02: ['发送图片', 'Sending images'],
  N03: ['悬浮下载', 'Download on hover'], N04: ['播放与再次预览', 'Playback and repeat previews'],
  N05: ['反向传图', 'Reverse transfers'], N06: ['离线取图', 'Offline retrieval'], R01: ['断线重连', 'Reconnect'],
}
export function fileScope(artifact, lang) {
  if (!artifact.scope) return ''
  const zh = lang === 'zh'
  return artifact.date + ' · ' + artifact.scope.map(key => scopeLabels[key][zh ? 0 : 1]).join(zh ? '、' : ', ')
}

function featureKeys(mode, client) {
  const ids = (scenarios[mode][2] ?? mode).split(' ').filter(Boolean)
  return client === 'V31' ? ids.filter(id => !['commands', 'reload'].includes(id)) : ids
}

function nativeTasks(c) {
  const modes = c.hold ? { minimal: [], 'mod-server': [], 'network-full': [] } : c.results
  return Object.entries(modes).map(([mode, [id, status, date]]) => {
    const group = mode.startsWith('single-') ? 'solo' : mode.startsWith('R') ? 'network' : 'native'
    const play = mode === 'mod-server' || mode === 'network-full' || group === 'network' ? 'mod' : 'solo'
    const checks = featureKeys(mode, c.id)
    const files = testedFiles(c, mode, checks, date)
    return {
      id: id ?? c.id + '.' + mode,
      mc: c.mc,
      loader: c.loader,
      loaderVersion: c.build,
      play,
      group,
      mode,
      status: normalizeStatus(status),
      hold: c.hold,
      note: c.patched || c.shaByMode?.[mode] ? {
        zh: '此项适用于下方 SHA-256 对应的修复包。',
        en: 'This result applies to the fixed JAR identified by the SHA-256 below.',
      } : undefined,
      date: c.coverage && files[0]?.sha === c.coverage.sha ? c.coverage.date : date ?? null,
      java: c.java?.[mode] ?? c.java?.[play === 'solo' ? 'minimal' : 'network-full'],
      files,
      checks,
    }
  })
}

const pluginTasks = plugins.map(row => {
  const client = clients.get(row.client)
  const mode = client ? 'K16' : 'K15'
  const status = normalizeStatus(row.status)
  return {
    id: row.id,
    mc: row.mc,
    loader: client?.loader,
    loaderVersion: client?.build,
    java: row.java,
    play: row.server,
    build: row.build,
    channel: row.channel,
    group: 'bukkit',
    mode,
    status,
    hold: row.hold,
    date: row.date ?? null,
    files: isTested(status) ? [bukkit, ...(client ? [row.clientFile ?? file(client)] : [])] : [],
    checks: featureKeys(mode),
  }
})

// Merge final verified outcomes so readers only see current results, not retry history.
const base201 = [...native.flatMap(nativeTasks), ...pluginTasks]
const byId = new Map(base201.map(row => [row.id, row]))
const finalMap = new Map(base201.map(row => [row.id, row]))
for (const run of runs) {
  const client = clients.get(run.client)
  const rows = client
    ? nativeTasks({ ...client, ...run })
    : run.items.map(([id, status, date, jar, sha]) => {
      const existing = byId.get(id)
      const files = jar ? [bukkit, { jar, sha }] : existing.files
      return { ...existing, status: normalizeStatus(status), date, files }
    })
  for (const row of rows) finalMap.set(row.id, row)
}
export const latest = [...finalMap.values()]

const history = [
  ...compatibility.rows.filter(r => r.system).map((r, index) => ({
    id: 'baseline-' + (index + 1),
    mc: r.minecraft,
    loader: r.loader,
    loaderVersion: r.loaderVersion,
    java: r.java,
    play: r.side === 'client' ? 'solo' : 'mod',
    group: 'legacy',
    mode: 'baseline',
    date: r.date,
    files: [{ jar: r.jar, sha: r.sha256 }],
    status: 'pass',
    checks: [],
    note: r.note,
  })),
  ...k16.rows.map(r => ({
    id: r.id,
    mc: r.minecraft,
    loader: r.loader,
    loaderVersion: r.loaderVersion,
    play: r.server,
    build: r.build,
    group: 'bukkit',
    mode: 'K16',
    date: r.date,
    status: r.blocker ? 'hold' : 'pass',
    note: r.blocker,
    files: r.blocker ? [] : [
      { jar: 'ChatImage-2.0.0+1.16.5+bukkit.jar', sha: k16.bukkitSha256 },
      { jar: r.jar, sha: r.sha256 },
    ],
    checks: featureKeys('K16'),
  })),
]

export const reports = { '2.0.0': history, [current]: latest, [sourceReport]: sourceBuilds }
export const reportGroups = {
  '2.0.0': ['legacy', 'bukkit'], [current]: ['native', 'bukkit', 'solo', 'network'],
  [sourceReport]: ['source-solo', 'source-server'],
}
export const counts = rows => Object.fromEntries(Object.keys(statuses).map(s => [s, rows.filter(r => r.status === s).length]))

export function scenarioName(row, t) {
  if (row.mode === 'minimal' && row.loader === 'Fabric') return t('单人基础（最小安装）', 'Single-player (minimal)')
  return t(...scenarios[row.mode])
}

export function explanation(row, lang) {
  const reason = row.hold ? reasons[row.hold] : undefined
  return row.note?.[lang] || reason?.[lang === 'zh' ? 0 : 1] || ''
}

export function matches(row, filters) {
  return ['mc', 'play', 'group', 'status'].every(key => !filters[key] || filters[key] === row[key]) &&
    (!filters.loader || filters.loader === row.loader || row.mode === 'K15') &&
    (!filters.os || filters.os === 'Windows')
}

function combination(row) {
  return [row.mc, row.loader, row.play].join('/')
}
const previous = new Map(history.filter(r => r.mode === 'K16').map(r => [combination(r), r]))
export const comparisons = latest.filter(r => r.mode === 'K16').map(after => ({
  before: previous.get(combination(after)), after,
}))

export function exportReport(version, rows, lang, format) {
  const t = (zh, en) => lang === 'zh' ? zh : en
  const data = rows.map(row => ({
    version: row.modVersion ?? version,
    group: t(...groups[row.group]),
    minecraft: row.mc,
    system: 'Windows x64',
    loader: row.loader ?? '',
    loaderVersion: row.loaderVersion ?? '',
    java: row.java ?? '',
    environment: row.play,
    serverBuild: row.build ?? '',
    serverChannel: row.channel ?? '',
    scenario: scenarioName(row, t),
    status: row.status,
    result: t(...statuses[row.status]),
    date: row.date ?? '',
    notes: explanation(row, lang),
    files: row.files.map(f => [fileScope(f, lang), f.jar + ' SHA-256 ' + f.sha].filter(Boolean).join(' · ')).join(' · '),
  }))
  if (format === 'json' || !data.length) return JSON.stringify(data, null, 2)
  const keys = Object.keys(data[0])
  const lines = [keys, ...data.map(d => Object.values(d).map(String))]
  if (format === 'md') {
    lines.splice(1, 0, keys.map(() => '---'))
    return lines.map(line => '| ' + line.map(cell => cell.replaceAll('|', '&#124;')).join(' | ') + ' |').join('\n')
  }
  return '\uFEFF' + lines.map(line => line.map(cell => '"' + cell.replaceAll('"', '""') + '"').join(',')).join('\r\n')
}
