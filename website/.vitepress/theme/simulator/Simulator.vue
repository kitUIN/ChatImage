<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vitepress'
import { ArrowRight, BookOpen, Braces, ChevronUp, CodeXml, ImagePlus, Lightbulb, Monitor, Play, RotateCcw, Settings, Square } from '@lucide/vue'
import { cabin, samples } from '../../../scenarios/index.mjs'
import { commandUsages } from './commands.mjs'
import { parseHover, parseMessage } from './message.mjs'
import { defaultLimitMiB, fileLimit, formatRate, playbackRate } from './settings.mjs'
import { initial, session, dimensions, snapshot, insertFiles, copyToPlayground, saveSetting, uploadLimitMiB, publishAttachments } from './session.mjs'
import ChatWindow from './ChatWindow.vue'
import BookEditor from './BookEditor.vue'
import Generator from './Generator.vue'

const props = defineProps({ lang: String, version: String, scenario: Object, playgroundUrl: String })
const router = useRouter()
const t = (zh, en) => props.lang === 'zh' ? zh : en
const id = computed(() => props.scenario.id)
const example = computed(() => props.scenario[props.lang])
const has = item => props.scenario.controls.includes(item)
const key = computed(() => [props.version, props.lang, id.value].join('/'))
const load = reset => session(key.value, props.scenario, props.lang, reset)
const live = ref(load(false))
const demo = ref(null)
const current = computed(() => demo.value || live.value)
const config = computed(() => current.value.config)
function parse(msg) {
  if (msg.system) return { parts: msg.reply ?? [{ text: msg.raw }] }
  return parseMessage(msg.published ?? msg, { ...config.value, label: t('图片', 'Image') })
}
const book = computed(() => current.value.book)
const page = computed(() => book.value?.pages[book.value.index])
const rows = computed(() => {
  if (!book.value) return current.value.history.map(parse)
  const parts = [parseHover(page.value)]
  if (book.value.index > 0) parts.push({ text: t('返回首页', 'Back to page 1'), notice: t('翻到第 1 页', 'Go to page 1') })
  return [{ parts }]
})
const originals = computed(() => current.value.history.filter(msg => !msg.system || msg.sent))
const chat = ref()
const raw = ref(false)
const generator = ref(false)
const hint = ref('')
const instruction = computed(() => {
  if (chat.value?.settings) return t('改动立即应用到本版本的模拟器。点“返回”或按 Esc 退出设置。',
    'Changes apply to this version’s simulator immediately. Use Back or press Esc to exit.')
  if (book.value && chat.value?.open === false) return t('点“打开成书”或在画面中按 Enter 回到刚才的书页。',
    'Click Open book or press Enter with the game focused to return to your page.')
  return hint.value || example.value.hint
})
const upload = ref('')
const failed = ref(false)
let uploadTimer, demoTimer
const paddingKeys = ['paddingLeft', 'paddingRight', 'paddingTop', 'paddingBottom']
const uniform = computed(() => paddingKeys.every(k => config.value[k] === config.value.paddingLeft))
function changeSetting(field, value) {
  config.value[field] = value
  current.value.dirty = true
  if (!demo.value) saveSetting(props.version, field, value)
  hint.value = t('设置已应用到本版本的模拟器，刷新页面后恢复。', 'Applied to this version’s simulator until you refresh the page.')
}
function setPadding(value) {
  for (const key of paddingKeys) config.value[key] = value
}

