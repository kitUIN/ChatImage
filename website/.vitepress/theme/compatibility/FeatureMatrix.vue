<script setup>
import { computed, ref, watch } from 'vue'
import { useDocs } from '../useDocs.mjs'
import { statuses } from '../../../data/test-cases.mjs'
import { latest, versionOrder } from '../../../data/reports.mjs'
import { sourceBuilds, sourcePage } from '../../../data/2.0.1/mc121.mjs'
import TagIcon from '../TagIcon.vue'
import ResultBadge from './ResultBadge.vue'
import TaskDetails from './TaskDetails.vue'

const props = defineProps({ loader: String, server: Boolean })
const { t, url, edition } = useDocs()
const showSource = !!edition.value.pages[sourcePage] && props.loader !== 'Forge'
const mc = ref('')
const loader = ref(props.loader || '')
const panel = ref(props.server ? 2 : 0)
const focus = ref('')

const tables = computed(() => [
  [t('单人基础', 'Single-player'), [
    ['boot', t('启动', 'Start')], ['world', t('进世界', 'World')], ['chat', t('聊天', 'Chat')],
    ['media', t('静图', 'PNG')], ['gif', 'GIF'], ['with-api', t('完整 API', 'Full API')],
  ]],
  [t('单人扩展', 'Features'), [
    ['single-view', t('解析预览', 'Preview')], ['drop', t('拖放', 'Drop')], ['paste-image', t('粘贴', 'Paste')],
    ['attachment', t('附件回读', 'Files')], ['settings', t('设置保存', 'Settings')], ['rejoin', t('切换世界', 'Rejoin')],
  ]],
  [t('模组服', 'Mod server'), [
    ['S01', t('专服启动', 'Start')], ['S02', t('重启', 'Restart')], ['N01', t('联机握手', 'Handshake')],
    ['N05', t('双向传图', 'Transfers')], ['N06', t('离线取图', 'Offline')], ['R01', t('断线重连', 'Reconnect')],
  ]],
  [t('异常恢复', 'Recovery'), [
    ['R02', t('并发发送', 'Parallel')], ['R03', t('编码协商', 'Encoding')], ['R04', t('无服降级', 'Fallback')],
    ['R05', t('服端重启', 'Restart')], ['R06', t('过期处理', 'Expiry')], ['R07', t('磁盘恢复', 'Disk')],
  ]],
])

const columns = computed(() => tables.value[panel.value][1])
const environments = new Map()
for (const row of showSource ? [...latest, ...sourceBuilds] : latest) {
  if (row.group === 'bukkit') continue
  const id = row.id.split('.')[0]
  if (!environments.has(id)) environments.set(id, { ...row, id, tasks: {} })
  const tasks = environments.get(id).tasks
  tasks[row.mode] = row
  if (row.mode !== 'with-api') for (const key of row.checks) tasks[key] = row
}
const all = [...environments.values()].sort((a, b) => versionOrder(a.mc, b.mc))
const items = computed(() => all.filter(r => (!loader.value || r.loader === loader.value) && (!mc.value || r.mc === mc.value)))
const versions = computed(() => [...new Set(all.filter(r => !loader.value || r.loader === loader.value).map(r => r.mc))])
const selected = ref(null)

function select(row, key) {
  const target = row.id + key
  focus.value = target === focus.value ? '' : target
  selected.value = row.tasks[key]
}

watch([mc, panel, loader], () => { focus.value = '' })
watch(loader, () => { if (!versions.value.includes(mc.value)) mc.value = '' })
</script>

