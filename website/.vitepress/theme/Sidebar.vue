<script setup>
import { computed, onMounted, ref, watch, nextTick } from 'vue'
import { useRouter } from 'vitepress'
import { BookOpen, MessageSquareText, Settings2, Server, Monitor, CircleHelp, CodeXml, ChevronRight } from '@lucide/vue'
import { useDocs } from './useDocs.mjs'

const router = useRouter()
const { lang, t, meta, pages, theme, groupName, url } = useDocs()
const icons = { start: BookOpen, guide: MessageSquareText, reference: Settings2, server: Server, compatibility: Monitor, faq: CircleHelp, developer: CodeXml }
const groups = computed(() => Object.keys(theme.value.groups)
  .map(id => ({ id, links: pages.value.filter(p => p.group === id && !p.parent)
    .map(page => ({ ...page, children: pages.value.filter(p => p.parent === page.id) })) }))
  .filter(g => g.links.length))
const aside = ref()
function follow() {
  const current = aside.value.querySelector('[aria-current]')
  if (!current) return
  const bounds = current.getBoundingClientRect()
  const container = aside.value.getBoundingClientRect()
  if (bounds.bottom > container.bottom || bounds.top < container.top) {
    aside.value.scrollTop += bounds.top - container.top - 100
  }
}
onMounted(follow)
watch(() => meta.value.id, () => nextTick(follow))
</script>

<template>
  <aside ref="aside" class="sidebar" :aria-label="t('文档目录', 'Documentation')">
    <section v-for="group of groups" :key="group.id">
      <h2><component :is="icons[group.id]" :size="16"/>{{ groupName(group.id) }}</h2>
      <template v-for="item in group.links" :key="item.id">
        <details v-if="item.children.length" :open="meta.id === item.id || meta.id === group.id || item.children.some(child => child.id === meta.id)">
          <summary>
            <a :href="url(item.id)" :aria-current="meta.id === item.id ? 'page' : undefined">{{ item.title[lang] }}</a>
            <ChevronRight :size="15" aria-hidden="true"/>
          </summary>
          <a v-for="child in item.children" :key="child.id" :href="url(child.id)"
            :aria-current="meta.id === child.id ? 'page' : undefined">{{ child.title[lang] }}</a>
        </details>
        <a v-else :href="url(item.id)" :aria-current="meta.id === item.id ? 'page' : undefined">{{ item.title[lang] }}</a>
      </template>
    </section>
  </aside>
  <div class="mobile-select">
    <span>{{ t('切换主题','Topics') }}</span>
    <select class="ui-select" :aria-label="t('切换主题', 'Switch topics')" :value="meta.id" @change="router.go(url($event.target.value))">
      <option v-if="!pages.some(p => p.id === meta.id)" :value="meta.id" disabled>{{ meta.title }}</option>
      <optgroup v-for="group of groups" :key="group.id" :label="groupName(group.id)">
        <template v-for="item of group.links" :key="item.id">
          <option :value="item.id">{{ item.title[lang] }}</option>
          <option v-for="child in item.children" :key="child.id" :value="child.id">{{ item.title[lang] }} › {{ child.title[lang] }}</option>
        </template>
      </optgroup>
    </select>
  </div>
</template>

<style scoped>
.sidebar {
  position: sticky;
  top: 65px;
  height: calc(100dvh - 65px);
  border-right: 1px solid var(--line);
  overflow-y: auto;
  scrollbar-width: thin;
  scrollbar-color: var(--line-strong) transparent;
  padding: 24px 18px 56px 0;
  overscroll-behavior: contain;
}
section { margin-bottom: 20px }
section:last-child { margin-bottom: 0 }
h2 {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 660;
  font-size: 12.5px;
  letter-spacing: 0.02em;
  color: var(--ink-1);
  margin: 0 0 6px 4px;
}
h2 svg {
  color: var(--brand);
  opacity: 0.88;
  flex-shrink: 0;
}
a {
  position: relative;
  display: block;
  color: var(--muted);
  margin-left: 11px;
  padding: 5.5px 12px 5.5px 16px;
  font-size: 13.5px;
  line-height: 1.55;
  border-left: 1px solid var(--line);
  border-radius: 0 var(--radius-sm) var(--radius-sm) 0;
  transition: color 0.15s var(--ease), background 0.15s var(--ease), border-color 0.15s var(--ease);
}
a:hover {
  color: var(--ink-1);
  background: var(--surface-subtle);
  border-left-color: var(--line-strong);
}
a[aria-current] {
  color: var(--brand);
  background: var(--brand-soft);
  border-left: 2px solid var(--brand);
  padding-left: 15px;
  font-weight: 620;
}
summary {
  display: flex;
  align-items: center;
  list-style: none;
  color: var(--muted);
  cursor: pointer;
}
summary::-webkit-details-marker { display: none }
summary a { flex: 1 }
summary svg { margin-inline: 8px }
details[open] summary svg { transform: rotate(90deg) }
details > a { margin-left: 27px; font-size: 13px }
.mobile-select { display: none }
@media (max-width: 880px) {
  .sidebar { display: none }
  .mobile-select {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 7px 10px 7px 12px;
    margin-top: 12px;
    border: 1px solid var(--line);
    border-radius: var(--radius-md);
    background: var(--surface);
    box-shadow: var(--shadow-xs);
    color: var(--muted);
    font-size: 13.5px;
  }
  .mobile-select span { flex-shrink: 0; font-weight: 500 }
  .mobile-select select {
    flex: 1;
    min-width: 0;
    border-color: transparent;
    background-color: transparent;
    box-shadow: none;
    font-weight: 620;
    padding-block: 4px;
  }
  .mobile-select select:hover { border-color: transparent }
}
</style>
