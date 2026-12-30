<script setup>
import { computed, ref, nextTick, onMounted } from 'vue'
import ui from '../../../data/2.0.0/game-ui.json'
import GameTooltip from './GameTooltip.vue'
import { textWidth } from './layout.mjs'
import { cycleFocus, displayValue, mainOptions, sizeOptions, fraction, sliderValue } from './settings.mjs'

const props = defineProps({
  config: Object,
  viewport: Object,
  lang: String,
  autoFocus: { type: Boolean, default: true },
  initialSizes: { type: Boolean, default: false }
})
const emit = defineEmits(['change', 'close', 'page', 'inspect'])
const screen = ref()
const sizes = ref(props.initialSizes)
const hover = ref(null)
const dragging = ref(null)
const strings = computed(() => ui[props.lang])
const title = computed(() => sizes.value ? strings.value.padding.label : strings.value.title)
const options = computed(() => sizes.value ? sizeOptions(props.viewport) : mainOptions)
const layout = computed(() => ({
  '--title-y': (Math.floor(props.viewport.height / 4) - 16) * 2 + 'px',
  '--center-x': Math.floor(props.viewport.width / 2) * 2 + 'px'
}))

function caption(option) {
  const { key, label } = option
  const local = strings.value
  const name = local[label].label
  if (key === 'size') return name
  const value = displayValue(option, props.config[key])
  const text = typeof value === 'boolean' ? (value ? local.on : local.off) : value
  return name + (props.lang === 'zh' ? '：' : ': ') + text + (key === 'timeout' ? ' ' + local.seconds : '')
}

function captionStyle(option) {
  const overflow = textWidth(caption(option)) - 146
  if (overflow <= 0) return
  return { '--travel': -overflow * 2 + 'px', animationDuration: Math.max(overflow * 0.5, 3) + 's' }
}

function switchPage(value, shouldFocus = true) {
  sizes.value = value
  hover.value = null
  emit('page', value)
  nextTick(() => {
    if (!screen.value) return
    screen.value.scrollTop = 0
    if (shouldFocus) screen.value.focus({ preventScroll: true })
  })
}
function click(option) {
  emit('inspect', option.key)
  if (option.key === 'size') switchPage(true)
  else emit('change', option.key, !props.config[option.key])
}
function change(option, value) {
  emit('inspect', option.key)
  if (value !== props.config[option.key]) emit('change', option.key, value)
}
function showTip(event, option) {
  emit('inspect', option.key)
  const text = strings.value[option.label].tooltip
  if (!text || dragging.value || event.pointerType !== 'mouse') {
    hover.value = null
    return
  }
  const frame = screen.value.getBoundingClientRect()
  hover.value = {
    text,
    x: Math.floor((event.clientX - frame.left) / 2),
    y: Math.floor((event.clientY - frame.top) / 2),
    width: option.min == null ? 170 : Math.max(170, Math.floor(props.viewport.width / 2) - 43)
  }
}
function adjust(event, option) {
  const target = event.currentTarget.getBoundingClientRect()
  const position = (event.clientX - target.left - 8) / Math.max(1, target.width - 16)
  change(option, sliderValue(option, position))
}
function start(event, option) {
  if (event.button !== 0) return
  hover.value = null
  dragging.value = option.key
  event.currentTarget.setPointerCapture(event.pointerId)
  event.currentTarget.focus({ preventScroll: true })
  adjust(event, option)
}
function keyboard(event) {
  if (event.key === 'Tab') {
    event.preventDefault()
    cycleFocus(event)
    return
  }
  if (!['ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight'].includes(event.key)) return
  if (event.target.type === 'range' && ['ArrowLeft', 'ArrowRight'].includes(event.key)) return
  const widgets = [...screen.value.querySelectorAll('button, input[type="range"]')]
  const index = widgets.indexOf(event.target)
  const columns = screen.value.clientWidth < 620 ? 1 : 2
  const delta = { ArrowUp: -columns, ArrowDown: columns, ArrowLeft: -1, ArrowRight: 1 }[event.key]
  event.preventDefault()
  widgets[Math.min(widgets.length - 1, Math.max(0, index < 0 ? 0 : index + delta))]?.focus()
}
onMounted(() => {
  if (props.autoFocus) screen.value?.focus({ preventScroll: true })
})
defineExpose({ switchPage, sizes })
</script>

