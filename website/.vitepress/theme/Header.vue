<script setup>
import { computed, ref, onMounted, onUnmounted, watch } from 'vue'
import { ChevronDown, Check, Languages, Menu, Moon, Sun, X } from '@lucide/vue'
import Search from './Search.vue'
import { useDocs } from './useDocs.mjs'
import { useTheme } from './useTheme.mjs'

const { t, meta, theme, lang, version, current, groupName, url, switchTo, hash } = useDocs()
const { dark, toggle } = useTheme()
const emit = defineEmits(['notice'])
const menu = ref()
const picker = ref()
const nav = computed(() => [
  ['guide.network-images', 'guide'], ['reference.config', 'reference'], ['compatibility', 'compatibility'],
  ['developer.style', 'developer'], ['releases', 'releases']
])
const otherLang = computed(() => lang.value === 'zh' ? 'en' : 'zh')
function onSwitch(target, language) {
  if (hash.value && !switchTo(target, language).includes('#') && theme.value.versions[target].pages[meta.value.id]) {
    emit('notice', language === 'zh' ? '目标页面没有该章节，已返回页首。' : 'This section is unavailable. Showing the top of the page.')
  }
}
function close() {
  picker.value.open = menu.value.open = false
}
function dismiss(e) {
  for (const element of [menu.value, picker.value]) {
    if (!element.contains(e.target) || e.target.closest('a')) element.open = false
  }
}
watch(() => meta.value.url, close)
onMounted(() => document.addEventListener('click', dismiss))
onUnmounted(() => document.removeEventListener('click', dismiss))
</script>

<template>
  <a class="skip" href="#main">{{ t('跳到正文', 'Skip to content') }}</a>
  <header class="site-header" @keydown.esc="close">
    <div class="frame bar">
      <a class="wordmark" :href="url()"><img width="34" height="34" src="/media/logo.png" alt="">ChatImage</a>
      <nav class="links" :aria-label="t('主导航','Main navigation')">
        <a v-for="[id, group] of nav" :key="id" :href="url(id)"
          :class="{ selected: current?.group === group || meta.id === group }">
          {{ group === 'releases' ? t('更新日志', 'Releases') : groupName(group) }}
        </a>
      </nav>
      <div class="tools">
        <Search/>
        <details ref="picker" class="dropdown versions">
          <summary :aria-label="t('选择版本', 'Select version') + ' ' + version">{{ version }} <ChevronDown :size="15"/></summary>
          <div>
            <a v-for="(v, key) of theme.versions" :key="key" :href="switchTo(key, lang)" :class="{ active: version === key }" @click="onSwitch(key, lang)">
              <span>{{ key }}</span>
              <small v-if="key === theme.defaultVersion">{{ t('推荐','Recommended') }}</small>
              <small v-if="v.preview" class="demo">{{ t('演示','Demo') }}</small>
              <Check v-if="version === key" :size="15"/>
            </a>
          </div>
        </details>
        <a class="language" :href="switchTo(version, otherLang)" :lang="otherLang" :hreflang="otherLang" @click="onSwitch(version, otherLang)">
          <Languages :size="17"/> {{ t('EN', '中文') }}
        </a>
        <button type="button" class="theme-toggle"
          :aria-label="dark ? t('切换到浅色模式', 'Switch to light mode') : t('切换到深色模式', 'Switch to dark mode')"
          :title="dark ? t('浅色模式', 'Light mode') : t('深色模式', 'Dark mode')"
          @click="toggle">
          <Sun v-if="dark" :size="17"/><Moon v-else :size="17"/>
        </button>
        <details ref="menu" class="dropdown mobile-nav">
          <summary :aria-label="t('打开菜单', 'Open menu')"><Menu :size="22"/><X :size="22"/></summary>
          <div>
            <a v-for="[id, group] of [['start.quick','start'], ...nav, ['server.setup','server'], ['faq','faq']]" :key="id" :href="url(id)"
              :class="{ active: current?.group === group || meta.id === group }">
              {{ group === 'releases' ? t('更新日志', 'Releases') : groupName(group) }}
            </a>
          </div>
        </details>
      </div>
    </div>
  </header>
</template>

