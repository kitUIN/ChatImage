<script setup>
import { computed, nextTick, onMounted, ref, shallowRef, useId, watch } from 'vue'
import { commandParts, textWidth } from './layout.mjs'
import { complete, suggestions } from './commands.mjs'

const props = defineProps({ current: Object, lang: String })
const emit = defineEmits(['edit', 'send', 'recall', 'page'])
const field = ref()
const cursor = ref(0)
const scroll = ref(0)
const selected = ref(false)
const composing = ref(false)
const draft = computed(() => props.current.draft)
const runs = computed(() => commandParts(draft.value))
const atEnd = computed(() => cursor.value === draft.value.length && draft.value.length < 256)
const offset = computed(() => textWidth(draft.value.slice(0, cursor.value)) * 2 - scroll.value)
const listId = useId()
const menu = shallowRef(null)
const active = ref(0)
let cycle = false
let lastText = ''

const ghost = computed(() => {
  if (!menu.value?.options || !atEnd.value) return ''
  const word = menu.value.options[active.value]
  const token = draft.value.slice(menu.value.start)
  return word.startsWith(token) ? word.slice(token.length) : ''
})
const placement = computed(() => {
  const { start, options, usage } = menu.value
  const x = 6 + textWidth(draft.value.slice(0, start)) * 2 - scroll.value
  const width = options ? Math.max(...options.map(textWidth)) * 2 + 2 : textWidth(usage) * 2 + 4
  return { left: `clamp(6px, ${x}px, 100% - ${width + 6}px)`, width: width + 'px' }
})

function sync() {
  if (!field.value) return
  const { value, selectionStart, selectionEnd, scrollLeft } = field.value
  scroll.value = scrollLeft
  if (lastText === value && cursor.value === selectionStart && selected.value === (selectionStart !== selectionEnd)) return
  lastText = value
  cursor.value = selectionStart
  selected.value = selectionStart !== selectionEnd
  updateMenu()
}
function updateMenu() {
  active.value = 0
  cycle = false
  menu.value = !selected.value && !composing.value && document.activeElement === field.value
    ? suggestions(field.value.value, cursor.value) : null
}
function select(index) {
  const count = menu.value.options.length
  active.value = (index + count) % count
  cycle = false
}
function apply(index) {
  const result = complete(menu.value, index)
  active.value = index
  cycle = true
  // Programmatic edits keep the original alternatives until typing or moving
  // the caret changes the context. Only the committed literal enters the draft.
  lastText = result.text
  cursor.value = result.cursor
  field.value.value = result.text
  field.value.setSelectionRange(result.cursor, result.cursor)
  emit('edit', result.text)
  nextTick(sync)
}
function handleMenu(event) {
  const { key, shiftKey } = event
  if (event.altKey || event.ctrlKey || event.metaKey) return false
  if (!menu.value?.options) {
    if (key === 'Tab' && !shiftKey && !menu.value) updateMenu()
    return !!menu.value?.options
  }
  if (key === 'Escape') {
    menu.value = null
    event.stopPropagation()
  } else if (key === 'ArrowUp' || key === 'ArrowDown') {
    select(active.value + (key === 'ArrowUp' ? -1 : 1))
  } else if (key === 'Tab') {
    if (cycle) select(active.value + (shiftKey ? -1 : 1))
    apply(active.value)
  } else return false
  return true
}
function focus(position, end = position) {
  if (!field.value) return
  field.value.focus({ preventScroll: true })
  if (position != null) field.value.setSelectionRange(position, end)
  sync()
}
function selection() {
  return [field.value?.selectionStart ?? draft.value.length, field.value?.selectionEnd ?? draft.value.length]
}
function keydown(event) {
  // Tab belongs to command completion even when there is nothing to complete.
  if (event.key === 'Tab' && !event.ctrlKey && !event.altKey && !event.metaKey) event.preventDefault()
  if (event.isComposing || composing.value || event.keyCode === 229) {
    event.stopPropagation()
    return
  }
  sync()
  if (handleMenu(event)) {
    event.preventDefault()
    return
  }
  const action = {
    Enter: () => { if (!event.repeat) emit('send') },
    ArrowUp: () => emit('recall', -1),
    ArrowDown: () => emit('recall', 1),
    PageUp: () => emit('page', 1),
    PageDown: () => emit('page', -1)
  }[event.key]
  if (action) {
    event.preventDefault()
    action()
  }
}
watch(draft, () => nextTick(sync))
watch(() => props.current, () => { menu.value = null })
onMounted(() => {
  field.value.setSelectionRange(draft.value.length, draft.value.length)
  sync()
})
defineExpose({ focus, selection })
</script>

