<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import ChatInput from './ChatInput.vue'
import BookView from './BookView.vue'
import GameTooltip from './GameTooltip.vue'
import ViewConfirmation from './ViewConfirmation.vue'
import SettingsScreen from './SettingsScreen.vue'
import ui from '../../../data/2.0.0/game-ui.json'
import './game-screen.css'
import { wrapParts } from './layout.mjs'
import { snapshot } from './session.mjs'
import { cycleFocus } from './settings.mjs'

const props = defineProps({
  lang: String,
  current: Object,
  rows: Array,
  upload: String,
  pick: Boolean,
  initialSettings: { type: Boolean, default: false },
  autoFocusSettings: { type: Boolean, default: true }
})
const emit = defineEmits(['send', 'edit', 'attach', 'hint', 'failed', 'recall', 'setting', 'turn', 'inspect'])
const t = (zh, en) => props.lang === 'zh' ? zh : en
const book = computed(() => props.current.book)
const stage = ref()
const history = ref()
const input = ref()
const picker = ref()
const settingsScreen = ref()
const active = ref()
const open = ref(true)
const closedAt = ref(0)
const prompt = ref(false)
const settings = ref(props.initialSettings)
const settingsSizes = ref(false)
const settingsAutoFocus = ref(props.autoFocusSettings)
const modal = computed(() => prompt.value || settings.value)
const failed = ref(false)
const viewport = ref({ width: 460, height: 270 })
let observer
let restoringFocus = false
let previousDraft
let recalled = 0
let selection

// The chat component wraps at 320 GUI pixels before the 12-pixel margin.
// Preserve the original styled part on each continuation for pointer hits.
const lines = computed(() => {
  if (book.value) return []
  const width = Math.min(320, viewport.value.width - 12)
  const prefix = { text: '<' + t('玩家', 'Player') + '> ' }
  return props.rows.flatMap((row, i) => {
    const message = props.current.history[i]
    const parts = message.system ? row.parts : [prefix, ...row.parts]
    return wrapParts(parts, width).map(parts => ({
      parts, row: i, system: message.system, time: message.time
    }))
  }).slice(-100)
})
const pageSize = computed(() => Math.max(1, Math.min(open.value ? 20 : 10, Math.floor((viewport.value.height - 40) / 9))))
const image = computed(() => active.value?.image)
const warn = computed(() => !!image.value?.nsfw && !props.current.config.nsfw &&
  !props.current.permissions.has('confirm:' + image.value.url))
// Permission to skip the in-game warning is independent of visiting a third-party site.
const blocked = computed(() => warn.value || (image.value?.external &&
  !props.current.permissions.has('site:' + image.value.url)))
const timedOut = computed(() => failed.value === 'timeout' || (props.current.timeout && active.value?.row === 0))
const notice = computed(() => {
  if (image.value?.notice) return image.value.notice
  if (warn.value) return ui[props.lang].warning
  if (blocked.value) return t('点击图片名确认访问外部图站', 'Click to allow access to the external image site.')
  const limit = props.current.config.fileLimitMiB
  if (image.value?.local && image.value.src.size > limit * 1024 * 1024) {
    return t(`文件过大。接收上限为 ${limit} MiB。按 End 调整文件上限。`,
      `File too large. Your receive limit is ${limit} MiB. Press End to adjust the file limit.`)
  }
  if (!timedOut.value && !failed.value) return ''
  const reason = timedOut.value ? t('加载超时', 'Time Out') : t('图片加载失败', 'Image Loading Error')
  return reason + '\n' + t('按住 Ctrl 点击图片重试（macOS 使用 ⌘）', 'Ctrl-click the image to retry (⌘ on macOS).')
})

onMounted(() => {
  observer = new ResizeObserver(() => {
    viewport.value = { width: Math.floor(stage.value.clientWidth / 2), height: Math.floor(stage.value.clientHeight / 2) }
    scrollEnd()
  })
  observer.observe(stage.value)
  // Match the already-open chat screen without scrolling a deep link or
  // opening a phone's software keyboard on page load.
  if (document.activeElement === document.body && !location.hash && matchMedia('(pointer: fine)').matches) {
    input.value?.focus()
  }
})
onBeforeUnmount(() => observer?.disconnect())
watch(() => props.current, () => {
  settings.value = props.initialSettings
  settingsSizes.value = false
  settingsAutoFocus.value = props.autoFocusSettings
  open.value = true
  recalled = 0
  previousDraft = undefined
  close()
  nextTick(scrollEnd)
})
watch(() => lines.value.length, scrollEnd, { flush: 'post' })

