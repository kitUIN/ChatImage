<script setup>
import { computed, defineAsyncComponent, ref, watch, onErrorCaptured } from 'vue'
import { ChevronRight, Link, Pencil, ArrowRight, ArrowLeft, Check, Layers, Monitor } from '@lucide/vue'
import Header from './Header.vue'
import Home from './Home.vue'
import Sidebar from './Sidebar.vue'
import TagIcon from './TagIcon.vue'
import Simulator from './simulator/Simulator.vue'
import SettingsSimulator from './reference/SettingsSimulator.vue'
import ConfigTool from './reference/ConfigTool.vue'
import CompatibilityTool from './reference/CompatibilityTool.vue'
import CompatibilityNav from './reference/CompatibilityNav.vue'
import K16Results from './reference/K16Results.vue'
import { useDocs } from './useDocs.mjs'
import { tags } from '../../catalog/pages.mjs'
const TestPages = defineAsyncComponent(() => import('./compatibility/TestPages.vue'))

const { meta, edition, current, pages, theme, lang, version, url, t, groupName, hash, switchTo } = useDocs()
const notice = ref('')
const copied = ref(false)
const simulatorError = ref(false)
const index = computed(() => pages.value.findIndex(p => p.id === meta.value.id))
const siblings = computed(() => index.value < 0 ? [] : [pages.value[index.value - 1], pages.value[index.value + 1]])
const available = computed(() => Object.keys(theme.value.versions).filter(v => theme.value.versions[v].pages[meta.value.id]))
const group = computed(() => current.value?.group)
const others = computed(() => meta.value.consumers?.filter(v => v !== version.value).join(', '))
const sourceLink = computed(() => 'https://github.com/kitUIN/ChatImage/edit/master/website/' + meta.value.file)
const info = computed(() => Object.entries(tags).map(([name, values]) => ({
  name, values, applicable: values.filter(tag => meta.value.tags?.includes(tag))
})))
let timer
function announce(message) {
  clearTimeout(timer)
  notice.value = message
  timer = setTimeout(() => { notice.value = ''; copied.value = false }, 4000)
}
async function copyLink() {
  const known = current.value?.anchors[lang.value].includes(hash.value.slice(1))
  const query = group.value === 'compatibility' ? location.search : ''
  const link = location.origin + meta.value.url + query + (known ? hash.value : '')
  try {
    await navigator.clipboard.writeText(link)
    copied.value = true
    announce(t('已复制固定版本链接', 'Versioned link copied'))
  } catch {
    window.prompt(t('复制链接', 'Copy link'), link)
  }
}
watch(() => meta.value.url, () => { copied.value = false; simulatorError.value = false })
onErrorCaptured((error) => {
  if (!(meta.value.scenario || meta.value.id === 'reference.config') || typeof window === 'undefined') return
  console.error(error)
  simulatorError.value = true
  return false
})
</script>

