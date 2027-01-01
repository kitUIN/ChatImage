<script setup>
import { computed, ref, onMounted, onUnmounted, watch } from 'vue'
import { useData } from 'vitepress'
import { ChevronDown, Check, Languages, Menu, Moon, Sun, X } from '@lucide/vue'
import Search from './Search.vue'
import { useDocs } from './useDocs.mjs'
import { useTheme } from './useTheme.mjs'

const { t, meta, theme, lang, version, current, groupName, url, switchTo, hash } = useDocs()
const { site } = useData()
const { dark, toggle } = useTheme()
const emit = defineEmits(['notice'])
const tools = ref()
const nav = computed(() => [
  ['guide.network-images', 'guide'], ['reference.config', 'reference'], ['compatibility', 'compatibility'],
  ['developer.style', 'developer'], ['releases', 'releases']
])
const languages = computed(() => Object.entries(site.value.locales).filter(([code]) => code !== 'root'))
function onSwitch(target, language) {
  if (hash.value && !switchTo(target, language).includes('#') && theme.value.versions[target].pages[meta.value.id]) {
    emit('notice', language === 'zh' ? '目标页面没有该章节，已返回页首。' : 'This section is unavailable. Showing the top of the page.')
  }
}
function close(except) {
  for (const dropdown of tools.value.querySelectorAll('.dropdown[open]')) {
    if (dropdown === except) continue
    if (dropdown.contains(document.activeElement)) dropdown.querySelector('summary').focus({ preventScroll: true })
    dropdown.open = false
  }
}
function dismiss(e) {
  close(e.target.closest('a') ? null : e.target.closest('.dropdown'))
}
watch(() => meta.value.url, () => close())
onMounted(() => document.addEventListener('click', dismiss))
onUnmounted(() => document.removeEventListener('click', dismiss))
</script>

<template>
  <a class="skip" href="#main">{{ t('跳到正文', 'Skip to content') }}</a>
  <header class="site-header" @keydown.esc.stop="close()">
    <div class="frame bar">
      <a class="wordmark" :href="url()" aria-label="ChatImage">
        <img width="34" height="34" src="/media/logo.png" alt=""><span>ChatImage</span>
      </a>
      <nav class="links" :aria-label="t('主导航','Main navigation')">
        <a v-for="[id, group] of nav" :key="id" :href="url(id)"
          :class="{ selected: current?.group === group || meta.id === group }">
          {{ group === 'releases' ? t('更新日志', 'Releases') : groupName(group) }}
        </a>
      </nav>
      <div ref="tools" class="tools">
        <Search/>
        <details class="dropdown picker versions">
          <summary :aria-label="t('选择版本', 'Select version') + ' ' + version">{{ version }} <ChevronDown :size="15"/></summary>
          <div>
            <a v-for="key of Object.keys(theme.versions)" :key="key" :href="switchTo(key, lang)" :class="{ active: version === key }" @click="onSwitch(key, lang)">
              <span>{{ key }}</span>
              <small v-if="key === theme.defaultVersion">{{ t('最新版','Latest') }}</small>
              <Check v-if="version === key" :size="15"/>
            </a>
          </div>
        </details>
        <details class="dropdown picker language">
          <summary :aria-label="t('选择语言', 'Select language') + ' ' + site.locales[lang].label">
            <Languages :size="17"/> {{ site.locales[lang].label }} <ChevronDown :size="15"/>
          </summary>
          <div>
            <a v-for="[code, locale] of languages" :key="code" :href="switchTo(version, code)"
              :lang="locale.lang" :hreflang="locale.lang" :class="{ active: lang === code }"
              :aria-current="lang === code ? 'page' : undefined" @click="onSwitch(version, code)">
              {{ locale.label }}
              <Check v-if="lang === code" :size="15"/>
            </a>
          </div>
        </details>
        <button type="button" class="theme-toggle"
          :aria-label="dark ? t('切换到浅色模式', 'Switch to light mode') : t('切换到深色模式', 'Switch to dark mode')"
          :title="dark ? t('浅色模式', 'Light mode') : t('深色模式', 'Dark mode')"
          @click="toggle">
          <Sun v-if="dark" :size="17"/><Moon v-else :size="17"/>
        </button>
        <details class="dropdown mobile-nav">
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
.bar, .wordmark, .links, .tools, .theme-toggle, summary, .dropdown a { display: flex; align-items: center }
.bar { height: 64px; gap: clamp(20px, 3vw, 48px) }
.wordmark {
  flex-shrink: 0;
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
.picker summary, .theme-toggle {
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
.picker summary:hover, .picker[open] summary, .theme-toggle:hover {
  color: var(--ink-1);
  background: var(--surface);
  border-color: var(--line);
  box-shadow: var(--shadow-xs);
}
.picker[open] summary { border-color: var(--brand); color: var(--brand) }
.language summary svg:first-child { opacity: 0.8 }
.dropdown { position: relative; white-space: nowrap }
summary { cursor: pointer; list-style: none; user-select: none }
summary::-webkit-details-marker { display: none }
.picker summary svg:last-child { opacity: 0.65; transition: transform 0.18s var(--ease) }
.picker[open] summary svg:last-child { transform: rotate(180deg); opacity: 1 }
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
.language > div { min-width: 148px }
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
.dropdown a svg { margin-left: auto; color: var(--brand) }
.mobile-nav { margin-left: 2px }
.mobile-nav summary { padding: 6px; border-radius: var(--radius-sm) }
.mobile-nav summary:hover { background: var(--surface); color: var(--brand) }
.mobile-nav, .mobile-nav[open] summary :first-child, .mobile-nav:not([open]) summary :last-child { display: none }
@media (max-width: 1160px) {
  .links a { padding-inline: 7px }
}
@media (max-width: 1020px) {
  .links { display: none }
  .mobile-nav { display: block }
}
@media (max-width: 660px) {
  .bar { height: 56px; gap: 6px }
  .tools { gap: 3px; font-size: 13px }
  .picker summary, .theme-toggle { padding: 5px 7px }
  .language summary svg:first-child { display: none }
  .wordmark { font-size: 17px; gap: 7px }
  .wordmark img { width: 28px; height: 28px }
  .versions > div { right: -72px }
}
@media (max-width: 460px) {
  .tools { gap: 1px }
  .wordmark { font-size: 15.5px; gap: 5px }
  .picker summary { gap: 2px; padding: 5px 4px }
  .theme-toggle { padding: 5px }
}
@media (max-width: 400px) {
  .wordmark span { display: none }
}
</style>
