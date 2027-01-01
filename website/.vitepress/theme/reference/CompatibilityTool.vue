<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { tags as dimensions } from '../../../catalog/pages.mjs'
import TagFilter from '../TagFilter.vue'
import TagIcon from '../TagIcon.vue'
import { selectRows } from './model.mjs'
import { useDocs } from '../useDocs.mjs'

const props = defineProps({ lang: String, version: String, data: Object })
const { url } = useDocs()
const t = (zh, en) => props.lang === 'zh' ? zh : en
const status = computed(() => ({
  verified: t('游戏内已验证', 'Verified in game'),
  built: t('已构建', 'Built'),
  pending: t('待验证', 'Unverified'),
  partial: t('按组合查看', 'See individual results'),
  published: t('已有发布包', 'Published'),
  issue: t('已知问题', 'Known issue'),
  unsupported: t('明确不支持', 'Unsupported'),
}))
const sides = computed(() => ({
  client: t('客户端', 'Client'),
  server: t('服务端', 'Server'),
  both: t('客户端与服务端', 'Client and server'),
}))
const ready = ref(false)
onMounted(() => { ready.value = true })
const minecraft = ref('')
const tags = ref([])
const versions = computed(() => [...new Set(props.data.rows.map(row => row.minecraft))]
  .sort((a, b) => b.localeCompare(a, 'en', { numeric: true })))
const rows = computed(() => selectRows(props.data.rows, minecraft.value, tags.value))
const tested = computed(() => rows.value.filter(row => row.system))
const systemFilter = computed(() => tags.value.some(tag => dimensions.systems.includes(tag)))
// Build declarations have no OS. Keep them separate from matching game tests.
const builds = computed(() => selectRows(props.data.rows, minecraft.value,
  tags.value.filter(tag => dimensions.loaders.includes(tag))).filter(row => !row.system))
function clear() {
  tags.value = []
  minecraft.value = ''
}
watch(() => props.version, clear)
</script>

<template>
  <section id="matrix" class="matrix">
    <h2>{{ t('查询构建和验证记录', 'Find builds and test results') }}</h2>
    <p v-if="version !== data.version" class="notice">
      {{ t('正在阅读', 'Reading') }} {{ version }} ·
      {{ t('以下记录仅对应 ChatImage', 'The records below apply only to ChatImage') }} {{ data.version }} ·
      <a :href="url('compatibility.reports')">{{ t('按被测版本查看报告','Browse reports by tested version') }}</a>
    </p>
    <p class="source">ChatImage {{ data.version }} · {{ t('核对日期', 'Checked') }} {{ data.date }}</p>
    <div v-if="ready" class="matrix-controls">
      <label class="picker">Minecraft
        <select class="ui-select" v-model="minecraft">
          <option value="">{{ t('全部版本', 'All versions') }}</option>
          <option v-for="mc in versions" :key="mc" :value="mc">{{ mc }}</option>
        </select>
      </label>
      <TagFilter v-model="tags" :lang="lang" @clear="clear" />
    </div>

    <ul class="limits">
      <li v-for="limit in data.limitations" :key="limit.status">
        <strong>{{ status[limit.status] }}</strong> {{ limit.note[lang] }}
      </li>
    </ul>

    <h3 aria-live="polite">{{ t('基础环境记录', 'Baseline tests') }} · {{ tested.length }}</h3>
    <p><a :href="url('compatibility.clients')">{{ t('查看 Paper 和 Leaves 双客户端实测表', 'See two-client results on Paper and Leaves') }}</a></p>
    <p v-if="!tested.length">{{ t('基础环境中没有符合筛选条件的记录。', 'No baseline record matches these filters.') }}</p>
    <article v-for="row in tested" :key="[row.sha256, row.side, row.minecraft, row.system, row.thirdParty].join('/')" class="report">
      <div class="identity">
        <span :class="['state', row.status]">{{ status[row.status] }}</span>
        <strong>{{ row.minecraft }}</strong>
        <span class="tag-pill" :data-tag="row.loader"><TagIcon :tag="row.loader" :size="13"/>{{ row.loader }} {{ row.loaderVersion }}</span>
        <span class="tag-pill" :data-tag="row.system"><TagIcon :tag="row.system" :size="13"/>{{ row.system }} {{ row.arch }}</span>
        <span>Java {{ row.java }} · {{ sides[row.side] }}</span>
      </div>
      <p>{{ row.note[lang] }}</p>
      <details>
        <summary>{{ t('测试文件及环境', 'Test file and environment') }} · SHA-256 {{ row.sha256.slice(0, 12) }}…</summary>
        <p>ChatImage {{ row.version }} · {{ row.date }} · {{ row.thirdParty ?? t('未加装其他功能模组', 'No additional feature mods') }}</p>
        <code>{{ row.jar }}</code>
        <code>SHA-256 {{ row.sha256 }}</code>
      </details>
    </article>

    <h3 aria-live="polite">{{ t('构建与游戏版本', 'Builds by game version') }} · {{ builds.length }}</h3>
    <p v-if="systemFilter" class="notice">{{ t('系统筛选仅用于上方环境记录。下表根据加载器和游戏版本列出构建，无法据此判断系统兼容性。', 'The OS filter applies to environment results above. This list matches loader and game version only. OS compatibility is unknown.') }}</p>
    <p>{{ t('“已构建”表示核对过该游戏版本的 JAR。“待验证”表示同一文件还声明了其他游戏版本。请在下载页确认是否已发布。同名文件的 SHA-256 不同时，实测结论不能通用。', 'Built means the JAR was checked for its build target. Unverified rows show additional game versions in the package declaration. Confirm availability on the download page. A matching filename with a different SHA-256 does not carry over the test results.') }}</p>
    <p v-if="!builds.length" class="notice">{{ t('未找到对应构建。请核对加载器或清除筛选条件。', 'No build found. Check your loader or clear the filters.') }}</p>
    <ul v-else class="builds">
      <li v-for="row in builds" :key="row.jar + row.minecraft">
        <strong>{{ row.minecraft }}</strong>
        <span class="tag-pill" :data-tag="row.loader"><TagIcon :tag="row.loader" :size="13"/>{{ row.loader }}</span>
        <span :class="['state', row.status]">{{ status[row.status] }}</span>
        <details>
          <summary>{{ row.jar }}</summary>
          <p>ChatImage {{ row.version }} · {{ t('构建目标', 'Build target') }} {{ row.build }} · {{ sides[row.side] }} · {{ row.date }}</p>
          <p v-if="!row.declared">{{ t('仅有构建记录，未列入游戏版本声明。', 'Build only. Missing from the declared game versions.') }}</p>
          <code>SHA-256 {{ row.sha256 }}</code>
        </details>
        <small v-if="row.mismatch">{{ t('发布标签未包含构建目标。', 'The declared versions omit the build target.') }}</small>
      </li>
    </ul>
    <section v-for="group in data.integrations" :id="group.id" :key="group.id" class="integration">
      <h3 class="identity">
        {{ group.title[lang] }}
        <span v-if="group.status" :class="['state', group.status]">{{ status[group.status] }}</span>
      </h3>
      <p>{{ group.note[lang] }}</p>
      <p v-if="group.page"><a :href="url(group.page)">{{ t('查看测试结果', 'View results') }} →</a></p>
      <p v-if="group.projects">
        <template v-for="(project, index) in group.projects" :key="project.name">
          <template v-if="index">{{ t('、', ', ') }}</template>
          <a v-if="project.url" :href="project.url">{{ project.name }}</a>
          <template v-else>{{ project.name }}</template>
        </template>
      </p>
    </section>
  </section>