function guide(event) {
  const hints = {
    tooltip: t('这是普通文字提示。只有一条完整的 CICode 才会显示图片。', 'This is a text tooltip. Only a single complete CICode shows an image.'),
    blocked: t('点击图片名查看提示。确认前不会请求图片。', 'Click the label. The image loads only after you allow it.'),
    preview: id.value === 'cicode' ? t('把名称改成“我的家”，按回车对照两条消息。', 'Change the name to Home and press Enter to compare messages.')
      : t('移开鼠标收起预览。触屏可再点一次。', 'Move away to close the preview. On touch, tap again.'),
    confirm: t('核对图片地址，选择“是”允许查看，选择“否”取消。', 'Check the address. Choose Yes to allow viewing or No to cancel.'),
    external: t('允许后再次悬停时，浏览器会访问上面显示的外部地址。', 'If you allow it, your browser will contact the address shown above on the next hover.'),
    denied: t('未允许查看。再次悬停仍会显示提示。', 'Permission declined. Hover again to see the warning.'),
    allowed: t('已允许查看。再次悬停或点按图片名加载图片。', 'Allowed. Hover over or tap the label again to load the image.'),
    timeout: has('retry') ? t('按住 Ctrl 或 ⌘ 点击图片名，也可以使用上方的重试按钮。', 'Ctrl-click or ⌘-click the label, or use Retry above.')
      : t('按住 Ctrl 或 ⌘ 点击图片名重试。', 'Ctrl-click or ⌘-click the label to retry.'),
    retried: t('已重试。移开再悬停即可查看。', 'Retried. Hover again to see the preview.'),
    sent: t('按 T 重新打开聊天，悬停绿色图片名查看。触屏可直接点按。', 'Press T to reopen chat and hover over a green label, or tap it on touch.'),
    text: t('消息按原文显示。试试完整的图片码或带扩展名的链接。', 'Shown as plain text. Try a complete image code or an image URL with an extension.'),
    command: t('输入 /chatimage help 查看可用命令。', 'Use /chatimage help to see the available commands.'),
    help: t('点击金色命令即可填入聊天栏。', 'Click a gold command to put it in chat.'),
    reload: t('模拟重载完成。已按当前场景的设置重新显示聊天记录。', 'Simulated reload complete. Chat history now uses the current scene settings.'),
    incomplete: t('图片码缺少结束括号，请补齐后重发。', 'Add the missing closing brackets and try again.'),
    missing: t('缺少必填的 url 参数，请补充地址。', 'The required url parameter is missing. Add an address.'),
    duplicate: t('每个图片码只能有一个 url。', 'Use just one url per image code.'),
    invalid: t('请检查图片码中每个 key=value 字段。', 'Check each key=value field.'),
    boolean: t('nsfw 只接受 true 或 false。', 'Use true or false for nsfw.'),
    address: t('请使用有效的 HTTP(S) 地址。本地图片请通过选图或拖入添加。', 'Use a valid HTTP(S) URL. Choose or drop a file for local images.')
  }
  hint.value = hints[event]
}

