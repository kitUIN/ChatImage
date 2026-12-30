<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { Check, Code2, Copy, Download, FileCode2, RotateCcw, Search, SlidersHorizontal, X } from '@lucide/vue'
import { createConfig, validValue } from './model.mjs'
import { IN_GAME_KEYS, useConfigState } from './configState.mjs'

const props = defineProps({ lang: String, version: String, data: Object })
const t = (zh, en) => props.lang === 'zh' ? zh : en

const ready = ref(false)
const showJson = ref(false)
const copied = ref(false)
const scope = ref('all') // 'all' | 'gui' | 'json' | 'modified'
const query = ref('')
let copyTimer

const { values, modifiedKeys, setJsonField, resetField, resetAll } = useConfigState(
  () => props.version,
  () => props.data,
)

const modifiedSet = computed(() => new Set(modifiedKeys.value))
const allFields = computed(() => props.data?.fields ?? [])
const guiCount = computed(() => allFields.value.filter(f => IN_GAME_KEYS.has(f.key)).length)
const jsonOnlyCount = computed(() => allFields.value.length - guiCount.value)
const invalidFields = computed(() => allFields.value.filter(f => !validValue(f, values.value[f.key])))
const json = computed(() => createConfig(props.data, values.value))

function matchesField(field) {
  if (scope.value === 'gui' && !IN_GAME_KEYS.has(field.key)) return false
  if (scope.value === 'json' && IN_GAME_KEYS.has(field.key)) return false
  if (scope.value === 'modified' && !modifiedSet.value.has(field.key)) return false
  const q = query.value.trim().toLowerCase()
  if (!q) return true
  return (
    field.key.toLowerCase().includes(q) ||
    field.title[props.lang].toLowerCase().includes(q) ||
    field.description[props.lang].toLowerCase().includes(q)
  )
}

const groups = computed(() =>
  (props.data?.groups ?? []).map(group => {
    const fields = allFields.value.filter(field => field.group === group.id)
    const visibleFields = fields.filter(matchesField)
    return { ...group, fields, visibleCount: visibleFields.length }
  }),
)

const visibleTotal = computed(() => groups.value.reduce((sum, g) => sum + g.visibleCount, 0))

function formatType(field) {
  if (field.type === 'boolean') return t('布尔值', 'Boolean')
  if (field.type === 'string') return t('路径字符串', 'Path string')
  const type = field.type === 'number' ? t('数值', 'Number') : t('整数', 'Integer')
  const unit = field.unit[props.lang]
  if (field.min <= -2147483648 && field.max >= 2147483647) return `${type} · ${unit}`
  if (field.max >= 2147483647) return `${type} · ≥ ${field.min} ${unit}`
  return `${type} · ${field.min} – ${field.max} ${unit}`
}

function shortUnit(field) {
  if (!field.unit) return ''
  const raw = field.unit[props.lang]
  if (raw === '界面像素' || raw === 'GUI px') return 'px'
  return raw
}

function onInput(field, raw) {
  if (field.type === 'string') return setJsonField(field.key, raw)
  if (raw === '') return setJsonField(field.key, '')
  const num = Number(raw)
  setJsonField(field.key, Number.isNaN(num) ? raw : num)
}

function download() {
  if (!json.value) return
  const a = document.createElement('a')
  a.href = URL.createObjectURL(new Blob([json.value], { type: 'application/json' }))
  a.download = props.data.filename
  a.click()
  setTimeout(() => URL.revokeObjectURL(a.href), 1000)
}

async function copyJson() {
  if (!json.value) return
  try {
    await navigator.clipboard.writeText(json.value)
    copied.value = true
    clearTimeout(copyTimer)
    copyTimer = setTimeout(() => { copied.value = false }, 2200)
  } catch {
    showJson.value = true
  }
}

function clearFilters() {
  scope.value = 'all'
  query.value = ''
}

function jumpGroup(groupId) {
  clearFilters()
  const el = document.getElementById('group-' + groupId)
  el?.scrollIntoView({ behavior: 'smooth', block: 'start' })
}

function ensureHashVisible() {
  const hash = window.location.hash.slice(1)
  if (!hash) return
  if (allFields.value.some(f => f.key === hash)) clearFilters()
}

