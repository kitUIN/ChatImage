<script setup>
import { computed, ref, reactive, onMounted, watch } from 'vue'
import { Download, ArrowRight, Search, Link, Check } from '@lucide/vue'
import { useDocs } from '../useDocs.mjs'
import { counts, matches, reports, reportGroups, snapshots, versionOrder, exportReport, comparisons, scenarioName, isTested } from '../../../data/reports.mjs'
import { statuses, groups, scenarios } from '../../../data/test-cases.mjs'
import { clientMods, coinstall } from '../../../data/2.0.0/coinstalls.mjs'
import { compatibility } from '../../../data/2.0.0/compatibility.mjs'
import { sourceBuilds, sourceDate, sourcePage, sourceReport } from '../../../data/2.0.1/mc121.mjs'
import TagIcon from '../TagIcon.vue'
import ResultBadge from './ResultBadge.vue'
import TaskDetails from './TaskDetails.vue'

const props = defineProps({ report: String, compare: Boolean })
const { t, lang, url, version, edition } = useDocs()
const lookup = !props.report && !props.compare
const initial = {
  release: props.report || snapshots.at(-1),
  mc: lookup ? '1.20.1' : '',
  loader: lookup ? 'Forge' : '',
  play: lookup ? 'solo' : '',
  os: lookup ? 'Windows' : '',
  group: '',
  status: '',
  addon: '',
}
const f = reactive({ ...initial })
const ready = ref(false)
const copied = ref(false)
const page = ref(1)
const size = 12
const hasSupplement = computed(() => !!edition.value.pages[sourcePage])
const all = computed(() => lookup && hasSupplement.value && f.release === '2.0.1'
  ? [...reports[f.release], ...sourceBuilds] : reports[f.release])
const addonIds = computed(() => Object.keys(edition.value.pages).filter(id =>
  /^compatibility\.(mods|plugins)\./.test(id) || ['catserver', 'arclight', 'mohist'].includes(id.split('.')[2])))
const addons = computed(() => [...addonIds.value, ...Object.keys(clientMods)])
const addonName = id => clientMods[id] || edition.value.pages[id]?.title[lang.value]
const addonUrl = computed(() => clientMods[f.addon] ? url('compatibility.mods') + '#client' : url(f.addon))
const modes = computed(() => ({
  solo: t('单人世界', 'Single-player'),
  mod: t('模组服', 'Mod server'),
  Paper: 'Paper',
  Leaves: 'Leaves',
}))
const versions = computed(() => {
  const sets = props.report ? [reports[props.report]] : snapshots.map(v => reports[v])
  if (lookup && hasSupplement.value) sets.push(sourceBuilds)
  return [...new Set(sets.flat().map(r => r.mc))].sort(versionOrder)
})
const loaders = ['Fabric', 'Forge', 'NeoForge']
const systems = ['Windows', 'Linux', 'macOS']
const statusList = computed(() => Object.keys(statuses).filter(s => all.value.some(r => r.status === s)))
const showingTests = computed(() => !f.status || isTested(f.status))
const scope = computed(() => reportGroups[f.release].filter(group => all.value.some(r => r.group === group)))
const order = Object.keys(scenarios)

const rows = computed(() => all.value.filter(row => matches(row, f) &&
  (!props.report || f.status || isTested(row.status)))
  .sort((a, b) => versionOrder(a.mc, b.mc) || (a.loader || '').localeCompare(b.loader || '') ||
    order.indexOf(a.mode) - order.indexOf(b.mode)))
const compared = computed(() => comparisons.filter(pair => matches(pair.after, f)))
const available = computed(() => props.compare ? compared.value : rows.value)
const paged = computed(() => available.value.slice((page.value - 1) * size, page.value * size))
const totalPages = computed(() => Math.ceil(available.value.length / size))

const totals = computed(() => scope.value.map(group => {
  const subset = all.value.filter(r => r.group === group && isTested(r.status))
  return { group, count: subset.length, ...counts(subset) }
}))
const testedTotal = computed(() => totals.value.reduce((n, r) => n + r.count, 0))
const passedTotal = computed(() => totals.value.reduce((n, r) => n + r.pass, 0))
const failedTotal = computed(() => totals.value.reduce((n, r) => n + r.fail, 0))
const untested = computed(() => counts(all.value))