function record(state, msg) {
  state.history.push({ ...msg, time: Date.now() })
  if (state.history.length > 100) state.history.shift()
}
function system(raw, uploading = false) {
  record(current.value, { raw, system: true, uploading })
}
function commandReply(command) {
  if (command === 'reload') return [{ text: t('重载配置文件成功', 'Reload Config Success'), success: true }]
  const descriptions = {
    help: t('ChatImage 帮助', 'ChatImage help'),
    send: t('使用显示名称与Url发送CICode', 'Send CICode with display name and url'),
    url: t('使用Url发送CICode(使用默认显示名称)', 'Send CICode with url (use default display name)'),
    reload: t('重载配置文件', 'Reload Config')
  }
  return Object.entries(descriptions).map(([key, description], index) => {
    const args = commandUsages[key]
    const suggestion = '/chatimage ' + key + (args ? ' ' : '')
    return { suggestion, text: (index ? '\n' : '') + (suggestion + args).padEnd(35) + description }
  })
}
function abortUpload(announce = true) {
  clearTimeout(uploadTimer)
  if (upload.value && announce) {
    hint.value = t('已取消上传，草稿已保留。', 'Upload cancelled. Your draft is still here.')
    system(hint.value)
  }
  upload.value = ''
}
function edit(text) {
  abortUpload()
  chat.value?.close()
  current.value.dirty = true
  current.value.draft = text
  for (const token of current.value.files.keys()) {
    if (!text.includes(token)) current.value.files.delete(token)
  }
  hint.value = text.startsWith('/')
    ? t('用 ↑ ↓ 预选，Tab 补全，空格进入下一项。按回车试发。', 'Select with ↑ ↓, complete with Tab and press Space for the next argument. Enter submits.')
    : t('按回车或点“发送”试发这条消息。', 'Press Enter or click Send to try this message.')
}
function submit() {
  if (upload.value || !current.value.draft.trim() || chat.value?.prompt) return
  chat.value?.close()
  if (current.value.draft.length > 256) {
    hint.value = t('聊天内容超过 256 个字符，请缩短后再发送。', 'Shorten your message to 256 characters before sending.')
    return
  }
  const state = current.value
  const msg = snapshot(state)
  const command = /^\/chatimage +(help|reload) *$/.exec(msg.raw)?.[1]
  // Keep the submitted text for ↑/↓. Only the local system response appears
  // in chat. Adding it also recomputes all prior rows with the live settings.
  if (command) {
    msg.system = true
    msg.reply = commandReply(command)
  }
  const { parts, problem } = parse(msg)
  const sent = () => {
    upload.value = ''
    record(state, { ...msg, sent: true })
    state.dirty = true
    if (!problem) {
      state.draft = ''
      state.files.clear()
      if (!demo.value) chat.value?.dismiss()
    }
    guide(command || problem || (parts.some(p => p.src) ? 'sent' : 'text'))
  }
  if (!parts.some(p => p.local)) return sent()
  if (config.value.server === 'off') {
    system(t('服务器不支持 ChatImage V2，图片未发送', 'This server does not support ChatImage V2. Images were not sent.'))
    hint.value = t('服务器不支持 ChatImage V2，图片未发送。草稿已保留，切回支持 V2 后重试。',
      'This server has no V2 support. Nothing was sent. Your draft is intact. Enable V2 and retry.')
    return
  }
  const limit = uploadLimitMiB(config.value)
  if (parts.some(p => p.local && p.src.size > limit * 1024 * 1024)) {
    hint.value = t(`文件过大。本次上传上限为 ${limit} MiB，草稿已保留。`,
      `File too large. The upload limit is ${limit} MiB per file. Your draft is intact.`)
    system(hint.value)
    return
  }
  upload.value = t('图片上传中，按 Esc 取消', 'Uploading images. Press Esc to cancel.')
  system(upload.value, true)
  hint.value = upload.value
  uploadTimer = setTimeout(() => {
    msg.published = publishAttachments(msg)
    hint.value = t('模拟服务器已确认 STORED', 'Simulated server confirmed STORED')
    uploadTimer = setTimeout(sent, 460)
  }, 720)
}
function attach(files, from, to, source = 'drop') {
  if (source === 'drop' && !config.value.dragImage) {
    hint.value = t('拖入文件检测已关闭。按 End 重新开启，或改用选图和粘贴。', 'Drag File Detection is off. Press End to enable it, choose a file or paste an image.')
    return
  }
  if (files.some(f => f.size > fileLimit.max * 1024 * 1024 || !/^image\/(png|jpeg|gif|webp|bmp|x-icon|vnd.microsoft.icon)$/i.test(f.type))) {
    hint.value = t('请选用 16 MiB 以内的 PNG、JPEG、GIF、WebP、BMP 或 ICO 图片。', 'Select PNG, JPEG, GIF, WebP, BMP or ICO files up to 16 MiB each.')
    return
  }
  const state = current.value
  if (state.draft === example.value.draft && example.value.token) {
    from = state.draft.indexOf('[[CICode,')
    to = state.draft.length
  } else if (state.draft === example.value.draft && id.value === 'gif') {
    from = 0
    to = state.draft.length
  }
  const cursor = insertFiles(state, files, from, to, source)
  if (cursor == null) {
    hint.value = t('请缩短草稿或减少图片。发图命令一次只能插入一张图。', 'Shorten the draft or add fewer images. Commands take one image at a time.')
    return
  }
  edit(state.draft)
  nextTick(() => chat.value?.focus(cursor))
}
function insert(text, files = new Map()) {
  edit(text)
  current.value.files = new Map(files)
  nextTick(() => chat.value?.focus(text.length))
}
function sample() {
  const { token, draft } = example.value
  if (!token) return insert(cabin)
  insert(draft, [[token, samples.get(cabin)]])
}
function useSiteSample() {
  failed.value = false
  if (!book.value) return insert(cabin)
  page.value.hover = example.value.pages[book.value.index].hover
  editBook()
}
function editBook() {
  chat.value.close()
  current.value.dirty = true
  failed.value = false
  hint.value = ''
}
function turnPage(index) {
  if (index < 0 || index >= book.value.pages.length) return
  chat.value.close()
  book.value.index = index
  failed.value = false
  hint.value = ''
}
function server(mode) {
  abortUpload()
  config.value.server = mode
  if (!current.value.draft && example.value.token) sample()
  hint.value = mode !== 'off' ? t('现在可重新发送本地图片。', 'You can now resend local images.')
    : t('按回车试发本地图片。网络图片仍可用。', 'Press Enter to try a local image. Image URLs still work.')
}
function detect(kind) {
  chat.value.close()
  hint.value = config.value[kind]
    ? t('已开启识别。历史消息也会重新显示。', 'Detection is on, including past messages.')
    : t('已关闭识别。对照聊天中保留的原文。', 'Detection is off. Compare the original chat text.')
}
function failure() {
  failed.value = true
  hint.value = t('加载失败。请检查地址、图片大小和网站访问限制。外部 GIF 还需允许跨域读取。', 'Check the URL, image size and site restrictions. External GIFs also require CORS access.')
}
async function copy(text) {
  const original = key.value
  try {
    await navigator.clipboard.writeText(text)
    if (original === key.value) hint.value = t('已复制。', 'Copied.')
  } catch {
    if (original === key.value) hint.value = t('浏览器未允许复制，请手动选择文本复制。', 'Clipboard unavailable. Select and copy the text manually.')
  }
}
function takeAlong() {
  const target = [props.version, props.lang, 'playground'].join('/')
  if (copyToPlayground(target, current.value, () => window.confirm(t('用当前示例替换自由试验中的内容？', 'Replace your current playground session?')))) {
    router.go(props.playgroundUrl)
  }
}