function returnFocus() {
  const target = active.value.target
  prompt.value = false
  nextTick(() => {
    restoringFocus = true
    target.focus({ preventScroll: true })
    restoringFocus = false
  })
}
function close() {
  if (prompt.value) returnFocus()
  active.value = null
  failed.value = false
}
function show(target, event) {
  if (!open.value || !target || modal.value || restoringFocus) return
  if (active.value?.target !== target) {
    close()
    const row = Number(target.dataset.row)
    const part = Number(target.dataset.part)
    const img = props.rows[row]?.parts[part]
    if (!img?.src && !img?.notice) return
    active.value = { row, part, target, image: img, pinned: false }
    emit('hint', img.notice ? 'tooltip' : blocked.value ? 'blocked' : timedOut.value ? 'timeout' : 'preview')
  }
  const label = target.getBoundingClientRect()
  const frame = stage.value.getBoundingClientRect()
  const pointer = event?.pointerType === 'mouse'
  active.value.x = Math.floor(((pointer ? event.clientX : label.left + label.width / 2) - frame.left) / 2)
  active.value.y = Math.floor(((pointer ? event.clientY : label.top + label.height / 2) - frame.top) / 2)
}
function leave(event) {
  if (event.pointerType !== 'touch' && active.value?.target === event.currentTarget && !active.value.pinned && !prompt.value) close()
}
function openExample(index = 0) {
  const buttons = stage.value.querySelectorAll('.label')
  show(buttons[index === 0 ? buttons.length - 1 : index - 1])
}
function retry() {
  if (!active.value || (!timedOut.value && !failed.value)) openExample(1)
  props.current.timeout = false
  failed.value = false
  emit('hint', 'retried')
}
function allow() {
  if (!active.value) return
  const { url, external } = image.value
  if (warn.value) props.current.permissions.add('confirm:' + url)
  if (external) props.current.permissions.add('site:' + url)
  // Confirming only grants permission. A fresh hover initiates the request.
  close()
  emit('hint', 'allowed')
}
function requestConfirmation() {
  if (!active.value || !blocked.value) return
  prompt.value = true
  emit('hint', image.value.external ? 'external' : 'confirm')
}
function activate(event) {
  if (!open.value) {
    open.value = true
    nextTick(scrollEnd)
  }
  const touch = event.pointerType === 'touch'
  if (touch && active.value?.pinned && active.value.target === event.currentTarget) return close()
  show(event.currentTarget, event)
  if (blocked.value) requestConfirmation()
  else if ((timedOut.value || failed.value) && (event.ctrlKey || event.metaKey)) retry()
  else if (touch && active.value) active.value.pinned = true
}

// Restoring a screen synthesizes pointerenter under a stationary mouse.
// Only real motion, keyboard focus or a tap should start a preview.
const labelEvents = {
  pointermove: event => show(event.currentTarget, event),
  pointerleave: leave,
  focus: event => show(event.currentTarget),
  blur: leave,
  click: activate
}

