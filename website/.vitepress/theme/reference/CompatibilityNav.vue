<script setup>
import { computed } from 'vue'
import { ArrowUpRight, Boxes, Monitor, Plug, Server, TriangleAlert, ChartNoAxesColumn } from '@lucide/vue'
import { useDocs } from '../useDocs.mjs'

const { t, lang, edition, url } = useDocs()
const categories = computed(() => [
  ['compatibility.clients', Monitor, 'Fabric · Forge · NeoForge'],
  ['compatibility.servers', Server, 'Paper · Leaves · CatServer · Arclight · Mohist'],
  ['compatibility.mods', Boxes, t('聊天历史、头像和消息格式', 'Chat history, avatars and formatting')],
  ['compatibility.plugins', Plug, t('Bukkit 附件、聊天插件与权限', 'Bukkit transfers, chat plugins and permissions')],
  ['compatibility.issues', TriangleAlert, t('版本注意项、依赖与常见问题', 'Version notes, dependencies and known limits')],
  ['compatibility.reports', ChartNoAxesColumn, t('分版本测试结果、对照与导出', 'Results by version, comparisons and exports')],
])
</script>

<template>
  <nav class="categories" :aria-label="t('兼容性分类', 'Compatibility categories')">
    <a v-for="[id, icon, description] in categories" :key="id" :href="url(id)">
      <component :is="icon" :size="20" aria-hidden="true"/>
      <span><strong>{{ edition.pages[id].title[lang] }}</strong>{{ description }}</span>
      <ArrowUpRight :size="16" aria-hidden="true"/>
    </a>
  </nav>
</template>

<style scoped>
.categories {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 300px), 1fr));
  gap: 10px;
  margin: 0 0 26px;
}
.categories a {
  display: grid;
  grid-template-columns: auto 1fr auto;
  align-items: start;
  gap: 12px;
  border: 1px solid var(--line);
  background: var(--surface);
  border-radius: var(--radius-md);
  padding: 16px;
  font-size: 13px;
  line-height: 1.55;
  color: var(--muted);
  transition: border-color 0.15s, background 0.15s;
}
.categories a:hover, .categories a:focus-visible {
  border-color: var(--brand);
  background: var(--brand-softer);
}
.categories svg { color: var(--brand); margin-top: 3px }
.categories strong { display: block; margin-bottom: 3px; font-size: 16px; color: var(--ink-1) }
</style>