<template>
  <Header @notice="announce"/>
  <div v-if="notice" class="toast" role="status">{{ notice }}</div>
  <Home v-if="meta.home"/>
  <div v-else-if="meta.version" class="frame documentation">
    <Sidebar/>
    <main id="main" class="article">
      <nav :id="meta.scenario?.anchor" class="crumbs" :aria-label="t('面包屑','Breadcrumb')">
        <a :href="url()">ChatImage {{ version }}</a>
        <template v-if="group">
          <ChevronRight :size="14"/>
          <a :href="url(pages.find(p => p.group === group).id)">{{ groupName(group) }}</a>
          <template v-if="current.parent">
            <ChevronRight :size="14"/>
            <a :href="url(current.parent)">{{ edition.pages[current.parent].title[lang] }}</a>
          </template>
        </template>
        <span v-if="!meta.preview && version !== theme.defaultVersion" class="demo-note">{{ t('历史版本', 'Older version') }}</span>
        <button v-if="!meta.aggregate" :title="t('复制链接', 'Copy link')" :aria-label="t('复制链接', 'Copy link')" @click="copyLink">
          <Check v-if="copied" :size="16"/><Link v-else :size="16"/>
          <span>{{ t('复制链接', 'Copy link') }}</span>
        </button>
      </nav>
      <div class="page-title">
        <h1>{{ meta.title }}</h1>
        <div v-if="meta.tags" class="topic-tags">
          <template v-for="{ name, values, applicable } of info" :key="name">
            <details v-if="applicable.length === values.length">
              <summary>
                <Layers v-if="name === 'loaders'" :size="13"/><Monitor v-else :size="13"/>
                {{ name === 'loaders' ? t('全部加载器', 'All loaders') : t('全部系统', 'All systems') }}
              </summary>
              <div>
                <span v-for="tag in applicable" :key="tag" class="tag-pill" :data-tag="tag">
                  <TagIcon :tag="tag" :size="13"/>{{ tag }}
                </span>
              </div>
            </details>
            <span v-else-if="!applicable.length" class="tag-pill">{{ t('未标明', 'Unspecified') }}</span>
            <span v-for="tag in applicable.length < values.length ? applicable : []" :key="tag" class="tag-pill" :data-tag="tag">
              <TagIcon :tag="tag" :size="13"/>{{ tag }}
            </span>
          </template>
        </div>
      </div>

      <div v-if="meta.unavailable" class="vp-doc">
        <p>{{ meta.last ? t('此页已下线。最后可用版本为 ', 'This page was removed. Last available in ') + meta.last : t('这个版本尚未收录该主题。', 'This topic is unavailable in this version.') }}</p>
        <p v-if="typeof meta.alternative === 'string'"><a :href="url(meta.alternative)">{{ edition.pages[meta.alternative].title[lang] }}</a></p>
        <p><a :href="url('start.quick')">{{ t('返回本版入门指南', 'Start with this version') }}</a></p>
        <p>{{ t('可用版本', 'Available versions') }} <a v-for="v in available" :key="v" :href="url(meta.id,v)">{{ v }} </a></p>
      </div>
      <template v-else>
        <div v-if="meta.stale" class="translation-warning">
          <b>Translation pending · </b>
          <a :href="switchTo(version, 'zh')">Read the Chinese original for {{ version }}</a>.
          {{ meta.translated ? 'The translation below is from ' + meta.source + '.' : 'The original Chinese instructions appear below.' }}
        </div>
        <p v-for="item of meta.alternatives" :key="item.anchor" class="translation-warning">
          <a :href="'#' + item.anchor">{{ item.title }}</a>
        </p>
        <section v-if="meta.scenario" class="interactive">
          <noscript>{{ t('启用 JavaScript 可体验模拟器。下方有完整的示例与操作步骤。', 'Enable JavaScript to try the simulator. Examples and steps are available below.') }}</noscript>
          <p v-if="simulatorError">{{ t('模拟器无法加载，请参考下方示例。', 'Simulator unavailable. Follow the example below.') }}</p>
          <Simulator v-else :lang="lang" :version="version" :scenario="meta.scenario" :playground-url="url('guide.playground')"/>
        </section>
        <section v-else-if="meta.id === 'reference.config'" class="interactive">
          <noscript>{{ t('启用 JavaScript 可体验设置模拟器。下方有完整的设置说明与字段参考。', 'Enable JavaScript to try the settings simulator. Full instructions and field references are available below.') }}</noscript>
          <p v-if="simulatorError">{{ t('设置模拟器无法加载，请参考下方说明与配置生成器。', 'Settings simulator unavailable. Use the guide and generator below.') }}</p>
          <SettingsSimulator v-else :lang="lang" :version="version" :data="meta.tool"/>
        </section>
        <TestPages v-if="group === 'compatibility'" :key="meta.url"/>
        <CompatibilityNav v-if="meta.id === 'compatibility'"/>
        <Content class="vp-doc" :lang="meta.stale && !meta.translated ? 'zh' : lang"/>
        <K16Results v-if="meta.k16" :key="meta.url" :data="meta.tool"/>
        <p v-if="meta.id === 'releases' && !meta.aggregate" class="vp-doc">
          <a :href="'/' + lang + '/releases/'">{{ t('查看全部版本记录', 'All releases') }}</a>
        </p>
        <ConfigTool v-if="meta.id === 'reference.config'" :lang="lang" :version="version" :data="meta.tool"/>
        <CompatibilityTool v-if="meta.id === 'compatibility'" :lang="lang" :version="version" :data="meta.tool"/>
        <footer v-if="meta.file" class="provenance">
          <div v-if="meta.source">
            {{ t('当前版本', 'Reading') }} {{ version }} ·
            {{ meta.source === version ? t('正文版本', 'Source') : t('正文沿用自', 'Text from') }} {{ meta.source }}
            <div v-if="others">{{ t('编辑此页也会影响', 'Edits also affect') }} {{ others }}</div>
          </div>
          <a :href="sourceLink" target="_blank" rel="noopener"><Pencil :size="14"/>{{ t('编辑此页', 'Edit this page') }}</a>
        </footer>
        <nav class="siblings">
          <template v-for="(item, i) in siblings" :key="i">
            <a v-if="item" :href="url(item.id)">
              <small>{{ i ? t('下一篇', 'Next') : t('上一篇', 'Previous') }}</small>
              <span><ArrowLeft v-if="!i" :size="16"/>{{ item.title[lang] }}<ArrowRight v-if="i" :size="16"/></span>
            </a>
            <span v-else></span>
          </template>
        </nav>
      </template>
    </main>
  </div>
  <main v-else id="main" class="frame article not-found">
    <h1>404 · {{ t('找不到这个页面', 'Page not found') }}</h1>
    <a :href="url()">{{ t('返回文档首页', 'Back to the docs') }}</a>
  </main>
</template>