function showSettings(sizes = false, shouldFocus = true) {
  if (props.upload) return
  if (prompt.value) close()
  if (settings.value) {
    settingsSizes.value = sizes
    settingsScreen.value?.switchPage(sizes, shouldFocus)
    return
  }
  close()
  selection = input.value?.selection()
  settingsSizes.value = sizes
  settingsAutoFocus.value = shouldFocus
  settings.value = true
  if (shouldFocus) nextTick(() => stage.value?.scrollIntoView({ block: 'nearest' }))
}
function hideSettings(shouldFocus = true) {
  settings.value = false
  settingsSizes.value = false
  if (!shouldFocus) return
  nextTick(() => {
    if (input.value && matchMedia('(pointer: fine)').matches) input.value.focus(...(selection ?? []))
    else stage.value?.focus({ preventScroll: true })
  })
}
function focus(offset) {
  if (modal.value) return
  open.value = true
  close()
  nextTick(() => book.value ? stage.value?.focus({ preventScroll: true }) : input.value?.focus(offset))
}
function dismiss() {
  if (settings.value) return hideSettings()
  if (prompt.value) return close()
  close()
  closedAt.value = Date.now()
  open.value = false
  recalled = 0
  previousDraft = undefined
  stage.value?.focus({ preventScroll: true })
  nextTick(scrollEnd)
}
function keydown(event) {
  if (modal.value || event.ctrlKey || event.altKey || event.metaKey || event.isComposing) return
  if (event.key === 'Tab' && open.value && !event.defaultPrevented) {
    event.preventDefault()
    cycleFocus(event)
    return
  }
  if (event.key === 'End' && !event.shiftKey) {
    event.preventDefault()
    showSettings()
    return
  }
  if (book.value) {
    const direction = { ArrowLeft: -1, PageUp: -1, ArrowRight: 1, PageDown: 1 }[event.key]
    if (open.value && direction) {
      event.preventDefault()
      stage.value.focus({ preventScroll: true })
      emit('turn', book.value.index + direction)
    } else if (!open.value && event.key === 'Enter') {
      event.preventDefault()
      focus()
    }
    return
  }
  if (event.target !== stage.value) return
  if (event.key.toLowerCase() === 't' || event.key === '/' || event.key === 'Enter') {
    event.preventDefault()
    if (event.key === '/' && !props.current.draft) emit('edit', '/')
    focus()
  }
}
function recall(direction) {
  const entries = []
  for (const msg of props.current.history) {
    if (msg.sent && entries.at(-1)?.raw !== msg.raw) entries.push(msg)
  }
  const next = Math.max(0, Math.min(entries.length, recalled - direction))
  if (next === recalled) return
  if (!recalled) previousDraft = snapshot(props.current)
  recalled = next
  const msg = recalled ? entries.at(-recalled) : previousDraft
  if (msg) emit('recall', msg.raw, msg.files)
}
function suggest(command) {
  recalled = 0
  previousDraft = undefined
  emit('recall', command)
}
function attach(files, source) {
  if (book.value || !files.length || modal.value) return
  const end = props.current.draft.length
  emit('attach', Array.from(files), ...(input.value?.selection() ?? [end, end]), source)
}
function paste(event) {
  if (event.clipboardData?.files.length && !modal.value) {
    event.preventDefault()
    attach(event.clipboardData.files, 'paste')
  }
}
function select(event) {
  attach(event.target.files, 'picker')
  event.target.value = ''
}
function scrollEnd() {
  if (history.value) history.value.scrollTop = history.value.scrollHeight
}
function scroll(count) {
  if (!open.value || modal.value || lines.value.length <= pageSize.value) return
  close()
  history.value.scrollTop -= count * 18
}
function wheel(event) {
  if (!open.value || modal.value || lines.value.length <= pageSize.value || !event.deltaY) return
  event.preventDefault()
  scroll(-Math.sign(event.deltaY) * (event.shiftKey ? 1 : 7))
}
defineExpose({ close, focus, openExample, retry, allow, scrollEnd, open, prompt, modal, settings, settingsSizes, viewport,
  showSettings, hideSettings, requestConfirmation, dismiss, pickFile: () => picker.value?.click() })
</script>