const picks = computed(() => rows.value.filter(r => r.mode !== 'K15' && r.status !== 'missing'))
const lookupStatus = computed(() => rows.value.find(r => r.mode !== 'K15' && !isTested(r.status))?.status)
const statusCounts = computed(() => counts(rows.value))
const sampleRow = computed(() => picks.value.find(r => r.loaderVersion) || rows.value[0])
const sourceLookup = computed(() => picks.value.some(r => r.sourceBuild))
const reportDate = computed(() => props.report === sourceReport ? sourceDate :
  props.report === '2.0.1' ? '2026-12-31 – 2027-01-01' : '2026-12-29 – 12-30')
const verdict = computed(() => {
  if (!picks.value.length) return { tone: 'empty', status: 'missing', label: t('暂无实测记录', 'No test records') }
  const failCount = picks.value.filter(r => r.status === 'fail').length
  const passCount = picks.value.filter(r => r.status === 'pass').length
  const holdCount = picks.value.filter(r => r.status === 'hold').length
  if (failCount) return {
    tone: 'fail', status: 'fail',
    label: t(`${failCount} 项未通过`, `${failCount} failed`),
  }
  if (passCount && !holdCount) return {
    tone: 'pass', status: 'pass',
    label: t(`全部通过 (${passCount} 项)`, `All passed (${passCount})`),
  }
  if (holdCount && !passCount) return {
    tone: 'hold', status: 'hold',
    label: t('选版受阻', 'Version blocked'),
  }
  return {
    tone: 'hold', status: 'hold',
    label: t(`${passCount} 项通过 · ${holdCount} 项受阻`, `${passCount} passed · ${holdCount} blocked`),
  }
})
const build = computed(() => f.release === '2.0.0'
  ? compatibility.rows.find(r => !r.system && r.minecraft === f.mc && r.loader === f.loader)
  : reports['2.0.1'].find(r => r.mc === f.mc && r.loader === f.loader && r.files.length && r.group === 'native')?.files[0])

const share = computed(() => {
  const params = new URLSearchParams()
  for (const [k, v] of Object.entries(f)) if (v !== initial[k]) params.set(k, v)
  if (page.value > 1) params.set('page', page.value)
  return params.size ? '?' + params : ''
})

onMounted(() => {
  const p = new URLSearchParams(location.search)
  const read = (key, opts) => { if (p.has(key) && opts.includes(p.get(key))) f[key] = p.get(key) }
  if (lookup) {
    read('release', snapshots)
    read('os', systems)
    read('addon', ['', ...addons.value])
  }
  read('mc', lookup ? versions.value : ['', ...versions.value])
  read('loader', lookup ? loaders : ['', ...loaders])
  read('play', lookup ? Object.keys(modes.value) : props.compare ? ['', 'Paper', 'Leaves'] : ['', ...Object.keys(modes.value)])
  if (props.report) { read('group', ['', ...scope.value]); read('status', ['', ...statusList.value]) }
  const requested = Number(p.get('page'))
  if (Number.isInteger(requested) && requested > 0 && requested <= totalPages.value) page.value = requested
  ready.value = true
})

watch(f, () => { if (ready.value) { page.value = 1; copied.value = false } }, { flush: 'sync' })
watch(share, value => {
  if (ready.value) history.replaceState(history.state, '', location.pathname + value + location.hash)
  copied.value = false
})

async function copy() {
  const address = location.origin + location.pathname + share.value + '#lookup'
  try { await navigator.clipboard.writeText(address); copied.value = true }
  catch { window.prompt(t('复制查询链接', 'Copy query link'), address) }
}

function download(format) {
  const content = exportReport(f.release, rows.value, lang.value, format)
  const type = { csv: 'text/csv', json: 'application/json', md: 'text/markdown' }[format]
  const a = document.createElement('a')
  a.href = URL.createObjectURL(new Blob([content], { type: type + ';charset=utf-8' }))
  a.download = `ChatImage-${f.release}-${lang.value}-${rows.value.length}.${format}`
  a.click()
  setTimeout(() => URL.revokeObjectURL(a.href), 1000)
}

const list = ref()
function turn(n) {
  page.value += n
  list.value.scrollIntoView({ block: 'start' })
}
</script>