// Replays run against a disposable session, with no references to the user's files.
function stopDemo() {
  if (!demo.value) return
  clearTimeout(demoTimer)
  abortUpload()
  chat.value.close()
  demo.value = null
  hint.value = ''
  nextTick(() => chat.value?.scrollEnd())
}
function replay() {
  if (demo.value) return stopDemo()
  chat.value.close()
  abortUpload()
  hint.value = ''
  demo.value = initial(props.scenario, props.lang)
  const steps = [...props.scenario.steps]
  function advance() {
    const step = steps.shift()
    if (!step) return stopDemo()
    const state = demo.value
    switch (step) {
      case 'send': submit(); break
      case 'preview': chat.value.openExample(['preview', 'playground', 'book'].includes(id.value) ? 1 : 0); break
      case 'nextPage': turnPage(book.value.index + 1); break
      case 'firstPage': turnPage(0); break
      case 'nextImage': chat.value.openExample(2); break
      case 'retry': chat.value.retry(); break
      case 'prompt': chat.value.requestConfirmation(); break
      case 'deny': chat.value.close(); guide('denied'); break
      case 'confirm': chat.value.allow(); break
      case 'rename': edit(state.draft.replace(/name=[^,\]]+/, 'name=' + example.value.rename)); break
      case 'mix': edit(example.value.mix); break
      case 'defaultName': edit('/chatimage url ' + cabin); break
      case 'noV2': server('off'); break
      case 'hideLinks': case 'showLinks': config.value.links = step === 'showLinks'; detect('links'); break
      case 'hideCq': case 'showCq': config.value.cq = step === 'showCq'; detect('cq'); break
      case 'slow': config.value.gifRate = 0.5; break
      case 'fast': config.value.gifRate = 2; break
      case 'normal': config.value.gifRate = 1; break
      case 'shrink': config.value.width = 60; break
      case 'resize': Object.assign(config.value, dimensions); break
    }
    demoTimer = setTimeout(advance, step === 'send' ? 1850 : 1550)
  }
  demoTimer = setTimeout(advance, 500)
}
function interact(event) {
  if (demo.value && !event.target.closest('.replay')) stopDemo()
}
function shortcut(event) {
  if (event.key === 'End' && !event.defaultPrevented && event.target === document.body &&
      !event.shiftKey && !event.ctrlKey && !event.metaKey && !event.altKey && !chat.value?.modal) {
    const rect = chat.value?.$el.getBoundingClientRect()
    if (rect && rect.top < innerHeight && rect.bottom > 0) {
      event.preventDefault()
      stopDemo()
      nextTick(() => chat.value?.showSettings())
    }
    return
  }
  if (event.key !== 'Escape') return
  if (chat.value?.settings) return chat.value.hideSettings()
  if (demo.value) return stopDemo()
  if (upload.value) return abortUpload()
  if (chat.value?.prompt || (!book.value && event.target.closest('.label'))) return chat.value?.close()
  if (event.target.closest('.stage')) chat.value?.dismiss()
  else chat.value?.close()
}
function reset() {
  if (live.value.dirty && !window.confirm(t('恢复示例会清除本场景的输入和记录，继续吗？', 'Reset this scene and discard your input and messages?'))) return
  leave()
  live.value = load(true)
  applyStep()
}
function leave() {
  stopDemo()
  abortUpload(false)
  chat.value?.close()
  hint.value = ''
  raw.value = generator.value = failed.value = false
}
function applyStep() {
  if (id.value === 'local-images' && window.location.hash === '#no-v2') server('off')
  if (id.value === 'playground' && window.location.hash === '#game-settings') chat.value?.showSettings()
}
watch(key, () => {
  leave()
  live.value = load(false)
  nextTick(() => {
    applyStep()
    chat.value?.scrollEnd()
  })
})
onMounted(() => {
  applyStep()
  window.addEventListener('hashchange', applyStep)
  window.addEventListener('keydown', shortcut)
})
onBeforeUnmount(() => {
  leave()
  window.removeEventListener('hashchange', applyStep)
  window.removeEventListener('keydown', shortcut)
})
</script>