watch(() => props.version, () => {
  clearFilters()
  copied.value = false
})

onMounted(() => {
  ready.value = true
  ensureHashVisible()
  window.addEventListener('hashchange', ensureHashVisible)
})

onBeforeUnmount(() => {
  clearTimeout(copyTimer)
  window.removeEventListener('hashchange', ensureHashVisible)
})
</script>

<template>
  <section id="generator" class="config">
    <div class="config-head">
      <h2>{{ t('客户端字段与配置生成器', 'Client fields and configuration generator') }}</h2>
      <div v-if="allFields.length" class="summary-pills">
        <span class="pill">ChatImage {{ data.version }}</span>
        <span class="pill">{{ allFields.length }} {{ t('项字段', 'fields') }}</span>
        <span class="pill pill-gui"><SlidersHorizontal :size="12"/>{{ guiCount }} {{ t('项游戏内可调', 'in-game UI') }}</span>
        <span class="pill pill-json"><FileCode2 :size="12"/>{{ jsonOnlyCount }} {{ t('项仅 JSON', 'JSON only') }}</span>
      </div>
    </div>

    <template v-if="allFields.length">
      <p class="intro">
        {{ t('上方设置模拟器与此处表单双向实时同步。修改后可直接复制或下载 JSON；合并进现有文件时请先备份并保留', 'Changes sync live between the settings simulator above and the fields below. Copy or download the JSON when ready; back up your existing file and keep unlisted keys such as') }}
        <code>serverCache</code>{{ t(' 等未列出字段，保存后执行 ', ' when merging, then run ') }}<code>/chatimage reload</code>{{ t('（Forge 1.16.5 请重启客户端）。', ' (restart the client on Forge 1.16.5).') }}
      </p>
      <p v-if="!ready" class="noscript-tip">
        {{ t('启用 JavaScript 可在线编辑、筛选并导出配置。也可直接参照下方默认值与示例手动填写。', 'Enable JavaScript to edit, filter, and export. All defaults and examples are listed below for manual editing.') }}
      </p>

      <div v-if="ready" class="workbench-bar">
        <div class="actions">
          <button type="button" class="primary" :disabled="!json" @click="download">
            <Download :size="15"/>{{ t('下载', 'Download') }} {{ data.filename }}
          </button>
          <button type="button" class="secondary" :disabled="!json" @click="copyJson">
            <Check v-if="copied" :size="15"/><Copy v-else :size="15"/>
            {{ copied ? t('已复制 JSON', 'Copied JSON') : t('复制 JSON', 'Copy JSON') }}
          </button>
          <button type="button" class="secondary" :aria-expanded="showJson" :disabled="!json" @click="showJson = !showJson">
            <Code2 :size="15"/>{{ showJson ? t('收起 JSON', 'Hide JSON') : t('查看 JSON', 'Preview JSON') }}
          </button>
          <button type="button" class="secondary reset-btn" :disabled="!modifiedKeys.length && !invalidFields.length" @click="resetAll">
            <RotateCcw :size="15"/>{{ t('恢复默认值', 'Reset defaults') }}
            <span v-if="modifiedKeys.length" class="count-dot">{{ modifiedKeys.length }}</span>
          </button>
        </div>

        <p v-if="invalidFields.length" class="invalid-banner" role="status">
          {{ t('请先修正标红字段再导出：', 'Fix highlighted fields before exporting: ') }}
          <template v-for="(field, idx) in invalidFields" :key="field.key">
            <template v-if="idx">、</template>
            <a :href="'#' + field.key" @click="clearFilters"><code>{{ field.key }}</code></a>
          </template>
        </p>

        <div v-if="showJson && json" class="json-drawer">
          <div class="json-drawer-head">
            <span><code>{{ data.filename }}</code> · {{ modifiedKeys.length ? t(`已修改 ${modifiedKeys.length} 项`, `${modifiedKeys.length} modified`) : t('默认配置', 'Default values') }}</span>
            <span>{{ t('点击文本框全选', 'Click to select all') }}</span>
          </div>
          <textarea readonly :aria-label="data.filename" rows="12" :value="json" @focus="$event.target.select()"></textarea>
        </div>

        <div class="filter-bar">
          <div class="search-box">
            <Search :size="15" class="search-icon"/>
            <input type="search" v-model="query" :placeholder="t('搜索字段名、标题或说明…', 'Filter by key, title, or description…')"
              :aria-label="t('筛选配置字段', 'Filter configuration fields')">
            <button v-if="query" type="button" class="clear-search" :aria-label="t('清空搜索', 'Clear filter')" @click="query = ''">
              <X :size="14"/>
            </button>
          </div>
          <div class="scope-tabs" role="group" :aria-label="t('按配置方式筛选', 'Filter by source')">
            <button type="button" :class="{ active: scope === 'all' }" @click="scope = 'all'">
              {{ t('全部', 'All') }} <small>{{ allFields.length }}</small>
            </button>
            <button type="button" :class="{ active: scope === 'gui' }" @click="scope = 'gui'">
              {{ t('游戏内可调', 'In-game UI') }} <small>{{ guiCount }}</small>
            </button>
            <button type="button" :class="{ active: scope === 'json' }" @click="scope = 'json'">
              {{ t('仅 JSON', 'JSON only') }} <small>{{ jsonOnlyCount }}</small>
            </button>
            <button type="button" :class="{ active: scope === 'modified' }" @click="scope = 'modified'">
              {{ t('已修改', 'Modified') }} <small>{{ modifiedKeys.length }}</small>
            </button>
          </div>
        </div>

        <div class="group-jumps" :aria-label="t('分组跳转', 'Jump to group')">
          <span class="jump-label">{{ t('分组：', 'Groups:') }}</span>
          <button v-for="group in groups" :key="group.id" type="button" class="jump-pill" @click="jumpGroup(group.id)">
            {{ group.title[lang] }} <small>{{ group.fields.length }}</small>
          </button>
        </div>
      </div>

      <div v-if="ready && visibleTotal === 0" class="empty-filter">
        <p>{{ scope === 'modified' && !query
          ? t('当前全部为默认值。可在上方设置模拟器或下方表单中调整任意项。', 'All fields are currently at their defaults. Change any option in the simulator above or below.')
          : t('没有找到匹配的配置字段。', 'No configuration fields match this filter.') }}</p>
        <button type="button" class="secondary" @click="clearFilters">{{ t('显示全部字段', 'Show all fields') }}</button>
      </div>

      <section v-for="group in groups" :id="'group-' + group.id" :key="group.id"
        v-show="!ready || group.visibleCount > 0" class="group">
        <header class="group-head">
          <div class="group-title-row">
            <h3>{{ group.title[lang] }}</h3>
            <span class="group-count">{{ ready && (query || scope !== 'all') ? `${group.visibleCount} / ${group.fields.length}` : group.fields.length }}</span>
          </div>
          <p>{{ group.effect[lang] }}</p>
        </header>

        <div v-for="field in group.fields" :id="field.key" :key="field.key"
          v-show="!ready || matchesField(field)"
          class="field" :class="{ modified: ready && modifiedSet.has(field.key), invalid: ready && !validValue(field, values[field.key]) }">
          <div class="description">
            <div class="field-head">
              <label :for="'edit-' + field.key">
                <code>{{ field.key }}</code>
                <strong>{{ field.title[lang] }}</strong>
              </label>
              <span v-if="IN_GAME_KEYS.has(field.key)" class="source-badge gui">
                <SlidersHorizontal :size="11"/>{{ t('游戏内可调', 'In-game UI') }}
              </span>
              <span v-else class="source-badge json-only">
                <FileCode2 :size="11"/>{{ t('仅 JSON', 'JSON only') }}
              </span>
              <template v-if="ready && modifiedSet.has(field.key)">
                <span class="source-badge changed">{{ t('已修改', 'Modified') }}</span>
                <button type="button" class="revert-one" :title="t('恢复此项默认值', 'Reset this field')"
                  :aria-label="t('恢复默认值：', 'Reset default: ') + field.key" @click="resetField(field.key)">
                  <RotateCcw :size="12"/>
                </button>
              </template>
            </div>
            <p>{{ field.description[lang] }}</p>
            <div class="meta-row">
              <span :id="'range-' + field.key" class="meta-chip">{{ formatType(field) }}</span>
              <span class="meta-chip">{{ t('默认值', 'Default') }} <code>{{ JSON.stringify(field.default) }}</code></span>
              <span class="meta-chip">{{ t('示例', 'Example') }} <code>{{ JSON.stringify(field.example) }}</code></span>
            </div>
          </div>

          <div v-if="ready" class="value">
            <label v-if="field.type === 'boolean'" class="bool-switch" :class="{ on: values[field.key] }">
              <input :id="'edit-' + field.key" type="checkbox" :checked="values[field.key]"
                @change="setJsonField(field.key, $event.target.checked)">
              <span class="switch-track" aria-hidden="true"><span class="switch-thumb"></span></span>
              <code class="switch-text">{{ values[field.key] ? 'true' : 'false' }}</code>
            </label>
            <div v-else-if="field.type === 'string'" class="input-wrap">
              <input :id="'edit-' + field.key" type="text" class="mono-input" :value="values[field.key]"
                @input="onInput(field, $event.target.value)"
                :aria-invalid="!validValue(field, values[field.key])" :aria-describedby="'range-' + field.key"
                autocomplete="off" spellcheck="false" required>
            </div>
            <div v-else class="input-wrap has-unit">
              <input :id="'edit-' + field.key" type="number" :value="values[field.key]"
                @input="onInput(field, $event.target.value)"
                :min="field.min" :max="field.max" :step="field.type === 'number' ? 'any' : undefined"
                :aria-invalid="!validValue(field, values[field.key])" :aria-describedby="'range-' + field.key"
                autocomplete="off" spellcheck="false" required>
              <span v-if="shortUnit(field)" class="unit-tag">{{ shortUnit(field) }}</span>
            </div>
            <span v-if="!validValue(field, values[field.key])" class="error-msg" role="alert">
              {{ field.type === 'string' ? t('请填写有效的目录。', 'Enter a valid directory.')
                : field.type === 'number' ? t('请填写范围内的数值。', 'Use a number in range.')
                : t('请填写范围内的整数。', 'Use an integer in range.') }}
            </span>
          </div>
        </div>
      </section>
    </template>

    <template v-else>
      <p class="intro">{{ t('此版本暂无字段定义。', 'This version has no field definitions.') }}
        <a href="#manual">{{ t('手动修改配置', 'Edit the configuration by hand') }}</a>
      </p>
      <div class="actions">
        <button type="button" class="primary" disabled>{{ t('下载 JSON', 'Download JSON') }}</button>
      </div>
    </template>
  </section>
