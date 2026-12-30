<script setup>
import { computed, ref, onMounted, onUnmounted, watch, nextTick } from 'vue'
import { Search, X, ArrowUpRight } from '@lucide/vue'
import { search } from '../../catalog/search.mjs'
import TagFilter from './TagFilter.vue'
import TagIcon from './TagIcon.vue'
import { useDocs } from './useDocs.mjs'

const { t, lang, version, theme } = useDocs()
const dialog = ref()
const input = ref()
const query = ref('')
const filters = ref([])
const other = ref(false)
const active = ref(0)
const indexes = new Map()
const documents = ref([])
const state = ref('ready')
let request = 0

async function load() {
  const sequence = ++request
  const versions = other.value
    ? [version.value, ...Object.keys(theme.value.versions).filter(v => v !== version.value)]
    : [version.value]
  state.value = 'loading'
  try {
    const result = await Promise.all(versions.map(async v => {
      const key = lang.value + '/' + v
      if (!indexes.has(key)) {
        const response = await fetch('/search/' + key + '.json')
        if (!response.ok) throw Error('missing index')
        indexes.set(key, await response.json())
      }
      return indexes.get(key)
    }))
    if (sequence !== request) return
    documents.value = result.flat()
    state.value = 'ready'
  } catch {
    if (sequence === request) state.value = 'error'
  }
}

const results = computed(() => {
  const unique = new Map()
  for (const entry of search(documents.value, query.value, filters.value)) {
    const hit = unique.get(entry.id)
    if (!hit) unique.set(entry.id, { ...entry, alternatives: [] })
    else if (entry.version === version.value) unique.set(entry.id, { ...entry, alternatives: [...hit.alternatives, hit] })
    else hit.alternatives.push(entry)
  }
  return [...unique.values()]
})
watch(results, () => { active.value = 0 })
watch(other, () => { if (dialog.value.open) load() })
watch([lang, version], () => {
  dialog.value?.close()
  filters.value = []
  other.value = false
})

function open() {
  dialog.value.showModal()
  input.value.focus()
  input.value.select()
  load()
}
function shortcut(e) {
  if (dialog.value?.open || e.isComposing) return
  if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
    e.preventDefault()
    open()
  }
}
function move(delta) {
  if (!results.value.length) return
  active.value = (active.value + delta + results.value.length) % results.value.length
  nextTick(() => dialog.value.querySelector('.highlight')?.scrollIntoView({ block: 'nearest' }))
}
function choose(event) {
  if (event.isComposing) return
  event.preventDefault()
  dialog.value.querySelector('.highlight > a')?.click()
}
onMounted(() => window.addEventListener('keydown', shortcut))
onUnmounted(() => window.removeEventListener('keydown', shortcut))
</script>