<template>
  <div class="chat-input">
    <div v-if="menu?.options" :id="listId" class="suggestions" role="listbox" :style="placement"
      :aria-label="lang === 'zh' ? '命令候选' : 'Command suggestions'" @pointerdown.prevent>
      <div v-for="(option, i) in menu.options" :id="listId + '-' + i" :key="option" role="option"
        :aria-selected="i === active" @pointermove="select(i)" @click="apply(i)">{{ option }}</div>
    </div>
    <div v-else-if="menu?.usage" :id="listId" class="suggestions usage" :style="placement" role="status">{{ menu.usage }}</div>
    <div class="composer">
      <div class="mirror" aria-hidden="true" :style="{ transform: 'translateX(' + -scroll + 'px)' }">
        <span v-for="(run, i) in runs" :key="i" :style="{ color: run.color }">{{ run.text }}</span><span v-if="ghost" class="ghost">{{ ghost }}</span>
      </div>
      <span v-if="!selected && !composing" class="caret" :class="{ end: atEnd }"
        :style="{ left: offset + (atEnd && cursor ? 2 : 0) + 'px' }" aria-hidden="true">{{ atEnd ? '_' : '' }}</span>
      <input ref="field" type="text" autocomplete="off" spellcheck="false" autocapitalize="off"
        role="combobox" aria-autocomplete="both" :aria-expanded="!!menu?.options"
        :aria-controls="menu?.options ? listId : undefined" :aria-describedby="menu?.usage ? listId : undefined"
        :aria-activedescendant="menu?.options ? listId + '-' + active : undefined"
        maxlength="256" :value="draft" :aria-label="lang === 'zh' ? '聊天输入栏' : 'Chat input'"
        @keydown="keydown" @input="emit('edit', $event.target.value); sync()" @scroll="sync"
        @select="sync" @selectionchange="sync" @keyup="sync" @click="sync" @focus="sync(); updateMenu()" @blur="menu = null"
        @compositionstart="composing = true; menu = null" @compositionend="composing = false; sync(); updateMenu()">
    </div>
  </div>
</template>

<style scoped>
.suggestions {
  position: absolute;
  bottom: 30px;
  z-index: 2;
  color: #aaa;
  background: #000000d0;
  white-space: pre;
  text-shadow: 2px 2px #2a2a2a;
}
.suggestions [role=option], .usage { height: 24px; padding: 4px 0 0 2px }
.suggestions [aria-selected=true] { color: #ffff00; text-shadow: 2px 2px #3f3f00 }
.usage { pointer-events: none }
.ghost { color: #808080; text-shadow: 2px 2px #202020 }
.composer {
  position: absolute;
  bottom: 4px;
  left: 4px;
  right: 4px;
  height: 24px;
  padding: 4px;
  overflow: hidden;
  background: rgb(0 0 0 / 50%);
  color: #e0e0e0;
  line-height: 16px;
}
.mirror {
  width: max-content;
  white-space: pre;
  pointer-events: none;
  text-shadow: 2px 2px #373737;
}
input[type=text] {
  position: absolute;
  inset: 0 4px;
  width: calc(100% - 8px);
  height: 100%;
  padding: 0;
  border: none;
  outline: none !important;
  background: transparent;
  color: transparent;
  caret-color: transparent;
  text-shadow: none;
  letter-spacing: inherit;
  font: inherit;
}
input::selection { background: #2931cea8; color: #fff }
.caret {
  position: absolute;
  top: 2px;
  margin-left: 4px;
  width: 2px;
  height: 22px;
  pointer-events: none;
  background: #d0d0d0;
  animation: blink 600ms steps(1, end) infinite;
}
.caret.end { top: 4px; background: none; width: auto }
@keyframes blink { 50% { visibility: hidden } }
</style>