</template>

<style scoped>
.matrix { margin: 36px 0; scroll-margin-top: 104px; overflow-wrap: anywhere; }
.matrix h2 {
  font-size: 21px;
  line-height: 1.4;
  font-weight: 700;
  letter-spacing: -0.015em;
  color: var(--ink-1);
  margin: 0 0 10px;
  padding-top: 22px;
  border-top: 1px solid var(--line);
}
.matrix h3 {
  margin: 30px 0 12px;
  font-size: 16.5px;
  line-height: 1.4;
  font-weight: 680;
  color: var(--ink-1);
}
.matrix p { margin: 8px 0; line-height: 1.72; color: var(--ink-2); font-size: 14.5px; }
.integration {
  scroll-margin-top: 84px;
  margin-top: 22px;
  padding: 16px 20px;
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: var(--radius-md);
  box-shadow: var(--shadow-xs);
}
.integration h3 { margin-top: 0; margin-bottom: 8px; }
.matrix a {
  color: var(--brand);
  font-weight: 540;
  text-decoration: underline;
  text-decoration-color: rgba(8, 118, 82, 0.35);
  text-underline-offset: 3px;
}
.integration a:hover { text-decoration-color: var(--brand); }
.matrix .source {
  display: inline-flex;
  align-items: center;
  padding: 3px 11px;
  border-radius: 999px;
  background: var(--surface);
  border: 1px solid var(--line);
  font-size: 12.5px;
  font-weight: 560;
  color: var(--muted);
}
.matrix-controls {
  display: grid;
  gap: 14px;
  border: 1px solid var(--line);
  background: var(--surface);
  box-shadow: var(--shadow-xs);
  margin: 16px 0 20px;
  padding: 16px 18px;
  border-radius: var(--radius-lg);
}
.picker, .identity { display: flex; align-items: center; gap: 6px 10px; flex-wrap: wrap; }
.picker { font-weight: 620; font-size: 13.5px; color: var(--ink-1); }
.picker select {
  min-height: 36px;
  font-size: 13.5px;
}
summary {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  cursor: pointer;
  color: var(--brand);
  font-weight: 550;
  text-underline-offset: 3px;
  list-style: none;
  user-select: none;
}
summary::-webkit-details-marker { display: none; }
summary::before {
  content: '';
  width: 5.5px;
  height: 5.5px;
  flex-shrink: 0;
  border-right: 1.6px solid currentColor;
  border-bottom: 1.6px solid currentColor;
  transform: rotate(-45deg);
  opacity: 0.78;
  transition: transform 0.16s var(--ease);
}
details[open] > summary::before { transform: translateY(-1px) rotate(45deg); }
summary:hover { text-decoration: underline; }
.matrix ul { margin: 12px 0; padding: 0; list-style: none; }
.matrix li { margin: 0; }
.limits { display: flex; flex-direction: column; gap: 8px; }
.limits li, .notice {
  margin: 8px 0;
  padding: 11px 14px;
  background: var(--warn-bg);
  border: 1px solid var(--warn-border);
  border-left: 3px solid var(--warn-accent);
  border-radius: var(--radius-md);
  color: var(--warn-ink);
  font-size: 13.5px;
  line-height: 1.65;
}
.limits li { margin: 0; }
.limits strong { color: var(--warn-ink-strong); }