<template>
  <button class="search-trigger" :aria-label="t('搜索文档', 'Search docs')" @click="open">
    <Search :size="17"/><span>{{ t('搜索文档', 'Search') }}</span><kbd>Ctrl K</kbd>
  </button>
  <dialog ref="dialog" :aria-label="t('搜索文档', 'Search docs')" @click.self="dialog.close()" @keydown.esc.stop.prevent="dialog.close()">
    <div class="sheet">
      <div class="query">
        <Search :size="22"/>
        <input ref="input" v-model="query" type="search" :placeholder="t('输入关键词、命令或配置项', 'Find a topic, command or setting')"
          :aria-label="t('搜索关键词', 'Keywords')" @keydown.down.prevent="move(1)" @keydown.up.prevent="move(-1)"
          @keydown.enter="choose">
        <button :aria-label="t('关闭', 'Close')" @click="dialog.close()"><X :size="20"/></button>
      </div>
      <div class="scope">
        <b>{{ t('中文', 'English') }} · ChatImage {{ version }}</b>
        <label v-if="Object.keys(theme.versions).length > 1"><input v-model="other" type="checkbox"> {{ t('查看其他版本', 'Include other versions') }}</label>
      </div>
      <TagFilter v-model="filters" :lang="lang"/>
      <div class="hits">
        <p v-if="state === 'loading'">{{ t('正在加载…', 'Loading…') }}</p>
        <button v-else-if="state === 'error'" @click="load">{{ t('搜索加载失败，点击重试', 'Could not load search. Retry') }}</button>
        <p v-else-if="!results.length">{{ t('没有匹配结果，请更换关键词或清空筛选。', 'No matches. Try another term or clear the filters.') }}</p>
        <template v-else>
          <div v-for="(hit, i) of results" :key="hit.id" class="result" :class="{highlight: active === i}" @pointermove="active = i">
            <a :href="hit.href" @click="dialog.close()">
              <strong>{{ hit.title }}<span v-if="hit.section"> · {{ hit.section }}</span></strong>
              <small class="hit-meta">
                <span class="hit-ver">{{ hit.version }}</span>
                <span v-for="tag in hit.tags" :key="tag" class="hit-tag" :data-tag="tag">
                  <TagIcon :tag="tag" :size="12"/>{{ tag }}
                </span>
              </small>
              <ArrowUpRight :size="16"/>
            </a>
            <div v-if="hit.alternatives.length" class="alternatives">
              <a v-for="alt of hit.alternatives" :key="alt.version" :href="alt.href" @click="dialog.close()">{{ alt.version }}</a>
            </div>
          </div>
        </template>
      </div>
      <div class="keyhints" aria-hidden="true">
        <span><kbd>↑</kbd><kbd>↓</kbd> {{ t('切换', 'Navigate') }}</span>
        <span><kbd>↵</kbd> {{ t('打开', 'Open') }}</span>
        <span><kbd>Esc</kbd> {{ t('关闭', 'Close') }}</span>
      </div>
    </div>
  </dialog>
</template>

