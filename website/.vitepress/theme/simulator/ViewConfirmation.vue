<script setup>
import { computed, onMounted, ref } from 'vue'
import ui from '../../../data/2.0.0/game-ui.json'
import { wrapText } from './layout.mjs'
import { cycleFocus } from './settings.mjs'

const props = defineProps({ image: Object, viewport: Object, lang: String, warn: Boolean })
const emit = defineEmits(['accept', 'cancel'])
const t = (zh, en) => props.lang === 'zh' ? zh : en
const yes = ref()
const no = ref()
const title = computed(() => props.warn ? ui[props.lang].confirm
  : t('浏览器将访问以下链接，是否继续？', 'Your browser will contact this image site. Continue?'))
const link = computed(() => wrapText(props.image.url, props.viewport.width - 50))
const layout = computed(() => {
  const { width, height } = props.viewport
  const n = link.value.length
  const top = Math.min(80, Math.max(10, Math.floor((height - n * 9) / 2) - 29))
  const buttons = Math.min(height - 24, Math.max(Math.floor(height / 6) + 96, top + 40 + 9 * n))
  return {
    '--title-top': 2 * top + 'px', '--buttons-top': 2 * buttons + 'px',
    '--center-x': Math.floor(width / 2) * 2 + 'px'
  }
})
onMounted(() => no.value.focus({ preventScroll: true }))
</script>

<template>
  <div class="game-screen confirm" role="dialog" aria-modal="true" :aria-label="title" :style="layout"
    @keydown.tab.prevent="cycleFocus" @keydown.left.prevent="yes.focus()" @keydown.right.prevent="no.focus()"
    @keydown.esc.prevent.stop="emit('cancel')">
    <div class="text">
      <p>{{ title }}</p>
      <p class="address"><span v-for="(line,i) in link" :key="i">{{ line }}</span></p>
    </div>
    <div class="choices">
      <button class="game-button" ref="yes" :aria-label="t('确认查看', 'Allow preview')" @click="emit('accept')">{{ ui[lang].yes }}</button>
      <button class="game-button" ref="no" :aria-label="t('取消', 'Cancel')" @click="emit('cancel')">{{ ui[lang].no }}</button>
    </div>
  </div>
</template>

<style scoped>
.text {
  position: absolute;
  top: var(--title-top);
  left: 0;
  right: 0;
  max-height: calc(var(--buttons-top) - var(--title-top) - 6px);
  overflow: auto;
  line-height: 18px;
}
.address { margin-top: 22px }
.address span { display: block; white-space: pre }
.choices {
  position: absolute;
  top: var(--buttons-top);
  left: calc(var(--center-x) - 310px);
  display: flex;
  gap: 20px;
}
@container (max-width: 635px) {
  .text { top: 8%; max-height: 62%; padding: 0 12px }
  .address { margin-top: 12px }
  .choices { top: auto; bottom: 10%; gap: 10px; inset-inline: 10px }
  .choices .game-button { flex: 1 }
}
</style>
