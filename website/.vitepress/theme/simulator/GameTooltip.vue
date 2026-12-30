<script setup>
import { computed, ref } from 'vue'
import { wrapText, textWidth } from './layout.mjs'
import { imageBox, textBox } from './tooltip.mjs'
import PreviewMedia from './PreviewMedia.vue'

const props = defineProps({
  viewport: Object, active: Object, config: Object, notice: String, lang: String, wrapWidth: Number
})
const emit = defineEmits(['failed'])
const size = ref(null)
const lines = computed(() => {
  const width = props.viewport.width
  const max = Math.min(width - 12, props.wrapWidth ?? Math.max(Math.floor(width / 2), 200))
  const message = props.notice || (props.lang === 'zh' ? '图片加载中...' : 'Image Loading...')
  const wrapped = wrapText(message, max)
  // A pasted, non-image show_text can be much taller than the game window.
  const limit = Math.max(1, Math.floor((props.viewport.height - 10) / 10))
  return wrapped.length > limit ? [...wrapped.slice(0, limit - 1), '...'] : wrapped
})
const style = computed(() => {
  const { viewport, active, config } = props
  const box = size.value && !props.notice
    ? imageBox(viewport, active, size.value, config)
    : textBox(viewport, active, Math.max(...lines.value.map(textWidth)), lines.value.length)
  return {
    left: 2 * box.x + 'px', top: 2 * box.y + 'px', padding: box.padding.map(n => n * 2 + 'px').join(' '),
    '--preview-width': 2 * box.width + 'px', '--preview-height': 2 * box.height + 'px'
  }
})
</script>

<template>
  <div role="tooltip" class="popup" :style="style">
    <div v-if="notice || !size" class="notice">
      <div v-for="(line,i) in lines" :key="i">{{ line }}</div>
    </div>
    <PreviewMedia v-if="!notice" v-show="size" :image="active.image" :gif-rate="config.gifRate" :timeout="config.timeout"
      :file-limit-mib="config.fileLimitMiB"
      @ready="size = $event" @error="emit('failed', $event)"/>
  </div>
</template>

<style scoped>
.popup {
  position: absolute;
  text-align: left;
  pointer-events: none;
  z-index: 3;
  background: #100010f0;
  clip-path: polygon(2px 0, calc(100% - 2px) 0, calc(100% - 2px) 2px, 100% 2px,
    100% calc(100% - 2px), calc(100% - 2px) calc(100% - 2px), calc(100% - 2px) 100%,
    2px 100%, 2px calc(100% - 2px), 0 calc(100% - 2px), 0 2px, 2px 2px);
}
.popup::before {
  content: '';
  position: absolute;
  inset: 2px;
  border: 2px solid;
  border-image: linear-gradient(#5000ff50, #28007f50) 1;
}
.notice { width: var(--preview-width); height: var(--preview-height); white-space: pre }
.notice > div { height: 20px }
.notice > div:first-child { height: 24px }
</style>