<template>
  <div ref="stage" class="stage" :class="{ closed: !open, reading: book }" tabindex="0"
    :aria-label="book ? t('成书，按左右方向键翻页', 'Written book. Use the arrow keys to turn pages') : t('游戏聊天，按 T 打开', 'Game chat. Press T to open')"
    @dragover.prevent @drop.prevent="attach($event.dataTransfer.files, 'drop')" @wheel="wheel"
    @paste="paste" @keydown="keydown">
    <template v-if="book">
      <BookView v-if="open" :inert="modal" :book="book" :lang="lang" :parts="rows[0].parts" :label-events="labelEvents"
        @turn="stage.focus({ preventScroll: true }); emit('turn', $event)" @done="dismiss" />
    </template>
    <div v-else class="screen" :inert="modal" @click.self="focus()">
      <div ref="history" class="history" role="log" :aria-label="t('聊天记录', 'Chat history')"
        :style="{ maxHeight: pageSize * 18 + 'px' }" @click.self="focus()">
        <div v-for="(line, i) in lines" :key="i" class="message" :class="{ system: line.system }"
          :style="!open && line.time ? { animationDelay: Math.min(0, line.time - closedAt) + 'ms' } : null"
          @click.self="focus()">
          <template v-for="part in line.parts" :key="part.index">
            <button v-if="part.src" class="label" :data-row="line.row" :data-part="part.index - 1"
              v-on="labelEvents">{{ part.text }}</button>
            <button v-else-if="part.suggestion" class="help-command" :aria-label="part.suggestion.trim()"
              @click="suggest(part.suggestion)">{{ part.text }}</button>
            <span v-else-if="part.success" class="success">{{ part.text }}</span>
            <template v-else>{{ part.text }}</template>
          </template>
        </div>
      </div>
      <div v-if="upload" class="upload" role="status">{{ upload }}</div>
      <input v-if="pick" ref="picker" type="file" accept="image/png,image/jpeg,image/gif,image/bmp,image/x-icon,image/webp"
        multiple hidden @change="select">
      <ChatInput v-if="open && !modal" ref="input" :current="current" :lang="lang"
        @focusin="close" @edit="emit('edit',$event)" @send="emit('send')" @recall="recall" @page="scroll($event * (pageSize - 1))"/>
    </div>
    <GameTooltip v-if="active && !modal" :key="active.row + '-' + active.part" :active="active"
      :viewport="viewport" :config="current.config" :lang="lang" :notice="notice"
      @failed="failed = $event || true; emit('failed')"/>
    <ViewConfirmation v-if="prompt" :image="image" :warn="warn" :viewport="viewport" :lang="lang"
      @cancel="close(); emit('hint','denied')" @accept="allow"/>
    <SettingsScreen v-if="settings" ref="settingsScreen" :viewport="viewport" :lang="lang" :config="current.config"
      :auto-focus="settingsAutoFocus" :initial-sizes="settingsSizes"
      @page="settingsSizes = $event" @inspect="emit('inspect', $event)"
      @change="(field, value) => emit('setting', field, value)" @close="hideSettings"/>
  </div>
</template>

<style scoped>
@font-face {
  font-family: 'ChatImage Latin';
  src: url('/media/chat-latin.woff') format('woff');
  font-display: swap;
  unicode-range: U+0020-007E;
}
@font-face {
  font-family: 'ChatImage Unicode';
  src: url('@fontsource/unifont/files/unifont-extra-400-normal.woff2') format('woff2');
  font-display: swap;
  ascent-override: 87.5%;
  descent-override: 12.5%;
}
.stage {
  position: relative;
  width: 100%;
  aspect-ratio: 920 / 540;
  min-height: 270px;
  overflow: hidden;
  isolation: isolate;
  container-type: inline-size;
  background: #3e5032 url('/media/birch-grove.webp') center bottom / cover no-repeat;
  color: #fbfbfb;
  font: 400 16px/16px 'ChatImage Latin', 'ChatImage Unicode', monospace;
  font-kerning: none;
  font-synthesis: none;
  letter-spacing: 2px;
  text-shadow: 2px 2px #3e3e3e;
  user-select: none;
}
.screen { position: absolute; inset: 0 }
.stage.reading { min-height: 446px }
@media (max-width: 900px) {
  .stage:has(.settings-screen) { min-height: min(72svh, 524px) }
}
.history {
  position: absolute;
  left: 0;
  bottom: 80px;
  width: min(664px,100%);
  scrollbar-width: none;
  overflow: hidden;
}
.message {
  display: flex;
  white-space: pre;
  background: rgb(0 0 0 / 49.8%);
  height: 18px;
  padding-left: 8px;
  align-items: flex-end;
  color: #fbfbfb;
}
.message.system { box-shadow: inset 4px 0 #d0d0d0 }
.upload {
  position: absolute;
  bottom: 128px;
  left: 50%;
  transform: translateX(-50%);
  width: max-content;
  max-width: calc(100% - 16px);
  text-align: center;
  background: rgb(0 0 0 / 45%);
  padding: 4px 6px;
  pointer-events: none;
}
.label, .help-command {
  flex: none;
  letter-spacing: inherit;
  font: inherit;
  color: #54fb54;
  text-shadow: 2px 2px #153e15;
  background: none;
  height: 18px;
  padding-top: 2px;
  cursor: default;
}
.help-command { color: #ffaa00; text-shadow: 2px 2px #3f2a00; cursor: pointer }
.success { color: #54fb54; text-shadow: 2px 2px #153e15 }
.label:focus-visible, .help-command:focus-visible { outline: 1px solid #fffa !important; outline-offset: -1px }
.closed .message { animation: chat-fade 10s linear both }
@keyframes chat-fade { 0%,90% { opacity: 1 } 95% { opacity: .25 } 100% { opacity: 0 } }
@media (prefers-reduced-motion:reduce) { .closed .message { animation: none } }
</style>