</template>

<style scoped>
.config, .group, .field { scroll-margin-top: 96px; }
.config { margin: 36px 0 12px; overflow-wrap: anywhere; }
.config-head {
  padding-top: 24px;
  border-top: 1px solid var(--line);
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.config h2 {
  font-size: 21px;
  line-height: 1.4;
  font-weight: 700;
  letter-spacing: -0.015em;
  color: var(--ink-1);
  margin: 0;
}
.summary-pills {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}
.pill {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 3px 10px;
  border-radius: 999px;
  background: var(--surface);
  border: 1px solid var(--line);
  color: var(--muted);
  font-size: 12px;
  font-weight: 580;
}
.pill-gui {
  background: var(--brand-softer);
  border-color: rgba(8, 118, 82, 0.25);
  color: var(--brand);
}
.pill-json {
  background: var(--surface-subtle);
  color: var(--ink-2);
}
.intro, .noscript-tip {
  margin: 10px 0 14px;
  line-height: 1.72;
  color: var(--ink-2);
  font-size: 14.5px;
}
.intro code {
  font-family: var(--vp-font-family-mono);
  font-size: 0.88em;
  color: var(--vp-code-color);
  background: var(--vp-code-bg);
  border: 1px solid var(--line);
  border-radius: 5px;
  padding: 1px 6px;
}
.config a {
  color: var(--brand);
  text-decoration: underline;
  text-decoration-color: rgba(8, 118, 82, 0.35);
  text-underline-offset: 3px;
}

.workbench-bar {
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding: 14px 16px;
  margin-bottom: 18px;
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-xs);
}
.actions {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  align-items: center;
}
.config button {
  display: inline-flex;
  gap: 7px;
  align-items: center;
  justify-content: center;
  min-height: 36px;
  padding: 7px 14px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--line-strong);
  background: var(--surface);
  color: var(--ink-1);
  cursor: pointer;
  font: inherit;
  font-weight: 600;
  font-size: 13.5px;
  transition: background 0.15s var(--ease), border-color 0.15s var(--ease), color 0.15s var(--ease), box-shadow 0.15s var(--ease);
}
.config button.primary {
  background: var(--brand-solid);
  border-color: var(--brand-solid);
  color: #fff;
}
.config button.primary:hover:not(:disabled) {
  background: var(--brand-solid-hover);
  border-color: var(--brand-solid-hover);
  box-shadow: var(--shadow-xs);
}
.config button.secondary:hover:not(:disabled) {
  background: var(--surface-subtle);
  border-color: var(--brand);
  color: var(--brand);
}
.config button[aria-expanded="true"] {
  background: var(--brand-soft);
  border-color: var(--brand);
  color: var(--brand);
}
.config button:disabled {
  background: var(--surface-subtle);
  border-color: var(--line);
  color: var(--muted);
  cursor: not-allowed;
  opacity: 0.72;
}
.reset-btn { margin-left: auto; }
.count-dot {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 19px;
  height: 19px;
  padding: 0 5px;
  border-radius: 999px;
  background: var(--brand-soft);
  color: var(--brand);
  font-size: 11.5px;
  font-weight: 700;
}

