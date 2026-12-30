<script setup>
import { computed, onMounted, ref } from 'vue'
import { ChevronDown, CircleCheck, CirclePause } from '@lucide/vue'
import { useDocs } from '../useDocs.mjs'
import TagIcon from '../TagIcon.vue'

const props = defineProps({ data: { type: Object, required: true } })
const { t, lang, version, url } = useDocs()
const ready = ref(false)
onMounted(() => { ready.value = true })
const initialFilters = { minecraft: '', loader: '', server: '', status: '' }
const filters = ref({ ...initialFilters })
const expanded = ref(null)
const origins = computed(() => ({
  original: t('原始构建', 'Original build'),
  hotfix: t('NeoForge 修复版', 'NeoForge hotfix'),
  workspace: t('Forge 工作区修复版', 'Forge workspace fix'),
}))
const choices = computed(() => [
  ['minecraft', 'Minecraft'], ['loader', t('加载器', 'Loader')], ['server', t('服务端', 'Server')],
].map(([key, label]) => ({
  key, label, values: [...new Set(props.data.rows.map(row => row[key]))],
})).filter(field => field.values.length > 1))
const rows = computed(() => props.data.rows.filter(row =>
  choices.value.every(({ key }) => !filters.value[key] || filters.value[key] === row[key]) &&
  (!filters.value.status || filters.value.status === (row.blocker ? 'blocked' : 'passed'))
))
const passed = computed(() => rows.value.filter(row => !row.blocker).length)
const result = row => row.blocker ? t('阻塞', 'Blocked') : t('通过', 'Passed')
</script>

<template>
  <section id="results" class="k16" aria-labelledby="results-title">
    <h2 id="results-title">{{ t('双客户端测试结果', 'Two-client test results') }}</h2>
    <p v-if="version !== data.version" class="translation-warning">
      {{ t('本页测试使用 ChatImage', 'These tests used ChatImage') }} {{ data.version }}.
      {{ t('当前阅读版本尚未验证。', 'The version you are reading has not been verified.') }}
    </p>
    <div v-if="ready" class="filters" @change="expanded = null">
      <label v-for="field in choices" :key="field.key">{{ field.label }}
        <select class="ui-select" v-model="filters[field.key]">
          <option value="">{{ t('全部', 'All') }}</option>
          <option v-for="value in field.values" :key="value">{{ value }}</option>
        </select>
      </label>
      <label>{{ t('结果', 'Result') }}
        <select class="ui-select" v-model="filters.status">
          <option value="">{{ t('全部', 'All') }}</option>
          <option value="passed">{{ t('通过', 'Passed') }}</option>
          <option value="blocked">{{ t('阻塞', 'Blocked') }}</option>
        </select>
      </label>
      <button type="button" @click="filters = { ...initialFilters }; expanded = null">{{ t('重置', 'Reset') }}</button>
    </div>
    <p class="count" aria-live="polite">
      {{ t(`共 ${rows.length} 组 · ${passed} 通过 · ${rows.length - passed} 阻塞`,
        `${rows.length} combinations · ${passed} passed · ${rows.length - passed} blocked`) }}
    </p>
    <p v-if="!rows.length">{{ t('没有符合条件的记录，请调整筛选条件。', 'No matching records. Try changing the filters.') }}</p>
    <table v-else aria-labelledby="results-title">
      <thead>
        <tr><th>Minecraft</th><th>{{ t('客户端', 'Client') }}</th><th>{{ t('服务端', 'Server') }}</th>
          <th>{{ t('测试日期', 'Test date') }}</th><th>{{ t('结果与详情', 'Result & details') }}</th></tr>
      </thead>
      <tbody v-for="row in rows" :key="row.id">
        <tr class="entry">
          <th scope="row">{{ row.minecraft }}</th>
          <td class="loader"><TagIcon :tag="row.loader" :size="14"/> {{ row.loader }} {{ row.loaderVersion }}</td>
          <td>
            <a v-if="choices.some(field => field.key === 'server')" :href="url('compatibility.servers.' + row.server.toLowerCase())">{{ row.server }} {{ row.build }}</a>
            <template v-else>{{ row.server }} {{ row.build }}</template>
          </td>
          <td>{{ row.date ?? t('未运行', 'Not run') }}</td>
          <td class="result">
            <button v-if="ready && !row.blocker" type="button" :aria-expanded="expanded === row.id"
              :aria-label="t('查看构建详情', 'Build details') + ' ' + row.id"
              @click="expanded = expanded === row.id ? null : row.id">
              <CircleCheck :size="15"/>{{ result(row) }}<ChevronDown :size="14"/>
            </button>
            <span v-else :class="{ blocked: row.blocker }"><component :is="row.blocker ? CirclePause : CircleCheck" :size="15"/>{{ result(row) }}</span>
          </td>
        </tr>
        <tr v-if="row.blocker || expanded === row.id" class="detail">
          <td colspan="5">
            <strong v-if="row.blocker">{{ row.blocker[lang] }}</strong>
            <template v-else>
              <b>{{ row.id }} · {{ origins[row.origin] }} · N01–N05 + R01</b>
              <code>{{ row.jar }}</code>
              <code>SHA-256 {{ row.sha256 }}</code>
            </template>
          </td>
        </tr>
      </tbody>
    </table>
    <details class="bukkit">
      <summary>{{ t('服务端插件文件', 'Server plugin file') }} · SHA-256</summary>
      <code>ChatImage-{{ data.version }}+1.16.5+bukkit.jar</code>
      <code>{{ data.bukkitSha256 }}</code>
    </details>
  </section>
