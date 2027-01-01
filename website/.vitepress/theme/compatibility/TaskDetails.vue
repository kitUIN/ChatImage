<script setup>
import { computed } from 'vue'
import { ChevronRight } from '@lucide/vue'
import { useDocs } from '../useDocs.mjs'
import { scenarioName, explanation, fileScope } from '../../../data/reports.mjs'
import TagIcon from '../TagIcon.vue'
import ResultBadge from './ResultBadge.vue'

const props = defineProps({ row: Object, expanded: Boolean, showEnvironment: Boolean })
const { t, lang, url } = useDocs()
const note = computed(() => explanation(props.row, lang.value))
const server = computed(() => [props.row.play, props.row.build, props.row.channel].filter(Boolean).join(' '))
const metaItems = computed(() => {
  const items = [`Minecraft ${props.row.mc}`]
  if (props.row.loader) items.push(`${props.row.loader} ${props.row.loaderVersion}`)
  if (props.row.build) items.push(server.value)
  if (props.row.java) items.push(`Java ${props.row.java}`)
  items.push('Windows x64')
  if (props.row.date) items.push(props.row.date)
  return items
})
</script>

<template>
  <details class="task" :open="expanded">
    <summary>
      <ChevronRight class="chevron" :size="15" aria-hidden="true"/>
      <div class="title">
        <div v-if="showEnvironment" class="env">
          <strong class="mc">{{ row.mc }}</strong>
          <span v-if="row.loader" class="tag-pill" :data-tag="row.loader">
            <TagIcon :tag="row.loader" :size="12"/>{{ row.loader }} {{ row.loaderVersion }}
          </span>
          <span v-if="row.build" class="env-server">{{ server }}</span>
        </div>
        <span class="scenario">
          {{ scenarioName(row, t) }}
          <small v-if="!showEnvironment && row.build">· {{ server }}</small>
        </span>
      </div>
      <div class="trailing">
        <span v-if="row.date" class="date">{{ row.date }}</span>
        <ResultBadge :status="row.status"/>
      </div>
    </summary>
    <div class="body">
      <div class="meta-chips">
        <span v-for="item in metaItems" :key="item">{{ item }}</span>
      </div>
      <p v-if="note" :class="['note', { warn: row.status !== 'pass' }]">{{ note }}</p>
      <div v-if="row.files.length" class="artifacts">
        <div class="label">{{ t('测试文件', 'Tested artifacts') }}</div>
        <div v-for="f in row.files" :key="f.jar + f.sha" class="artifact-card">
          <span v-if="f.scope">{{ fileScope(f, lang) }}</span>
          <span class="jar">{{ f.jar }}</span>
          <span class="sha">SHA-256 {{ f.sha }}</span>
        </div>
      </div>
      <a v-if="row.status === 'fail' || row.hold" class="issue-link" :href="url('compatibility.issues')">
        {{ t('查看已知限制与排查', 'View known limitations') }} →
      </a>
    </div>
  </details>
</template>

<style scoped>
.task {
  background: var(--surface);
  border-bottom: 1px solid var(--line);
  transition: background 0.14s var(--ease);
}
.task:last-child { border-bottom: none }
summary {
  padding: 12px 16px;
  display: grid;
  align-items: center;
  gap: 10px;
  grid-template-columns: auto minmax(0, 1fr) auto;
  cursor: pointer;
  list-style: none;
  user-select: none;
  transition: background 0.14s var(--ease);
}
summary::-webkit-details-marker { display: none }
summary:hover { background: var(--surface-subtle) }
.task[open] { background: var(--surface-subtle) }
.chevron {
  color: var(--muted);
  transition: transform 0.16s var(--ease), color 0.16s var(--ease);
  flex-shrink: 0;
}
.task[open] .chevron {
  transform: rotate(90deg);
  color: var(--brand);
}
.title {
  display: flex;
  flex-direction: column;
  gap: 4px;
  min-width: 0;
}
.env {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 6px 8px;
}
.mc {
  font-size: 14px;
  font-weight: 680;
  color: var(--ink-1);
  font-variant-numeric: tabular-nums;
}
.env-server {
  font-size: 12.5px;
  font-weight: 560;
  color: var(--ink-2);
  padding: 1.5px 8px;
  border-radius: 999px;
  background: var(--surface);
  border: 1px solid var(--line);
}
.scenario {
  font-size: 14px;
  font-weight: 560;
  color: var(--ink-1);
  line-height: 1.45;
}
.env + .scenario {
  font-size: 13px;
  font-weight: 500;
  color: var(--ink-2);
}
.scenario small {
  color: var(--muted);
  font-weight: 500;
}
.trailing {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-shrink: 0;
}
.date {
  font-size: 12px;
  color: var(--muted);
  font-variant-numeric: tabular-nums;
}
.body {
  padding: 4px 18px 16px 41px;
  font-size: 13px;
  line-height: 1.65;
  display: grid;
  gap: 10px;
}
.meta-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}
.meta-chips span {
  font-size: 12px;
  color: var(--ink-2);
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: var(--radius-sm);
  padding: 2px 8px;
}
.note {
  margin: 0;
  color: var(--ink-2);
  font-size: 13.5px;
}
.note.warn {
  padding: 9px 12px;
  border-radius: var(--radius-sm);
  background: var(--warn-bg);
  border: 1px solid var(--warn-border);
  border-left: 3px solid var(--warn-accent);
  color: var(--warn-ink);
}
.artifacts {
  display: grid;
  gap: 6px;
}
.artifacts .label {
  font-size: 12px;
  font-weight: 620;
  color: var(--muted);
}
.artifact-card {
  display: grid;
  gap: 3px;
  padding: 8px 11px;
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: var(--radius-sm);
  font-family: var(--vp-font-family-mono);
  overflow-wrap: anywhere;
}
.artifact-card .jar {
  font-size: 12.5px;
  font-weight: 600;
  color: var(--ink-1);
}
.artifact-card .sha {
  font-size: 11.5px;
  color: var(--muted);
}
.issue-link {
  width: fit-content;
  font-size: 13px;
  font-weight: 580;
  color: var(--brand);
}
@media (max-width: 580px) {
  summary { padding: 11px 12px; gap: 8px }
  .date { display: none }
  .body { padding: 4px 12px 14px }
}
</style>