.invalid-banner {
  margin: 0;
  padding: 9px 12px;
  border-radius: var(--radius-sm);
  background: var(--danger-bg);
  border: 1px solid var(--danger-border);
  color: var(--danger-ink);
  font-size: 13px;
  font-weight: 560;
}
.invalid-banner code {
  font-family: var(--vp-font-family-mono);
  font-size: 12.5px;
}

.json-drawer {
  border: 1px solid var(--line);
  border-radius: var(--radius-md);
  background: var(--canvas);
  overflow: hidden;
}
.json-drawer-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  background: var(--surface-subtle);
  border-bottom: 1px solid var(--line);
  font-size: 12px;
  color: var(--muted);
}
.json-drawer-head code {
  font-family: var(--vp-font-family-mono);
  color: var(--ink-1);
  font-weight: 600;
}
.json-drawer textarea {
  display: block;
  width: 100%;
  border: 0;
  padding: 12px 14px;
  background: transparent;
  color: var(--ink-1);
  font-family: var(--vp-font-family-mono);
  font-size: 12.5px;
  line-height: 1.6;
  resize: vertical;
}
.json-drawer textarea:focus { outline: none; }

.filter-bar {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
  padding-top: 12px;
  border-top: 1px solid var(--line);
}
.search-box {
  position: relative;
  flex: 1 1 220px;
  min-width: 180px;
}
.search-icon {
  position: absolute;
  left: 10px;
  top: 50%;
  transform: translateY(-50%);
  color: var(--muted);
  pointer-events: none;
}
.search-box input {
  width: 100%;
  min-height: 36px;
  padding: 6px 32px 6px 33px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--line-strong);
  background: var(--canvas);
  color: var(--ink-1);
  font: inherit;
  font-size: 13.5px;
  transition: border-color 0.14s var(--ease), box-shadow 0.14s var(--ease), background 0.14s var(--ease);
}
.search-box input:focus {
  background: var(--surface);
  border-color: var(--brand);
  box-shadow: 0 0 0 3px var(--brand-ring);
  outline: none !important;
}
.clear-search {
  position: absolute;
  right: 5px;
  top: 50%;
  transform: translateY(-50%);
  min-height: 24px !important;
  padding: 2px 5px !important;
  border: 0 !important;
  background: transparent !important;
  color: var(--muted) !important;
}
.clear-search:hover { color: var(--ink-1) !important; }