</template>

<style scoped>
.k16 { scroll-margin-top: 86px; margin: 28px 0; font-size: 14px; color: var(--ink-2) }
h2 { color: var(--ink-1); font-size: 21px; line-height: 1.4; font-weight: 680; margin-bottom: 16px }
.filters { display: flex; flex-wrap: wrap; gap: 10px; align-items: end }
label { display: grid; gap: 5px; font-weight: 550; font-size: 13px; flex: 1; min-width: 116px }
select.ui-select { width: 100%; height: 36px; font-size: 13px }
button, summary, a { color: var(--brand); cursor: pointer; font-weight: 560 }
button { font-size: inherit; min-height: 36px; padding: 0 4px }
button:hover, summary:hover, a:hover { text-decoration: underline }
.count { color: var(--muted); font-variant-numeric: tabular-nums; margin: 14px 0 10px }
table {
  width: 100%;
  border-spacing: 0;
  font-variant-numeric: tabular-nums;
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: var(--radius-md);
  overflow: hidden;
  text-align: left;
}
thead, .detail { background: var(--surface-subtle) }
th, td { padding: 8px 12px; text-align: left; line-height: 1.55 }
th { color: var(--ink-1); font-weight: 620 }
thead th { font-size: 13px }
.entry > * { border-top: 1px solid var(--line) }
.loader svg { display: inline-block; vertical-align: -2px; margin-right: 3px }
.result { padding-block: 3px }
.result button, .result span { display: inline-flex; align-items: center; gap: 5px; color: var(--brand); white-space: nowrap }
.result .blocked, .detail strong { color: var(--warn-ink) }
.result button[aria-expanded="true"] svg:last-child { transform: rotate(180deg) }
.detail td { font-size: 13px; padding: 10px 14px }
code { display: block; overflow-wrap: anywhere; margin-top: 5px; font-size: 12px }
.bukkit { margin-top: 18px }
@media (max-width: 1060px) {
  th, td { padding-inline: 8px }
  table { font-size: 13px }
}
@media (max-width: 680px) {
  table, tbody, .detail, .detail td { display: block }
  thead { position: absolute; clip-path: inset(50%); width: 1px; height: 1px; overflow: hidden }
  .entry { display: grid; grid-template-columns: 1fr auto; align-items: center; padding: 6px 12px }
  .entry > * { padding: 2px 0; border: 0 }
  tbody + tbody { border-top: 1px solid var(--line) }
  .entry th { font-size: 15px }
  .entry .result { grid-area: 1 / 2; text-align: right }
  .entry .loader { grid-column: 1 / -1 }
  .entry td:nth-child(4) { text-align: right; color: var(--muted) }
  label { min-width: 40% }
}
</style>