<template>
  <section class="test-ui features">
    <div class="top">
      <div>
        <h2>{{ t('功能兼容矩阵', 'Feature matrix') }}</h2>
        <p class="subtitle">
          {{ t('点击任一状态图标可查看测试文件与 SHA-256。', 'Select any status icon to inspect tested JAR files and SHA-256.') }}
          <template v-if="panel === 0">{{ t('前五列为最小安装结果，完整 API 仅适用于 Fabric。', 'The first five columns show minimal installs; Full API applies to Fabric only.') }}</template>
          <a v-if="showSource" :href="url(sourcePage)">{{ t('查看 1.21.7–1.21.11 源码实测', 'View 1.21.7–1.21.11 source build tests') }} →</a>
        </p>
      </div>
      <a class="action-btn" :href="url('compatibility.reports.v201')">2.0.1 {{ t('完整结果', 'Full results') }} ↗</a>
    </div>

    <div class="tabs">
      <button v-for="([name], index) in tables" :key="name" :aria-pressed="index === panel" @click="panel = index">{{ name }}</button>
    </div>

    <div class="filters matrix-filters">
      <label>Minecraft
        <select v-model="mc" class="ui-select">
          <option value="">{{ t('全部版本', 'All versions') }}</option>
          <option v-for="v of versions" :key="v">{{ v }}</option>
        </select>
      </label>
      <label v-if="!props.loader">{{ t('加载器', 'Loader') }}
        <select v-model="loader" class="ui-select">
          <option value="">{{ t('全部加载器', 'All loaders') }}</option>
          <option>Fabric</option>
          <option>Forge</option>
          <option>NeoForge</option>
        </select>
      </label>
      <div class="legend">
        <ResultBadge status="pass"/>
        <ResultBadge status="hold"/>
        <span class="na-legend">— {{ t('未测或不适用', 'Untested or N/A') }}</span>
      </div>
    </div>

    <div class="grid-box">
      <table class="feature-table">
        <thead>
          <tr>
            <th>Minecraft</th>
            <th v-for="[key, label] in columns" :key="key">{{ label }}</th>
          </tr>
        </thead>
        <tbody v-for="row in items" :key="row.id">
          <tr>
            <th scope="row">
              <span class="mc-ver">{{ row.mc }} <small v-if="row.sourceBuild">{{ t('源码构建', 'Source build') }}</small></span>
              <span class="loader-meta"><TagIcon :tag="row.loader" :size="12"/>{{ row.loader }} {{ row.loaderVersion }}</span>
            </th>
            <td v-for="[key, label] in columns" :key="key" :data-feature="label">
              <button
                v-if="row.tasks[key]"
                :aria-label="[row.mc, row.loader, row.sourceBuild && row.loaderVersion, label, t(...statuses[row.tasks[key].status])].filter(Boolean).join(' ')"
                :aria-expanded="focus === row.id + key"
                @click="select(row, key)"
              >
                <ResultBadge :status="row.tasks[key].status" small/>
              </button>
              <span v-else class="na-cell">—</span>
            </td>
          </tr>
          <tr v-if="focus.startsWith(row.id) && selected" class="expanded">
            <td :colspan="columns.length + 1"><TaskDetails :key="focus" :row="selected" expanded/></td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>
</template>

<style scoped>
.matrix-filters {
  align-items: end;
}
.matrix-filters .legend {
  margin: 0 0 0 auto;
  padding-bottom: 6px;
}
.na-legend {
  font-size: 12.5px;
  color: var(--muted);
}
.grid-box {
  max-height: 540px;
  overflow: auto;
  scrollbar-gutter: stable;
  border: 1px solid var(--line);
  border-radius: var(--radius-md);
  background: var(--surface);
  box-shadow: var(--shadow-xs);
}
.feature-table {
  width: 100%;
  border-collapse: separate;
  border-spacing: 0;
  table-layout: fixed;
  text-align: center;
  font-size: 13px;
}
th {
  font-weight: 630;
  padding: 11px 4px;
  color: var(--ink-1);
}
th:first-child {
  text-align: left;
  padding-left: 16px;
  width: 28%;
}
thead th {
  position: sticky;
  top: 0;
  background: var(--surface-subtle);
  border-bottom: 1px solid var(--line-strong);
  z-index: 1;
  font-size: 12.5px;
}
tbody tr:first-child:hover {
  background: var(--surface-subtle);
}
tbody th, td {
  border-top: 1px solid var(--line);
}
tbody:first-of-type tr:first-child > * {
  border-top: none;
}
.mc-ver {
  display: block;
  font-size: 14px;
  font-weight: 680;
  color: var(--ink-1);
  line-height: 1.35;
}
.mc-ver small {
  display: inline-block;
  padding: 1px 5px;
  border-radius: var(--radius-sm);
  color: var(--brand);
  background: var(--brand-soft);
  font-weight: 550;
}
.loader-meta {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
  font-weight: 500;
  color: var(--muted);
  margin-top: 2px;
}
td {
  padding: 4px 2px;
}
td button {
  width: 100%;
  display: grid;
  place-items: center;
  height: 44px;
  border-radius: var(--radius-sm);
  transition: background 0.14s var(--ease);
}
td button:hover, td button[aria-expanded=true] {
  background: var(--brand-soft);
}
.na-cell {
  color: var(--muted);
  opacity: 0.65;
}
.expanded {
  text-align: left;
}
.expanded td {
  padding: 0;
  background: var(--surface-subtle);
}
@media (max-width: 660px) {
  .matrix-filters .legend { margin-left: 0; width: 100% }
  .feature-table, tbody, tr, td, th { display: block }
  thead { display: none }
  tbody tr:first-child {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 6px;
    padding: 10px;
    border-top: 1px solid var(--line);
  }
  tbody th:first-child {
    grid-column: 1 / -1;
    width: auto;
    border: none;
    padding: 2px 2px 4px;
    display: flex;
    flex-wrap: wrap;
    align-items: baseline;
    gap: 8px;
  }
  td[data-feature] {
    border: 1px solid var(--line);
    font-size: 12px;
    background: var(--surface-subtle);
    border-radius: var(--radius-sm);
    padding: 5px 4px;
  }
  td[data-feature]::before {
    content: attr(data-feature);
    display: block;
    color: var(--muted);
    margin-bottom: 4px;
  }
  td button { height: 32px }
}
</style>