.scope-tabs {
  display: inline-flex;
  gap: 4px;
  flex-wrap: wrap;
  padding: 3px;
  background: var(--canvas);
  border: 1px solid var(--line);
  border-radius: var(--radius-md);
}
.scope-tabs button {
  min-height: 28px;
  padding: 3px 10px;
  border-radius: 6px;
  border: 1px solid transparent;
  background: transparent;
  color: var(--ink-2);
  font-size: 12.5px;
  font-weight: 560;
}
.scope-tabs button small {
  font-size: 11.5px;
  color: var(--muted);
  font-variant-numeric: tabular-nums;
}
.scope-tabs button:hover:not(.active) {
  background: var(--surface-subtle);
  color: var(--ink-1);
}
.scope-tabs button.active {
  background: var(--surface);
  border-color: var(--line);
  color: var(--brand);
  box-shadow: var(--shadow-xs);
  font-weight: 640;
}
.scope-tabs button.active small { color: var(--brand); }

.group-jumps {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
}
.jump-label {
  font-size: 12px;
  font-weight: 620;
  color: var(--muted);
}
.jump-pill {
  min-height: 26px !important;
  padding: 2px 10px !important;
  border-radius: 999px !important;
  border: 1px solid var(--line) !important;
  background: var(--surface-subtle) !important;
  color: var(--ink-2) !important;
  font-size: 12px !important;
  font-weight: 560 !important;
}
.jump-pill small { color: var(--muted); font-variant-numeric: tabular-nums; }
.jump-pill:hover {
  border-color: rgba(8, 118, 82, 0.35) !important;
  background: var(--brand-soft) !important;
  color: var(--brand) !important;
}