<template>
  <div ref="screen" class="game-screen settings-screen" :class="{ sizes }" :style="layout"
    tabindex="-1" role="dialog" aria-modal="true" :aria-label="title"
    @keydown="keyboard" @keydown.esc.stop.prevent="emit('close')" @pointerleave="hover = null">
    <div class="settings-body">
      <h3>{{ title }}</h3>
      <div class="widgets">
        <template v-for="option in options" :key="option.key">
          <button v-if="option.min == null" type="button" class="game-button" :data-option="option.key"
            :aria-pressed="option.key === 'size' ? undefined : displayValue(option, config[option.key])"
            :aria-description="strings[option.label].tooltip"
            @click="click(option)" @focus="emit('inspect', option.key)" @pointermove="showTip($event,option)" @pointerleave="hover = null">
            <span class="clip"><span :style="captionStyle(option)">{{ caption(option) }}</span></span>
          </button>
          <label v-else class="game-slider" :data-option="option.key"
            @pointermove="showTip($event,option)" @pointerleave="hover = null">
            <span class="game-thumb" :style="{ '--thumb-offset': Math.floor(fraction(option,config[option.key]) * 142) * 2 + 'px' }"></span>
            <span class="clip"><span :style="captionStyle(option)">{{ caption(option) }}</span></span>
            <input type="range" :aria-label="strings[option.label].label" :aria-description="strings[option.label].tooltip"
              :min="option.min" :max="option.max" :step="option.step" :value="config[option.key]"
              @focus="emit('inspect', option.key)"
              @input="change(option, Number($event.target.value))" @pointerdown.prevent="start($event,option)"
              @pointermove="dragging === option.key && adjust($event,option)" @lostpointercapture="dragging = null">
          </label>
        </template>
        <button type="button" class="game-button back" @click="sizes ? switchPage(false) : emit('close')">{{ strings.back }}</button>
      </div>
    </div>
    <GameTooltip v-if="hover" :active="hover" :notice="hover.text" :wrap-width="hover.width"
      :viewport="viewport" :lang="lang"/>
  </div>
</template>

<style scoped>
.settings-body { position: absolute; top: min(var(--title-y), 100% - 336px); left: calc(var(--center-x) - 308px); width: 616px }
h3 { height: 48px; font: inherit; color: #ffcccc; text-shadow: 2px 2px #3f3333 }
.widgets { display: grid; grid-template-columns: repeat(2, 300px); gap: 8px 16px }
.clip { position: relative; display: block; width: 100%; overflow: hidden; white-space: pre; line-height: 18px; padding-top: 2px }
.clip > span { display: block; width: max-content; min-width: 100%; animation: pan infinite alternate ease-in-out }
@keyframes pan { 0%,10% { transform: translateX(0) } 90%,100% { transform: translateX(var(--travel,0)) } }
input[type=range] {
  position: absolute;
  inset: -2px;
  width: calc(100% + 4px);
  height: 40px;
  margin: 0;
  opacity: 0;
  touch-action: none;
  cursor: ew-resize;
}
.sizes .back { grid-column: 1 / -1; justify-self: center }
@container (max-width: 619px) {
  .settings-body { position: absolute; inset: 0; width: auto; overflow-y: auto; padding: 8px; scrollbar-width: thin }
  .widgets { grid-template-columns: minmax(0,300px); justify-content: center; gap: 8px }
  .settings-body .game-button, .settings-body .game-slider { width: min(100%,300px) }
  .settings-body .back { position: sticky; bottom: 0 }
  h3 { height: 32px; line-height: 26px }
}
</style>