<template>
  <section class="simulator" :aria-label="book ? t('成书模拟器', 'Written book simulator') : t('聊天模拟器', 'Chat simulator')" @pointerdown.capture="interact"
    @keydown.capture="interact" @paste.capture="interact" @drop.capture="interact">
    <div class="desktop-only-notice" role="note">
      <div class="desktop-only-icon" aria-hidden="true"><Monitor :size="22"/></div>
      <div>
        <strong>{{ book ? t('成书模拟器仅支持电脑端展示', 'Written book simulator is desktop-only') : t('聊天模拟器仅支持电脑端展示', 'Chat simulator is desktop-only') }}</strong>
        <p>{{ t('请在电脑端或更宽屏幕打开本页体验悬停预览。下方已提供完整的操作步骤与示例。', 'Open this page on a desktop or wider screen to try hover previews. Full text steps and examples remain available below.') }}</p>
      </div>
    </div>
    <div class="workbench">
      <div class="controls" :inert="chat?.modal" @change="current.dirty = true">
        <button v-if="book" :aria-expanded="raw" @click="raw = !raw">
          <CodeXml :size="15"/>{{ t('编辑书页', 'Edit page') }}</button>
        <label v-if="has('links')"><input type="checkbox" v-model="config.links" @change="detect('links')">
          {{ t('链接识别', 'Detect image URLs') }}</label>
        <label v-if="has('cq')"><input type="checkbox" v-model="config.cq" @change="detect('cq')">
          {{ t('CQCode 识别', 'Detect CQCode') }}</label>
        <label v-if="has('server')" class="select-field">{{ t('模拟服务器', 'Server') }}
          <select class="ui-select" :aria-label="t('模拟服务器', 'Server')" :value="config.server" @change="server($event.target.value)">
            <option value="on">{{ t('支持 V2', 'V2 enabled') }} · {{ defaultLimitMiB }} MiB</option>
            <option value="local">{{ t('单人世界', 'Local world') }} · {{ config.fileLimitMiB }} MiB</option>
            <option value="off">{{ t('无 V2 支持', 'No V2 support') }}</option>
          </select>
        </label>
        <button v-if="has('sample')" @click="sample">{{ t('插入样图', 'Insert sample') }}</button>
        <template v-if="has('command')">
          <button @click="insert('/')">{{ t('试试 / 补全', 'Try / completion') }}</button>
          <button @click="insert('/chatimage url ' + cabin)">{{ t('试试', 'Try') }} /chatimage url</button>
        </template>
        <button v-if="has('permission') || current.permissions.size" @click="current.permissions.clear(); chat.close(); hint = ''">
          {{ t('重置许可', 'Reset permissions') }}</button>
        <button v-if="has('retry')" @click="chat.retry()">{{ t('重试', 'Retry') }}</button>
        <button v-if="has('generator')" :aria-expanded="generator" @click="generator = !generator">
          <Braces :size="15" /> CICode {{ t('生成器', 'generator') }} <ChevronUp v-if="generator" :size="15" /></button>
        <template v-if="has('gifRate')">
          <label class="range-field">{{ t('动图倍速', 'Playback rate') }} <input type="range" :min="playbackRate.min"
            :max="playbackRate.max" :step="playbackRate.step" v-model.number="config.gifRate">
            <output>{{ formatRate(config.gifRate) }}</output></label>
          <button @click="config.gifRate = 1">{{ t('恢复原速', 'Original speed') }}</button>
        </template>
        <template v-if="has('size')">
          <label v-for="(name, field) in { width: t('宽', 'Width'), height: t('高', 'Height') }" :key="field" class="range-field">
            {{ name }} <input type="range" min="1" :max="chat?.viewport[field] ?? 200" v-model.number="config[field]">
            <output>{{ config[field] }}</output></label>
          <label class="range-field">{{ t('边距', 'Padding') }}
            <input type="range" min="0" :max="Math.floor((chat?.viewport.height ?? 270) / 2)"
              :value="config.paddingLeft" @input="setPadding(Number($event.target.value))">
            <output>{{ uniform ? config.paddingLeft : '—' }}</output></label>
          <button @click="Object.assign(config, dimensions)">{{ t('默认值', 'Defaults') }}</button>
        </template>
        <button v-if="has('clear')" @click="chat.close(); current.history = []; current.dirty = true; hint = ''">{{ t('清空历史', 'Clear history') }}</button>
        <div class="input-tools">
          <button class="settings-trigger" :disabled="!!upload" aria-haspopup="dialog" aria-keyshortcuts="End" @click="chat.showSettings()">
            <Settings :size="15"/>{{ t('设置', 'Settings') }} <kbd>End</kbd>
          </button>
          <button v-if="has('file')" class="select-file" @click="chat.pickFile()"><ImagePlus :size="15"/>{{ t('选择图片', 'Choose image') }}</button>
          <button v-if="book" class="reopen" @click="chat.open ? chat.dismiss() : chat.focus()">
            <BookOpen :size="15"/>{{ chat?.open === false ? t('打开成书', 'Open book') : t('合上成书', 'Close book') }}
          </button>
          <button v-else-if="chat && !chat.open" class="reopen" @click="chat.focus()">{{ t('打开聊天', 'Open chat') }} <kbd>T</kbd></button>
          <button v-else class="send" :disabled="!!upload || !current.draft.trim()" @click="submit">{{ t('发送', 'Send') }} <kbd>↵</kbd></button>
        </div>
      </div>
      <BookEditor v-if="book && raw" :inert="chat?.modal" :lang="lang" :page="page" :image="rows[0].parts[0]"
        @edit="editBook" />
      <ChatWindow ref="chat" :lang="lang" :current="current" :rows="rows" :upload="upload"
        :pick="has('file')" @send="submit" @edit="edit" @recall="insert" @attach="attach" @hint="guide" @failed="failure"
        @setting="changeSetting" @turn="turnPage" />
      <div class="hint" role="status"><Lightbulb :size="16" />
        <span>{{ instruction }}</span>
        <button v-if="failed && !chat?.modal" @click="useSiteSample">{{ t('换用站内样图', 'Use site sample') }}</button>
      </div>
      <div class="actions" :inert="chat?.modal && !demo">
        <button class="replay" @click="replay">
          <template v-if="demo"><Square :size="14" /> {{ t('停止演示', 'Stop demo') }}</template>
          <template v-else><Play :size="14" /> {{ t('重播演示', 'Replay demo') }}</template>
        </button>
        <button @click="reset"><RotateCcw :size="14" /> {{ t('恢复示例', 'Reset example') }}</button>
        <button v-if="!book" :aria-expanded="raw" @click="raw = !raw"><CodeXml :size="15" /> {{ t('查看原文', 'View source') }}</button>
        <button v-if="!book && playgroundUrl && id !== 'playground'" class="carry" @click="takeAlong">
          {{ t('带入自由试验', 'Try in playground') }} <ArrowRight :size="14" /></button>
      </div>
      <Generator v-if="generator" :inert="chat?.modal" :lang="lang" :fields="current.generator" @input="current.dirty = true" @insert="insert" @copy="copy" />
      <div class="raw" v-if="raw && !book" :inert="chat?.modal">
        <div v-for="(msg, i) in [...originals, ...(current.draft ? [snapshot(current)] : [])]" :key="i">
          <code>{{ msg.published?.raw ?? msg.raw }}</code>
          <button @click="copy(msg.published?.raw ?? msg.raw)">{{ t('复制', 'Copy') }}</button>
          <button @click="insert(msg.raw, msg.files)">{{ t('编辑', 'Edit') }}</button>
        </div>
        <span v-if="!originals.length && !current.draft">{{ t('暂无消息。', 'No messages yet.') }}</span>
      </div>
    </div>
    <p v-if="book" class="note">{{ t('书页改动只保留在当前网页，刷新后恢复。站外图片经确认后才会加载。', 'Page edits last until you refresh. External images require permission.') }}</p>
    <p v-else class="note">{{ t('本地模拟，消息不会发往游戏服务器。文件仅在浏览器内预览，外链经确认后才访问。', 'Local simulation. Nothing is sent to a game server. Files stay in your browser. External images require permission.') }}</p>
  </section>