.empty-filter {
  padding: 24px 20px;
  text-align: center;
  background: var(--surface);
  border: 1px dashed var(--line-strong);
  border-radius: var(--radius-lg);
  color: var(--muted);
  font-size: 14px;
}
.empty-filter p { margin: 0 0 12px; }

.group {
  margin-top: 20px;
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-xs);
  overflow: hidden;
}
.group-head {
  padding: 14px 20px;
  background: var(--surface-subtle);
}
.group-title-row {
  display: flex;
  align-items: center;
  gap: 8px;
}
.group-head h3 {
  font-size: 15.5px;
  line-height: 1.4;
  font-weight: 680;
  color: var(--ink-1);
  margin: 0;
}
.group-count {
  padding: 1px 8px;
  border-radius: 999px;
  background: var(--surface);
  border: 1px solid var(--line);
  color: var(--muted);
  font-size: 11.5px;
  font-weight: 620;
  font-variant-numeric: tabular-nums;
}
.group-head p {
  color: var(--muted);
  font-size: 13px;
  line-height: 1.55;
  margin: 4px 0 0;
}

.field {
  display: grid;
  gap: 12px 20px;
  grid-template-columns: minmax(0, 1fr) 172px;
  align-items: start;
  padding: 15px 20px;
  border-top: 1px solid var(--line);
  border-left: 3px solid transparent;
  font-size: 14px;
  transition: background 0.14s var(--ease), border-color 0.14s var(--ease);
}
.field:hover { background: var(--surface-subtle); }
.field.modified {
  border-left-color: var(--brand);
  background: var(--brand-softer);
}
.field.invalid {
  border-left-color: var(--danger-border);
  background: var(--danger-bg);
}
.field:target {
  box-shadow: inset 0 0 0 2px var(--brand);
}
.field-head {
  display: flex;
  align-items: center;
  gap: 6px 8px;
  flex-wrap: wrap;
}
.field-head label {
  display: inline-flex;
  gap: 6px 8px;
  align-items: center;
  flex-wrap: wrap;
  cursor: pointer;
}
.field-head label code {
  font-family: var(--vp-font-family-mono);
  font-size: 13px;
  color: var(--brand);
  background: var(--brand-soft);
  border: 1px solid var(--line);
  padding: 1px 7px;
  border-radius: 5px;
  font-weight: 620;
}
.field-head label strong {
  color: var(--ink-1);
  font-weight: 640;
  font-size: 14.5px;
}
.source-badge {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 1px 7px;
  border-radius: 999px;
  font-size: 11.5px;
  font-weight: 580;
  line-height: 1.5;
}
.source-badge.gui {
  background: var(--brand-softer);
  border: 1px solid rgba(8, 118, 82, 0.24);
  color: var(--brand);
}
.source-badge.json-only {
  background: var(--surface-subtle);
  border: 1px solid var(--line);
  color: var(--muted);
}
.source-badge.changed {
  background: var(--brand-solid);
  color: #fff;
  border: 1px solid transparent;
}
.revert-one {
  min-height: 22px !important;
  padding: 2px 5px !important;
  border-radius: 5px !important;
  border: 1px solid var(--line) !important;
  background: var(--surface) !important;
  color: var(--muted) !important;
}
.revert-one:hover {
  border-color: var(--brand) !important;
  color: var(--brand) !important;
}
.description > p {
  margin: 6px 0 9px;
  color: var(--ink-2);
  font-size: 13.5px;
  line-height: 1.65;
}
.meta-row {
  display: flex;
  flex-wrap: wrap;
  gap: 6px 12px;
  align-items: center;
}
.meta-chip {
  color: var(--muted);
  font-size: 12px;
  line-height: 1.6;
}
.meta-chip code {
  font-family: var(--vp-font-family-mono);
  font-size: 11.5px;
  color: var(--ink-1);
  background: var(--surface-subtle);
  border: 1px solid var(--line);
  padding: 0.5px 5px;
  border-radius: 4px;
}