<template>
  <section class="test-ui" :class="{ lookup }" :id="lookup ? 'lookup' : 'records'">
    <div v-if="lookup" class="top header-row">
      <div>
        <h2><Search :size="18"/> {{ t('查询我的环境', 'Check my setup') }}</h2>
        <p class="subtitle">{{ t('选择游戏版本、加载器和游玩方式，直接查看对应实测结果。', 'Pick your Minecraft version, loader and setup to see tested results.') }}</p>
      </div>
      <button v-if="ready" class="action-btn" @click="copy">
        <Check v-if="copied" :size="14"/><Link v-else :size="14"/>
        {{ copied ? t('已复制', 'Copied') : t('复制查询链接', 'Copy link') }}
      </button>
    </div>

    <template v-if="report">
      <div class="report-hero">
        <div class="top">
          <div>
            <h2 v-if="report === sourceReport">{{ t('2.0.1 发布后的源码实测', 'Source builds after the 2.0.1 release') }}</h2>
            <h2 v-else>{{ t(`ChatImage ${report} 测试结果`, `ChatImage ${report} test results`) }}</h2>
            <p class="subtitle">
              {{ reportDate }} · Windows x64 ·
              {{ t(`已测 ${testedTotal} 项（${passedTotal} 通过${failedTotal ? ` · ${failedTotal} 失败` : ''}）`, `${testedTotal} tested (${passedTotal} passed${failedTotal ? ` · ${failedTotal} failed` : ''})`) }}
              <template v-if="untested.hold"> · {{ t(`${untested.hold} 项受阻`, `${untested.hold} blocked`) }}</template>
              <template v-if="untested.missing"> · {{ t(`${untested.missing} 项未实测`, `${untested.missing} untested`) }}</template>
            </p>
          </div>
          <a v-if="report === '2.0.1' && hasSupplement" class="action-btn" :href="url(sourcePage)">{{ t('1.21.7–1.21.11 源码实测', '1.21.7–1.21.11 source builds') }} →</a>
          <a class="action-btn" :href="url('compatibility.reports.compare')">{{ t('版本对照', 'Compare versions') }} →</a>
        </div>
        <div v-if="untested.hold || untested.missing" class="tabs view-toggle">
          <button :aria-pressed="showingTests" @click="f.status = ''">{{ t(`已测结果 (${testedTotal})`, `Tested (${testedTotal})`) }}</button>
          <button v-if="untested.hold" :aria-pressed="f.status === 'hold'" @click="f.group = ''; f.status = 'hold'">{{ t(`选版受阻 (${untested.hold})`, `Blocked (${untested.hold})`) }}</button>
          <button v-if="untested.missing" :aria-pressed="f.status === 'missing'" @click="f.group = ''; f.status = 'missing'">{{ t(`未实测 (${untested.missing})`, `Untested (${untested.missing})`) }}</button>
        </div>
        <div v-if="showingTests" class="totals">
          <button v-for="g of totals" :key="g.group" :aria-pressed="f.group === g.group" @click="f.group = f.group === g.group ? '' : g.group">
            <span class="group-label">{{ t(...groups[g.group]) }}</span>
            <strong>{{ g.count }}</strong>
            <small class="group-stat">
              <span class="ok">{{ t('通过', 'Passed') }} {{ g.pass }}</span>
              <span v-if="g.fail" class="bad"> · {{ t('失败', 'Failed') }} {{ g.fail }}</span>
            </small>
          </button>
        </div>
      </div>
    </template>

    <div v-if="ready" :class="['filters', { 'report-filters': report }]">
      <label v-if="lookup">ChatImage
        <select v-model="f.release" class="ui-select">
          <option v-for="v in [...snapshots].reverse()" :key="v" :value="v">{{ v }}</option>
        </select>
      </label>
      <label>Minecraft
        <select v-model="f.mc" class="ui-select">
          <option v-if="!lookup" value="">{{ t('全部版本', 'All versions') }}</option>
          <option v-for="v in versions" :key="v">{{ v }}</option>
        </select>
      </label>
      <label>{{ t('客户端加载器', 'Client loader') }}
        <select v-model="f.loader" class="ui-select">
          <option v-if="!lookup" value="">{{ t('全部加载器', 'All loaders') }}</option>
          <option v-for="l in loaders" :key="l">{{ l }}</option>
        </select>
      </label>
      <label>{{ t('游玩方式', 'Environment') }}
        <select v-model="f.play" class="ui-select">
          <option v-if="!lookup" value="">{{ t('全部方式', 'All setups') }}</option>
          <option v-for="[key, name] of Object.entries(modes).filter(([k]) => !compare || ['Paper', 'Leaves'].includes(k))" :key="key" :value="key">{{ name }}</option>
        </select>
      </label>
      <template v-if="lookup">
        <label>{{ t('操作系统', 'System') }}
          <select v-model="f.os" class="ui-select">
            <option v-for="s in systems" :key="s">{{ s }}</option>
          </select>
        </label>
        <label class="addon">{{ t('共装项目与混合服', 'Add-ons & hybrid servers') }}
          <select v-model="f.addon" class="ui-select">
            <option value="">{{ t('无', 'None') }}</option>
            <option v-for="id in addons" :key="id" :value="id">{{ addonName(id) }}</option>
          </select>
        </label>
      </template>
      <template v-if="report">
        <label>{{ t('分组', 'Group') }}
          <select v-model="f.group" class="ui-select">
            <option value="">{{ t('全部分组', 'All groups') }}</option>
            <option v-for="g of scope" :key="g" :value="g">{{ t(...groups[g]) }}</option>
          </select>
        </label>
        <label>{{ t('结果', 'Result') }}
          <select v-model="f.status" class="ui-select">
            <option value="">{{ t('全部已测', 'All tested') }}</option>
            <option v-for="s of statusList" :key="s" :value="s">{{ t(...statuses[s]) }}</option>
          </select>
        </label>
      </template>
      <button v-if="!lookup" class="reset-btn" @click="Object.assign(f, initial); page = 1">{{ t('重置筛选', 'Reset') }}</button>
    </div>

    <template v-if="lookup">
      <div :class="['verdict', 'verdict-' + verdict.tone]" aria-live="polite">
        <div class="verdict-head">
          <div class="verdict-env">
            <strong>Minecraft {{ f.mc }}</strong>
            <span class="tag-pill" :data-tag="f.loader"><TagIcon :tag="f.loader" :size="13"/>{{ !sourceLookup && sampleRow?.loaderVersion ? `${f.loader} ${sampleRow.loaderVersion}` : f.loader }}</span>
            <span class="tag-pill" :data-tag="f.os"><TagIcon :tag="f.os" :size="13"/>{{ f.os }}</span>
            <span class="env-chip">{{ modes[f.play] }}</span>
            <span v-if="sampleRow?.java" class="env-chip">Java {{ sampleRow.java }}</span>
          </div>
          <span :class="['verdict-pill', verdict.tone]">{{ verdict.label }}</span>
        </div>
        <p v-if="!picks.length" class="verdict-note">
          {{ t('当前环境组合暂无游戏内实测记录。', 'No in-game test record is available for this combination.') }}
          <template v-if="f.os === 'macOS'"> {{ t('macOS 暂不支持剪贴板贴图，请使用文件拖放。', 'Use drag and drop instead of clipboard paste on macOS.') }}</template>
          <template v-if="build"> {{ build.status === 'pending' ? t('对应构建声明兼容', 'Declared compatible build') : t('已有对应构建', 'Build available') }}：<code>{{ build.jar }}</code></template>
        </p>
        <p v-else-if="sourceLookup" class="verdict-note">
          {{ t('下方为 2.0.1 发布后的源码构建。', 'These source builds were tested after 2.0.1 shipped.') }}
          <a :href="url(sourcePage) + '#builds'">{{ t('查看补传文件和复测结果', 'View release files and checks') }} →</a>
        </p>
        <p v-else-if="rows.some(r => r.mode === 'K15')" class="verdict-note">
          {{ t('下方包含插件服基础启动项与双端互通结果，点击任一行可核对测试文件与 SHA-256。', 'Includes plugin startup and two-client transfer results. Expand any item to verify JAR files and SHA-256.') }}
        </p>
        <p v-else class="verdict-note">
          {{ t(`基于 ChatImage ${f.release}（Windows x64）实测结论，点击任一行可核对测试文件与 SHA-256。`, `Verified with ChatImage ${f.release} on Windows x64. Expand any item for tested JARs and SHA-256.`) }}
        </p>
      </div>

      <div v-if="f.addon" class="advice warn" aria-live="polite">
        <strong>{{ addonName(f.addon) }}</strong> · {{ coinstall(f, t) }}
        <a :href="addonUrl">{{ t('查看详情', 'Details') }} →</a>
      </div>
    </template>

    <div ref="list" class="list-top">
      <div class="top">
        <span class="record-count" aria-live="polite">
          {{ lookup ? t(`测试项目 · ${available.length} 项`, `Tested items · ${available.length}`) : t(`共 ${available.length} 条记录`, `${available.length} records`) }}
        </span>
        <div v-if="report && ready && rows.length" class="exports">
          <Download :size="14"/><span>{{ t('导出', 'Export') }}</span>
          <button v-for="format in ['csv', 'json', 'md']" :key="format" class="link" @click="download(format)">{{ format.toUpperCase() }}</button>
        </div>
      </div>
      <div v-if="!compare && rows.length && !lookup" class="legend">
        <span v-for="s in statusList.filter(s => statusCounts[s])" :key="s"><ResultBadge :status="s"/> <b>{{ statusCounts[s] }}</b></span>
      </div>
    </div>

    <div v-if="paged.length" class="records">
      <template v-if="compare">
        <div class="comparison comparison-head" aria-hidden="true">
          <span>{{ t('环境组合', 'Setup') }}</span>
          <span>ChatImage 2.0.0</span>
          <span>ChatImage 2.0.1</span>
        </div>
        <div v-for="{ before, after } in paged" :key="after.id" class="comparison">
          <div class="compare-env">
            <strong>{{ after.mc }}</strong>
            <span class="tag-pill" :data-tag="after.loader"><TagIcon :tag="after.loader" :size="12"/>{{ after.loader }}</span>
            <span class="env-chip">{{ after.play }}</span>
          </div>
          <div v-for="(r, i) in [before, after]" :key="i" class="compare-cell">
            <span class="compare-ver">{{ snapshots[i] }}</span>
            <ResultBadge :status="r?.status"/>
            <small>{{ r ? `${r.loaderVersion} / ${[r.build, r.channel].filter(Boolean).join(' ')}` : '—' }}</small>
          </div>
        </div>
      </template>
      <TaskDetails v-else v-for="r of paged" :key="f.release + r.id" :row="r" :show-environment="!lookup || r.sourceBuild"/>
    </div>
    <p v-else-if="!lookup" class="empty-state">{{ t('没有匹配的记录，请调整筛选条件。', 'No matching records. Try adjusting the filters.') }}</p>

    <div v-if="totalPages > 1 && ready" class="pager">
      <button :disabled="page === 1" @click="turn(-1)">{{ t('上一页', 'Previous') }}</button>
      <span>{{ page }} / {{ totalPages }}</span>
      <button :disabled="page === totalPages" @click="turn(1)">{{ t('下一页', 'Next') }}</button>
    </div>

    <div v-if="lookup" class="top foot">
      <a :href="url('start.install')">{{ t('安装与依赖', 'Installation') }}</a>
      <a :href="url('compatibility.issues')">{{ t('已知限制与排查', 'Known limitations') }}</a>
      <a v-if="sourceLookup" :href="url(sourcePage) + '?mc=' + f.mc + '&loader=' + f.loader + '&play=' + f.play">
        {{ t('查看源码实测报告', 'View source build results') }} <ArrowRight :size="14"/>
      </a>
      <a v-else :href="url('compatibility.reports.v' + f.release.replaceAll('.', '')) + '?mc=' + f.mc + '&loader=' + f.loader + '&play=' + f.play + (lookupStatus ? '&status=' + lookupStatus : '')">
        {{ t(`查看 ${f.release} 完整测试结果`, `View all ${f.release} results`) }} <ArrowRight :size="14"/>
      </a>
    </div>
    <noscript>{{ t('启用 JavaScript 可筛选、翻页和导出记录。', 'Enable JavaScript to filter, page through and export records.') }}</noscript>
  </section>
</template>