.report {
  margin: 10px 0;
  padding: 15px 18px;
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: var(--radius-md);
  box-shadow: var(--shadow-xs);
  font-size: 14px;
  transition: border-color 0.15s var(--ease);
}
.report:hover { border-color: var(--line-strong); }
.report .identity { font-size: 13.5px; color: var(--muted); }
.report .identity strong { color: var(--ink-1); font-weight: 660; }
.report > p { margin: 8px 0; font-size: 14px; }
.report details {
  margin-top: 8px;
  padding-top: 8px;
  border-top: 1px dashed var(--line);
  font-size: 13px;
}
.report details[open] {
  background: var(--canvas);
  margin: 10px -8px -4px;
  padding: 10px 12px;
  border: 1px solid var(--line);
  border-radius: var(--radius-sm);
}

.state {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  border-radius: 999px;
  font-size: 12px;
  font-weight: 620;
  line-height: 1.5;
  padding: 2px 9px;
  color: #575044;
  background: #f2f1ec;
  border: 1px solid #dfddd3;
  width: fit-content;
  white-space: nowrap;
}
.state::before {
  content: '';
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #8a816f;
  flex-shrink: 0;
}
.state.verified {
  color: #0b5c40;
  background: #e3f5ec;
  border-color: #bae4cf;
}
.state.verified::before { background: #0d8a5e; }
.state.built {
  color: #1e526e;
  background: #e8f2f8;
  border-color: #c5dfee;
}
.state.built::before { background: #267299; }
.state.issue, .state.unsupported {
  color: var(--warn-ink);
  background: var(--warn-bg);
  border-color: var(--warn-border);
}
.state.issue::before, .state.unsupported::before { background: var(--warn-accent); }
:global(html.dark) .state {
  color: #b7b2a6;
  background: rgba(183, 178, 166, 0.12);
  border-color: rgba(183, 178, 166, 0.25);
}
:global(html.dark) .state.verified {
  color: #6de0b5;
  background: rgba(50, 196, 144, 0.14);
  border-color: rgba(50, 196, 144, 0.3);
}
:global(html.dark) .state.verified::before { background: #32c490; }
:global(html.dark) .state.built {
  color: #7cc4e8;
  background: rgba(124, 196, 232, 0.14);
  border-color: rgba(124, 196, 232, 0.3);
}
:global(html.dark) .state.built::before { background: #4aa8d8; }

.builds {
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: var(--radius-md);
  box-shadow: var(--shadow-xs);
  overflow: hidden;
}
.builds li {
  display: grid;
  align-items: center;
  grid-template-columns: 74px 114px 100px minmax(0, 1fr);
  gap: 6px 10px;
  padding: 11px 16px;
  border-top: 1px solid var(--line);
  font-size: 13.5px;
  transition: background 0.12s var(--ease);
}
.builds li:first-child { border-top: none; }
.builds li:hover { background: var(--surface-subtle); }
.builds li strong { color: var(--ink-1); font-weight: 660; font-variant-numeric: tabular-nums; }
.builds li .tag-pill { width: fit-content; }
.builds small { grid-column: 1 / -1; color: var(--warn-ink); font-size: 12px; margin-top: 2px; }
.builds summary, .matrix code {
  font-family: var(--vp-font-family-mono);
  font-size: 12.5px;
}
.matrix code {
  display: block;
  margin-top: 5px;
  padding: 4px 8px;
  background: var(--surface-subtle);
  border: 1px solid var(--line);
  border-radius: 5px;
  color: var(--ink-1);
  white-space: normal;
  overflow-wrap: anywhere;
}
details { font-size: 13px; }
@media (max-width: 760px) {
  .builds li { grid-template-columns: 1fr 1fr auto; padding: 10px 12px; }
  .builds details { grid-column: 1 / -1; }
  .matrix-controls { padding: 12px 14px; }
  .report, .integration { padding: 13px 14px; }
}
</style>