.value {
  display: flex;
  flex-direction: column;
  gap: 5px;
  align-items: stretch;
}
.bool-switch {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  min-height: 38px;
  padding: 5px 12px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--line-strong);
  background: var(--surface);
  cursor: pointer;
  user-select: none;
  transition: border-color 0.14s var(--ease), background 0.14s var(--ease);
}
.bool-switch:hover { border-color: var(--brand); }
.bool-switch:has(input:focus-visible) {
  border-color: var(--brand);
  box-shadow: 0 0 0 3px var(--brand-ring);
}
.bool-switch input {
  position: absolute;
  opacity: 0;
  width: 1px;
  height: 1px;
  pointer-events: none;
}
.switch-track {
  position: relative;
  width: 36px;
  height: 20px;
  border-radius: 999px;
  background: var(--line-strong);
  flex-shrink: 0;
  transition: background 0.16s var(--ease);
}
.bool-switch.on .switch-track { background: var(--brand-solid); }
.switch-thumb {
  position: absolute;
  top: 2px;
  left: 2px;
  width: 16px;
  height: 16px;
  border-radius: 50%;
  background: #fff;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.25);
  transition: transform 0.16s var(--ease);
}
.bool-switch.on .switch-thumb { transform: translateX(16px); }
.switch-text {
  font-family: var(--vp-font-family-mono);
  font-size: 13px;
  font-weight: 620;
  color: var(--muted);
}
.bool-switch.on .switch-text { color: var(--brand); }

.input-wrap {
  position: relative;
  display: flex;
  align-items: center;
}
.input-wrap input {
  width: 100%;
  min-width: 0;
  min-height: 38px;
  padding: 7px 10px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--line-strong);
  background: var(--surface);
  color: var(--ink-1);
  font: inherit;
  font-size: 14px;
  font-variant-numeric: tabular-nums;
  transition: border-color 0.14s var(--ease), box-shadow 0.14s var(--ease);
}
.input-wrap.has-unit input { padding-right: 46px; }
.mono-input { font-family: var(--vp-font-family-mono); font-size: 13px !important; }
.input-wrap input:focus {
  border-color: var(--brand);
  box-shadow: 0 0 0 3px var(--brand-ring);
  outline: none !important;
}
.input-wrap input[aria-invalid="true"] {
  border-color: var(--danger-border);
  background: var(--danger-bg);
}
.unit-tag {
  position: absolute;
  right: 9px;
  font-size: 12px;
  font-weight: 600;
  color: var(--muted);
  pointer-events: none;
}
.error-msg {
  color: var(--danger-ink);
  font-size: 12.5px;
  font-weight: 560;
}

@media (max-width: 720px) {
  .reset-btn { margin-left: 0; }
  .workbench-bar { padding: 12px; }
  .group-head { padding: 12px 14px; }
  .field { grid-template-columns: minmax(0, 1fr); gap: 10px; padding: 14px; }
  .input-wrap input { font-size: 16px; }
}
</style>
