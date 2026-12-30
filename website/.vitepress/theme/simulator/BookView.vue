<script setup>
import { computed } from 'vue'
import { wrapText } from './layout.mjs'

const props = defineProps({ book: Object, parts: Array, labelEvents: Object, lang: String })
const emit = defineEmits(['turn', 'done'])
const t = (zh, en) => props.lang === 'zh' ? zh : en
const page = computed(() => props.book.pages[props.book.index])
const count = computed(() => props.book.pages.length)
const number = computed(() => props.book.index + 1)
const lines = computed(() => wrapText(page.value.body, 114))
</script>

<template>
  <div class="book-screen">
    <div class="cover">
      <div class="paper">
        <div class="page-number" aria-live="polite">{{ t(`第 ${number} 页，共 ${count} 页`, `Page ${number} of ${count}`) }}</div>
        <div class="page-text" :key="book.index">
          <div class="chapter">{{ page.title }}</div>
          <div v-for="(line, i) in lines" :key="i">{{ line }}</div>
          <button v-if="page.text.trim()" class="label" data-row="0" data-part="0"
            v-on="labelEvents">{{ page.text }}</button>
          <button v-if="parts[1]" class="label back" data-row="0" data-part="1"
            v-on="labelEvents" @click="emit('turn', 0)">{{ parts[1].text }}</button>
        </div>
        <template v-for="step in [-1, 1]" :key="step">
          <button v-if="number + step >= 1 && number + step <= count" class="turn" :class="{ previous: step < 0 }"
            :aria-label="step < 0 ? t('上一页', 'Previous page') : t('下一页', 'Next page')"
            @click="emit('turn', book.index + step)">
            <svg viewBox="0 0 20 10" width="40" height="20" aria-hidden="true" shape-rendering="crispEdges">
              <path fill="currentColor" d="M0 0h7v1H5v2h9V0h1v1h1v1h1v1h1v1h1v2h-1v1h-1v1h-1v1h-1v1h-1V8H6V7H4V6H3v1H2v1H0Z"/>
              <path fill="#fff6df" d="M1 1h3v3h11V2h1v1h1v1h1v2h-1v1h-1v1h-1V7H6V6H4V5H2v1H1Z"/>
            </svg>
          </button>
        </template>
      </div>
    </div>
    <button class="game-button done" @click="emit('done')">{{ t('完成', 'Done') }}</button>
  </div>
</template>

<style scoped>
.book-screen {
  position: absolute;
  inset: 0;
  background: linear-gradient(#10101080, #101010a0);
}
/* Forge 1.20.1 at GUI scale 2. The text starts at y=32 in GUI units. */
.cover {
  position: absolute;
  top: 6px;
  left: calc(50% - 152px);
  width: 292px;
  height: 360px;
  padding: 10px 14px 14px 10px;
  border: 4px solid #351607;
  border-radius: 16px;
  background: #78371e url('/media/widget-grain.png') repeat;
  background-size: 96px;
  background-blend-mode: soft-light;
  box-shadow: inset 2px 2px #a25432, inset -2px -4px #54220f, 0 4px #160b0470;
  image-rendering: pixelated;
  color: #120e0a;
  text-shadow: none;
}
.paper {
  position: relative;
  width: 100%;
  height: 100%;
  border-radius: 10px 4px 16px 4px;
  background: linear-gradient(100deg, #fbeccd, #fff9ed 18%, #fffaf0 70%, #fcf0d4);
  box-shadow: inset 4px 2px #f3deb8, inset -4px -2px #edd6ae, 2px 2px #bca17e, 6px 4px #fff4d8, 8px 6px #a17b59;
}
.paper::before, .paper::after { content: ''; position: absolute }
.paper::before {
  inset: 16px auto 6px 4px;
  width: 6px;
  background:
    linear-gradient(transparent 2px, #a12814 2px 16px, transparent 16px) 0 0 / 4px 24px repeat-y,
    linear-gradient(#d75a35 4px, transparent 4px 14px, #d75a35 14px 18px, transparent 18px) 2px 0 / 4px 24px repeat-y;
}
.paper::after {
  bottom: 0;
  right: 0;
  width: 28px;
  height: 28px;
  background: linear-gradient(135deg, transparent 46%, #c6a983 46% 52%, #fffcef 52% 70%, #e4cda7 70%);
  border-bottom-right-radius: 16px;
}
.page-number, .page-text { position: absolute; left: 18px; width: 228px; line-height: 18px }
.page-number { top: 16px; text-align: right }
.page-text { top: 44px; white-space: pre-wrap }
.chapter { margin-bottom: 18px; color: #713314 }
.label, .turn {
  display: block;
  font: inherit;
  text-shadow: none;
  letter-spacing: inherit;
  cursor: pointer;
}
.label {
  margin-top: 18px;
  color: #086321;
  text-decoration: underline;
  text-underline-offset: 2px;
  text-align: left;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
  max-width: 100%;
}
.back { color: #1c4380 }
.turn { position: absolute; right: 26px; bottom: 4px; padding: 6px; color: #b39571 }
.turn.previous { left: 32px; right: auto; transform: scaleX(-1) }
.turn:is(:hover, :focus-visible) { color: #c05d0b }
.turn:is(:hover, :focus-visible) path + path { fill: #ffcf60 }
.stage .done { top: 392px; width: min(400px, 94%); margin: auto }
</style>