<style scoped>
.skip { position: fixed; top: -100px; left: 10px; background: var(--surface); border: 1px solid var(--line); border-radius: var(--radius-sm); padding: 8px 12px; z-index: 100; box-shadow: var(--shadow-sm) }
.skip:focus { top: 8px }
.site-header {
  position: sticky;
  top: 0;
  background: var(--header-bg);
  backdrop-filter: blur(14px) saturate(1.25);
  -webkit-backdrop-filter: blur(14px) saturate(1.25);
  border-bottom: 1px solid var(--line);
  z-index: 50;
}
.bar, .wordmark, .links, .tools, .language, .theme-toggle, summary, .dropdown a { display: flex; align-items: center }
.bar { height: 64px; gap: clamp(20px, 3vw, 48px) }
.wordmark {
  gap: 10px;
  color: var(--ink-1);
  font-size: 19px;
  font-weight: 760;
  letter-spacing: -0.025em;
  transition: opacity 0.15s var(--ease);
}
.wordmark:hover { opacity: 0.88; color: var(--ink-1) }
.wordmark img {
  border-radius: 22%;
  image-rendering: pixelated;
  box-shadow: 0 1px 4px rgba(13, 42, 32, 0.16);
}
.links { gap: 4px; white-space: nowrap; height: 100% }
.links a {
  position: relative;
  display: flex;
  align-items: center;
  padding: 6px 12px;
  border-radius: var(--radius-sm);
  color: var(--ink-2);
  font-size: 14px;
  font-weight: 540;
  transition: color 0.15s var(--ease), background 0.15s var(--ease);
}
.links a:hover { color: var(--ink-1); background: var(--surface-subtle) }
.links .selected {
  color: var(--brand);
  font-weight: 620;
  background: var(--brand-soft);
}
.links .selected:hover { background: var(--brand-soft); color: var(--brand) }
.tools { margin-left: auto; gap: 6px; font-size: 13.5px; font-weight: 550; color: var(--ink-2) }
.language, .versions summary, .theme-toggle {
  gap: 5px;
  padding: 6px 9px;
  border-radius: var(--radius-sm);
  border: 1px solid transparent;
  color: var(--ink-2);
  transition: color 0.15s var(--ease), background 0.15s var(--ease), border-color 0.15s var(--ease), box-shadow 0.15s var(--ease);
}
.theme-toggle {
  justify-content: center;
  padding: 6px 8px;
  cursor: pointer;
}
.language:hover, .versions summary:hover, .versions[open] summary, .theme-toggle:hover {
  color: var(--ink-1);
  background: var(--surface);
  border-color: var(--line);
  box-shadow: var(--shadow-xs);
}
.versions[open] summary { border-color: var(--brand); color: var(--brand) }
.language svg { opacity: 0.8 }
.dropdown { position: relative; white-space: nowrap }
summary { cursor: pointer; list-style: none; user-select: none }
summary::-webkit-details-marker { display: none }
.versions summary svg { opacity: 0.65; transition: transform 0.18s var(--ease) }
.versions[open] summary svg { transform: rotate(180deg); opacity: 1 }
.dropdown > div {
  position: absolute;
  right: 0;
  top: calc(100% + 8px);
  background: var(--surface);
  box-shadow: var(--shadow-md);
  border: 1px solid var(--line);
  border-radius: 12px;
  padding: 6px;
  min-width: 192px;
  animation: dropdown-pop 0.16s var(--ease);
}
.dropdown a {
  gap: 8px;
  padding: 8px 10px;
  border-radius: 7px;
  color: var(--ink-2);
  font-size: 13.5px;
  font-weight: 540;
  transition: background 0.14s var(--ease), color 0.14s var(--ease);
}
.dropdown a:hover { background: var(--surface-subtle); color: var(--ink-1) }
.dropdown a.active { background: var(--brand-soft); color: var(--brand); font-weight: 620 }
.dropdown a small {
  font-size: 11px;
  font-weight: 600;
  padding: 1px 6px;
  border-radius: 999px;
  background: var(--brand-soft);
  color: var(--brand);
}
.dropdown a small.demo {
  background: var(--warn-bg);
  color: var(--warn-ink);
}
.dropdown a svg { margin-left: auto; color: var(--brand) }
.mobile-nav { margin-left: 2px }
.mobile-nav summary { padding: 6px; border-radius: var(--radius-sm) }
.mobile-nav summary:hover { background: var(--surface); color: var(--brand) }
.mobile-nav, .mobile-nav[open] summary :first-child, .mobile-nav:not([open]) summary :last-child { display: none }
@media (max-width: 1020px) {
  .links { display: none }
  .mobile-nav { display: block }
}
@media (max-width: 660px) {
  .bar { height: 56px; gap: 6px }
  .tools { gap: 3px; font-size: 13px }
  .language, .versions summary, .theme-toggle { padding: 5px 7px }
  .language svg { display: none }
  .wordmark { font-size: 17px; gap: 7px }
  .wordmark img { width: 28px; height: 28px }
  .versions > div { right: -72px }
}
@media (max-width: 365px) {
  .tools { gap: 1px }
  .wordmark { font-size: 15.5px; gap: 5px }
  .versions summary { gap: 2px; padding: 5px 4px }
  .language, .theme-toggle { padding: 5px }
}
</style>
