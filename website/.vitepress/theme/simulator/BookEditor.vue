<script setup>
import { computed, nextTick, ref, watch } from 'vue'
import { Copy } from '@lucide/vue'

const props = defineProps({ lang: String, page: Object, image: Object })
const emit = defineEmits(['edit'])
const t = (zh, en) => props.lang === 'zh' ? zh : en
const component = computed(() => JSON.stringify({
  text: props.page.text, color: 'dark_green', underlined: true,
  hoverEvent: { action: 'show_text', contents: props.page.hover }
}))
const copyState = ref('')
const source = ref()
watch(component, () => { copyState.value = '' })
async function copy() {
  const json = component.value
  try {
    await navigator.clipboard.writeText(json)
    if (json === component.value) copyState.value = 'copied'
  } catch {
    if (json !== component.value) return
    copyState.value = 'manual'
    await nextTick()
    source.value?.select()
  }
}
const status = computed(() => {
  if (copyState.value === 'manual') return t('请手动复制下方的组件 JSON。', 'Copy the selected component JSON below.')
  if (copyState.value === 'copied') return t('已复制当前文字的组件 JSON。', 'Text component JSON copied.')
  if (!props.page.text.trim()) return t('请填写书页文字，方便读者悬停。', 'Add visible text for readers to hover over.')
  if (!props.page.hover) return t('没有悬浮提示', 'No tooltip')
  if (!props.image.src) return t('普通文字提示。预览图片需要一条完整的 CICode。', 'Text tooltip. Use exactly one CICode to preview an image.')
  return t('已识别图片码，悬停书页文字试试。', 'CICode recognized. Hover over the text in the book.')
})
</script>

<template>
  <div class="editor" @input="emit('edit')">
    <label>{{ t('书页文字', 'Visible text') }}
      <input v-model="page.text" maxlength="24">
    </label>
    <label>{{ t('悬浮提示', 'Hover text') }} (show_text)
      <textarea v-model="page.hover" spellcheck="false" rows="2" maxlength="1024"></textarea>
    </label>
    <div class="result">
      <span role="status">{{ status }}</span>
      <button @click="copy"><Copy :size="14"/>{{ t('复制组件 JSON', 'Copy component JSON') }} (1.20.1)</button>
      <textarea v-if="copyState === 'manual'" ref="source" readonly rows="3" :aria-label="t('组件 JSON', 'Component JSON')"
        :value="component" @focus="source.select()"></textarea>
    </div>
  </div>
</template>

<style scoped>
.editor {
  display: grid;
  grid-template-columns: 1fr 3fr;
  gap: 8px 14px;
  padding: 12px 14px;
  font-size: 13px;
  border-bottom: 1px solid var(--line);
}
label { display: grid; align-content: start; gap: 5px; min-width: 0; font-weight: 550 }
input, textarea {
  width: 100%;
  min-width: 0;
  padding: 7px 9px;
  background: var(--canvas);
  border: 1px solid var(--line-strong);
  border-radius: var(--radius-sm);
  color: var(--ink-1);
  font-weight: 400;
}
textarea { font: 12.5px/1.5 var(--vp-font-family-mono); resize: vertical; overflow-wrap: anywhere }
.result, button { display: flex; align-items: center; gap: 6px; flex-wrap: wrap }
.result { grid-column: 1 / -1; justify-content: space-between }
button { color: var(--brand); font-weight: 600 }
button:hover { text-decoration: underline }
</style>