<style scoped>
.search-trigger, .query, .scope, .keyhints { display: flex; align-items: center; gap: 8px }
.search-trigger {
  background: var(--surface);
  border: 1px solid var(--line);
  color: var(--muted);
  font-weight: 500;
  font-size: 13.5px;
  padding: 5px 10px;
  border-radius: var(--radius-sm);
  white-space: nowrap;
  box-shadow: var(--shadow-xs);
  transition: border-color 0.15s var(--ease), color 0.15s var(--ease), box-shadow 0.15s var(--ease);
}
.search-trigger:hover {
  border-color: var(--line-strong);
  color: var(--ink-1);
  box-shadow: var(--shadow-sm);
}
kbd {
  background: var(--surface-subtle);
  border: 1px solid var(--line);
  border-radius: 4px;
  padding: 1px 5px;
  color: var(--muted);
  font: 500 11px/16px var(--vp-font-family-base);
}
dialog {
  border: 1px solid var(--line);
  border-radius: 16px;
  padding: 0;
  margin: 8vh auto auto;
  width: min(680px, 94vw);
  max-height: 82dvh;
  background: var(--surface);
  color: var(--ink-1);
  box-shadow: var(--shadow-lg);
}
dialog::backdrop {
  background: rgba(15, 34, 27, 0.42);
  backdrop-filter: blur(4px);
  -webkit-backdrop-filter: blur(4px);
}
.sheet {
  display: flex;
  flex-direction: column;
  max-height: 82dvh;
}
.query {
  gap: 12px;
  padding: 16px 18px;
  border-bottom: 1px solid var(--line);
}
.query > svg { color: var(--brand); flex-shrink: 0 }
.query input {
  flex: 1;
  min-width: 0;
  outline: none !important;
  font-size: 16px;
  color: var(--ink-1);
  background: transparent;
}
.query input::placeholder { color: var(--muted) }
.query button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 30px;
  height: 30px;
  border-radius: var(--radius-sm);
  color: var(--muted);
  transition: background 0.14s var(--ease), color 0.14s var(--ease);
}
.query button:hover { background: var(--surface-subtle); color: var(--ink-1) }
.scope {
  justify-content: space-between;
  font-size: 12.5px;
  color: var(--muted);
  flex-wrap: wrap;
  padding: 12px 18px 0;
}
.scope b { color: var(--ink-1); font-weight: 620 }
.scope label { display: flex; gap: 6px; align-items: center; cursor: pointer; color: var(--ink-2) }
.sheet :deep(.filters) {
  padding: 10px 18px 12px;
  border-bottom: 1px solid var(--line);
}
.hits {
  overflow: auto;
  min-height: 120px;
  overscroll-behavior: contain;
  padding: 10px 12px;
}
.hits > p {
  padding: 24px 12px;
  text-align: center;
  color: var(--muted);
  font-size: 14px;
}
.hits > button {
  display: block;
  margin: 20px auto;
  padding: 7px 14px;
  border-radius: var(--radius-sm);
  background: var(--brand-soft);
  color: var(--brand);
  font-weight: 600;
  font-size: 13.5px;
}
.result {
  position: relative;
  border-radius: var(--radius-md);
  margin-bottom: 3px;
  border: 1px solid transparent;
  transition: background 0.12s var(--ease), border-color 0.12s var(--ease);
}
.result > a {
  position: relative;
  display: block;
  padding: 10px 36px 10px 14px;
  overflow-wrap: anywhere;
}
.result strong {
  display: block;
  font-size: 14.5px;
  font-weight: 620;
  color: var(--ink-1);
}
.result strong span {
  font-weight: 500;
  color: var(--muted);
}
.result > a > svg {
  position: absolute;
  right: 12px;
  top: 50%;
  transform: translateY(-50%);
  color: var(--muted);
  opacity: 0.45;
  transition: opacity 0.12s var(--ease), transform 0.12s var(--ease), color 0.12s var(--ease);
}
.result small.hit-meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 5px;
  margin-top: 5px;
  color: var(--muted);
  font-size: 11.5px;
}
.hit-ver {
  font-weight: 600;
  color: var(--muted);
  margin-right: 2px;
}
.hit-tag {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  padding: 0.5px 6px;
  border-radius: 999px;
  font-size: 11px;
  font-weight: 560;
  color: var(--t-fg, var(--muted));
  background: var(--t-bg, var(--surface-subtle));
  border: 1px solid var(--t-bd, var(--line));
}
.highlight {
  background: var(--brand-soft);
  border-color: rgba(50, 196, 144, 0.28);
}
.highlight strong,
.highlight strong span {
  color: var(--brand);
}
.highlight > a > svg {
  color: var(--brand);
  opacity: 1;
  transform: translate(1px, calc(-50% - 1px));
}
.alternatives {
  display: flex;
  gap: 8px;
  padding: 0 14px 10px;
}
.alternatives a {
  font-size: 12px;
  font-weight: 600;
  color: var(--brand);
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: 999px;
  padding: 1px 9px;
}
.alternatives a:hover { border-color: var(--brand) }
.keyhints {
  padding: 9px 18px;
  border-top: 1px solid var(--line);
  background: var(--canvas);
  font-size: 12px;
  color: var(--muted);
  gap: 16px;
}
.keyhints span { display: inline-flex; align-items: center; gap: 5px }
@media (max-width: 1100px) {
  .search-trigger kbd { display: none }
}
@media (max-width: 740px) {
  .search-trigger span { display: none }
  .search-trigger { background: transparent; border-color: transparent; box-shadow: none; padding: 7px }
  dialog { margin-top: 4vh; border-radius: 14px }
  .query { padding: 12px 14px }
  .scope { padding: 10px 14px 0 }
  .sheet :deep(.filters) { padding: 8px 14px 10px }
  .keyhints { display: none }
}
</style>