</template>

<style scoped>
.simulator { margin: 12px 0 28px; color: var(--ink-2); font-size: 13.5px; line-height: 1.5; accent-color: var(--brand) }
.desktop-only-notice {
  display: none;
  align-items: flex-start;
  gap: 14px;
  padding: 16px 18px;
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-xs);
}
.desktop-only-icon {
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  width: 40px;
  height: 40px;
  border-radius: var(--radius-md);
  background: var(--brand-soft);
  color: var(--brand);
}
.desktop-only-notice strong {
  display: block;
  color: var(--ink-1);
  font-size: 14.5px;
  font-weight: 660;
  line-height: 1.4;
}
.desktop-only-notice p {
  margin: 4px 0 0;
  color: var(--muted);
  font-size: 13px;
  line-height: 1.65;
}
.workbench {
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-sm);
}
.controls, .actions, .hint, .raw > div { display: flex; gap: 8px 12px; align-items: center; flex-wrap: wrap }
.controls {
  min-height: 48px;
  padding: 10px 14px;
  background: var(--surface-subtle);
  border-bottom: 1px solid var(--line);
  border-radius: calc(var(--radius-lg) - 1px) calc(var(--radius-lg) - 1px) 0 0;
}
.input-tools { margin-left: auto; display: flex; gap: 8px; flex-wrap: wrap }
.simulator [inert] { opacity: .55 }
.input-tools kbd {
  font-size: 11px;
  padding: 0 4px;
  border-radius: 4px;
  background: var(--surface-subtle);
  border: 1px solid var(--line);
  color: var(--muted);
  font-family: var(--vp-font-family-base);
}
.input-tools button:disabled { opacity: .55; cursor: not-allowed }
.controls label, .controls button, .actions button, .hint button, .raw button {
  display: inline-flex;
  gap: 6px;
  align-items: center;
  min-height: 32px;
  font: inherit;
  font-weight: 540;
  cursor: pointer;
  background: transparent;
  color: inherit;
  padding: 2px 0;
  border: 0;
  transition: color 0.14s var(--ease), background 0.14s var(--ease), border-color 0.14s var(--ease), box-shadow 0.14s var(--ease);
}
.controls button, .controls label:has(input[type=checkbox]) {
  border: 1px solid var(--line-strong);
  border-radius: var(--radius-sm);
  padding: 4px 10px;
  color: var(--ink-1);
  background: var(--surface);
  box-shadow: var(--shadow-xs);
}
.controls select {
  min-height: 32px;
  font-size: 13px;
  padding-block: 4px;
}
.controls button:hover:not(:disabled),
.controls label:has(input[type=checkbox]):hover {
  border-color: var(--brand);
  color: var(--brand);
}
.controls button[aria-expanded="true"] {
  background: var(--brand-soft);
  border-color: var(--brand);
  color: var(--brand);
}
.controls .send {
  background: var(--brand-solid);
  border-color: var(--brand-solid);
  color: #fff;
  box-shadow: 0 1px 2px rgba(6, 97, 67, 0.25);
}
.controls .send:hover:not(:disabled) {
  background: var(--brand-solid-hover);
  border-color: var(--brand-solid-hover);
  color: #fff;
}
.controls .send kbd {
  background: rgba(255, 255, 255, 0.16);
  border-color: rgba(255, 255, 255, 0.24);
  color: rgba(255, 255, 255, 0.92);
}
.controls .reopen {
  background: var(--brand-soft);
  border-color: var(--brand);
  color: var(--brand);
}
.controls input[type=checkbox] { width: 15px; height: 15px; margin: 0 }
.select-field, .range-field { font-size: 13px; color: var(--ink-2) }
.controls input[type=range] { width: clamp(68px, 9vw, 130px) }
.controls output {
  min-width: 3ch;
  font-variant-numeric: tabular-nums;
  font-weight: 620;
  color: var(--brand);
}
.hint {
  gap: 10px;
  padding: 11px 14px;
  background: var(--brand-softer);
  border-top: 1px solid var(--line);
  color: var(--hint-ink);
  font-size: 13.5px;
}
.hint svg { flex-shrink: 0; color: var(--brand) }
.hint span { flex: 1 }
.hint button {
  padding: 3px 10px;
  border-radius: var(--radius-sm);
  background: var(--surface);
  border: 1px solid rgba(8, 118, 82, 0.3);
  color: var(--brand);
  font-weight: 600;
}
.hint button:hover { background: var(--brand-soft) }
.actions {
  padding: 8px 14px;
  border-top: 1px solid var(--line);
  background: var(--surface);
  font-size: 13px;
  color: var(--muted);
  border-radius: 0 0 calc(var(--radius-lg) - 1px) calc(var(--radius-lg) - 1px);
}
.actions button {
  padding: 4px 10px;
  border-radius: var(--radius-sm);
  color: var(--ink-2);
}
.actions button:hover {
  background: var(--surface-subtle);
  color: var(--brand);
}
.actions button[aria-expanded="true"] {
  background: var(--brand-soft);
  color: var(--brand);
}
.actions .carry {
  margin-left: auto;
  color: var(--brand);
  font-weight: 600;
}
.actions .carry:hover { background: var(--brand-soft) }
.raw {
  background: var(--canvas);
  border-top: 1px solid var(--line);
  border-radius: 0 0 calc(var(--radius-lg) - 1px) calc(var(--radius-lg) - 1px);
  padding: 10px 14px;
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.raw > div {
  padding: 6px 10px;
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: var(--radius-sm);
}
.raw code {
  flex: 1;
  min-width: 0;
  overflow-wrap: anywhere;
  user-select: all;
  font-family: var(--vp-font-family-mono);
  font-size: 12.5px;
  color: var(--ink-1);
}
.raw button {
  padding: 2px 9px;
  min-height: 26px;
  border-radius: 5px;
  border: 1px solid var(--line);
  background: var(--surface-subtle);
  color: var(--brand);
  font-size: 12px;
  font-weight: 600;
}
.raw button:hover { border-color: var(--brand); background: var(--brand-soft) }
.note {
  font-size: 12px;
  margin: 8px 4px 0;
  color: var(--muted);
  line-height: 1.55;
}
@media (max-width: 760px) {
  .desktop-only-notice { display: flex }
  .workbench, .note { display: none }
}
@media (max-width: 640px) {
  .simulator { margin-top: 10px; font-size: 13px }
  .desktop-only-notice { padding: 14px; gap: 12px }
}
</style>
