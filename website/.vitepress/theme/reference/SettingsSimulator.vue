<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { ArrowDown, Eye, Lightbulb, Maximize2, Monitor, RotateCcw, SlidersHorizontal } from '@lucide/vue'
import { cabin } from '../../../scenarios/index.mjs'
import { parseMessage } from '../simulator/message.mjs'
import { insertFiles, publishAttachments, snapshot } from '../simulator/session.mjs'
import { fileLimit } from '../simulator/settings.mjs'
import ChatWindow from '../simulator/ChatWindow.vue'
import { SIM_TO_JSON, useConfigState } from './configState.mjs'

const props = defineProps({ lang: String, version: String, data: Object })
const t = (zh, en) => props.lang === 'zh' ? zh : en

const pines = 'https://chatimage.kituin.fun/media/pines.png'
const river = 'https://chatimage.kituin.fun/media/river.gif'

const { values, sim, modifiedKeys, setSimField, resetAll } = useConfigState(
  () => props.version,
  () => props.data,
)

const fieldsByKey = computed(() =>
  Object.fromEntries((props.data?.fields ?? []).map(field => [field.key, field])),
)

function buildHistory(lang) {
  const splitRaw = lang === 'zh'
    ? `跨组件 [[CICode,url=${cabin},name=跨组件]]`
    : `Split tag [[CICode,url=${cabin},name=Split]]`
  const cut = splitRaw.indexOf('/media/') + '/media/'.length
  return [
    { raw: (lang === 'zh' ? '网络链接 ' : 'Image URL ') + cabin, files: new Map(), time: Date.now() },
    { raw: (lang === 'zh' ? 'CQ 桥接 ' : 'CQ bridge ') + `[CQ:image,file=pines.png,url=${pines}]`, files: new Map(), time: Date.now() },
    {
      raw: lang === 'zh'
        ? `动图与确认 [[CICode,url=${river},name=河流]] [[CICode,url=${cabin},name=确认图,nsfw=true]]`
        : `GIF & warning [[CICode,url=${river},name=River]] [[CICode,url=${cabin},name=Warning,nsfw=true]]`,
      files: new Map(),
      time: Date.now(),
    },
    {
      raw: splitRaw,
      components: [splitRaw.slice(0, cut), splitRaw.slice(cut)],
      files: new Map(),
      time: Date.now(),
    },
  ]
}

const previewConfig = computed(() => ({ ...sim.value, server: 'on' }))
const previewState = reactive({
  draft: '',
  book: null,
  files: new Map(),
  history: buildHistory(props.lang),
  config: previewConfig.value,
  permissions: new Set(),
  timeout: false,
  dirty: false,
})

watch(previewConfig, next => { previewState.config = next }, { immediate: true })
watch(() => [props.version, props.lang], () => {
  previewState.draft = ''
  previewState.files = new Map()
  previewState.history = buildHistory(props.lang)
  previewState.permissions = new Set()
  previewState.dirty = false
  inspectedKey.value = null
  previewHint.value = ''
})

const chat = ref()
const previewTab = ref()
const inspectedKey = ref(null)
const previewHint = ref('')

const mode = computed(() => {
  if (chat.value && !chat.value.settings) return 'preview'
  return chat.value?.settingsSizes ? 'sizes' : 'main'
})

const rows = computed(() =>
  previewState.history.map(msg =>
    msg.system
      ? { parts: msg.reply ?? [{ text: msg.raw }] }
      : parseMessage(msg.published ?? msg, { ...previewState.config, label: t('图片', 'Image') }),
  ),
)

const mappedField = computed(() => {
  const key = inspectedKey.value
  if (!key || key === 'size') return null
  const jsonKey = SIM_TO_JSON[key]
  if (!jsonKey) return null
  const field = fieldsByKey.value[jsonKey]
  if (!field) return null
  return { simKey: key, jsonKey, field, value: values.value[jsonKey] }
})

const hasChanges = computed(() => modifiedKeys.value.length > 0 || previewState.dirty || previewState.permissions.size > 0)

function openMain() {
  previewHint.value = ''
  chat.value?.showSettings(false, true)
}

function openSizes() {
  previewHint.value = ''
  inspectedKey.value = 'width'
  chat.value?.showSettings(true, true)
}

function openPreview() {
  previewHint.value = ''
  chat.value?.hideSettings(true)
}

function onSetting(field, value) {
  inspectedKey.value = field
  setSimField(field, value)
}

function resetDemo() {
  resetAll()
  previewState.draft = ''
  previewState.files = new Map()
  previewState.history = buildHistory(props.lang)
  previewState.permissions = new Set()
  previewState.dirty = false
  inspectedKey.value = null
  previewHint.value = ''
}

function edit(text) {
  chat.value?.close()
  previewState.dirty = true
  previewState.draft = text
  for (const token of previewState.files.keys()) {
    if (!text.includes(token)) previewState.files.delete(token)
  }
}

function recall(text, files = new Map()) {
  edit(text)
  previewState.files = new Map(files)
  nextTick(() => chat.value?.focus(text.length))
}

function attach(files, from, to, source = 'drop') {
  if (source === 'drop' && !previewState.config.dragImage) {
    previewHint.value = t('拖入文件检测已关闭，可在“设置主界面”重新开启。', 'Drag File Detection is off. Re-enable it in Main settings.')
    return
  }
  if (files.some(f => f.size > fileLimit.max * 1024 * 1024 || !/^image\/(png|jpeg|gif|webp|bmp|x-icon|vnd.microsoft.icon)$/i.test(f.type))) {
    previewHint.value = t('请选用 16 MiB 以内的 PNG、JPEG、GIF、WebP、BMP 或 ICO 图片。', 'Select PNG, JPEG, GIF, WebP, BMP or ICO files up to 16 MiB.')
    return
  }
  const cursor = insertFiles(previewState, files, from, to, source)
  if (cursor == null) {
    previewHint.value = t('草稿超过 256 个字符，请缩短后再添加图片。', 'Draft exceeds 256 characters. Shorten it before adding more images.')
    return
  }
  edit(previewState.draft)
  nextTick(() => chat.value?.focus(cursor))
}

function submit() {
  if (!previewState.draft.trim() || chat.value?.prompt) return
  chat.value?.close()
  const msg = snapshot(previewState)
  const { parts, problem } = parseMessage(msg, { ...previewState.config, label: t('图片', 'Image') })
  if (parts.some(p => p.local)) msg.published = publishAttachments(msg)
  previewState.history.push({ ...msg, sent: true, time: Date.now() })
  if (previewState.history.length > 40) previewState.history.shift()
  previewState.dirty = true
  if (!problem) {
    previewState.draft = ''
    previewState.files.clear()
  }
  previewHint.value = t('已发送到预览聊天，悬停绿色图片名即可查看效果。', 'Sent to preview chat. Hover over a green label to inspect.')
}

function onHint(event) {
  const map = {
    blocked: t('NSFW 警告已开启：点击绿色标签查看确认框，或在设置中关闭警告。', 'NSFW warning is on: click the label to confirm, or disable warnings in settings.'),
    preview: t('移开鼠标收起预览，可切回“设置主界面”或“图片大小设置”继续调整。', 'Move away to close the preview, or switch back to Settings to adjust more options.'),
    confirm: t('选择“是”允许查看此地址，选择“否”取消。', 'Choose Yes to allow this URL, or No to cancel.'),
    allowed: t('已允许查看，再次悬停绿色标签即可加载预览。', 'Allowed. Hover over the label again to preview.'),
    denied: t('已取消查看。', 'Cancelled.'),
  }
  if (map[event]) previewHint.value = map[event]
}

function shortcut(event) {
  if (event.key === 'End' && !event.defaultPrevented && event.target === document.body &&
      !event.shiftKey && !event.ctrlKey && !event.metaKey && !event.altKey && !chat.value?.modal) {
    const rect = chat.value?.$el.getBoundingClientRect()
    if (rect && rect.top < innerHeight && rect.bottom > 0) {
      event.preventDefault()
      openMain()
    }
    return
  }
  if (event.key === 'Escape' && chat.value?.settings) {
    event.preventDefault()
    openPreview()
  } else if (event.key === 'Escape' && event.target.closest('.stage')) {
    previewTab.value.focus({ preventScroll: true })
  }
}

onMounted(() => window.addEventListener('keydown', shortcut))
onBeforeUnmount(() => window.removeEventListener('keydown', shortcut))
</script>

<template>
  <section class="settings-sim" :aria-label="t('设置模拟器', 'Settings simulator')">
    <div class="desktop-only-notice" role="note">
      <div class="desktop-only-icon" aria-hidden="true"><Monitor :size="22"/></div>
      <div>
        <strong>{{ t('设置模拟器仅支持电脑端展示', 'Settings simulator is desktop-only') }}</strong>
        <p>{{ t('请在电脑端或更宽屏幕体验游戏内设置界面与实时聊天预览。下方仍可直接查阅、编辑并导出全部 22 项 JSON 配置。', 'Open this page on a desktop or wider screen to try the in-game settings screen and live chat preview. All 22 JSON fields and the exporter remain fully usable below.') }}</p>
      </div>
    </div>

    <div class="workbench">
      <div class="controls">
        <div class="mode-tabs" role="tablist" :aria-label="t('模拟器视图', 'Simulator view')">
          <button type="button" role="tab" :aria-selected="mode === 'main'" :class="{ active: mode === 'main' }" @click="openMain">
            <SlidersHorizontal :size="14"/>{{ t('设置主界面', 'Main settings') }}
          </button>
          <button type="button" role="tab" :aria-selected="mode === 'sizes'" :class="{ active: mode === 'sizes' }" @click="openSizes">
            <Maximize2 :size="14"/>{{ t('图片大小设置', 'Image size') }}
          </button>
          <button ref="previewTab" type="button" role="tab" :aria-selected="mode === 'preview'" :class="{ active: mode === 'preview' }" @click="openPreview">
            <Eye :size="14"/>{{ t('预览效果', 'Test in chat') }}
          </button>
        </div>

        <div class="input-tools">
          <span v-if="modifiedKeys.length" class="changed-pill">
            {{ t(`已修改 ${modifiedKeys.length} 项`, `${modifiedKeys.length} changed`) }}
          </span>
          <button type="button" :disabled="!hasChanges" @click="resetDemo">
            <RotateCcw :size="14"/>{{ t('恢复默认', 'Reset defaults') }}
          </button>
          <a class="jump-json" href="#generator">
            {{ t('JSON 配置', 'JSON config') }} <ArrowDown :size="14"/>
          </a>
        </div>
      </div>

      <ChatWindow ref="chat" :lang="lang" :current="previewState" :rows="rows" upload="" :pick="true"
        :initial-settings="true" :auto-focus-settings="false"
        @setting="onSetting" @inspect="inspectedKey = $event" @send="submit" @edit="edit"
        @recall="recall" @attach="attach" @hint="onHint"/>

      <div class="hint" role="status">
        <Lightbulb :size="16"/>
        <template v-if="mode !== 'preview' && mappedField">
          <span class="mapping-text">
            {{ t('对应 JSON', 'JSON key') }}
            <code>"{{ mappedField.jsonKey }}": {{ JSON.stringify(mappedField.value) }}</code>
            <template v-if="mappedField.simKey === 'nsfw'">
              · {{ t('界面“NSFW警告：开”对应 JSON 的 false', 'UI "NSFW Warning: On" corresponds to JSON false') }}
            </template>
            <template v-else-if="mappedField.simKey === 'fileLimitMiB'">
              · {{ t(`滑块 ${sim.fileLimitMiB} MiB = ${mappedField.value} KiB`, `Slider ${sim.fileLimitMiB} MiB = ${mappedField.value} KiB`) }}
            </template>
            <template v-else>
              · {{ mappedField.field.title[lang] }}
            </template>
          </span>
          <a class="mapping-link" :href="'#' + mappedField.jsonKey">{{ t('定位字段', 'Jump to field') }} ↓</a>
        </template>
        <template v-else-if="mode !== 'preview' && inspectedKey === 'size'">
          <span>{{ t('进入二级界面调整预览宽高上限（limitWidth / limitHeight）与四周边距（padding*）。', 'Opens the sub-screen for preview limits (limitWidth / limitHeight) and 4-side padding.') }}</span>
          <a class="mapping-link" href="#limitWidth">{{ t('查看尺寸字段', 'See size fields') }} ↓</a>
        </template>
        <template v-else-if="mode === 'preview'">
          <span>{{ previewHint || t('悬停绿色标签检验当前设置（裸链接、CQ 码、GIF 倍速、NSFW 与跨组件）；按 End 或点“设置主界面”返回修改。', 'Hover over green labels to test your settings (URL, CQCode, GIF rate, NSFW, split tag). Press End or click Main settings to return.') }}</span>
        </template>
        <template v-else>
          <span>{{ t('点击按钮或拖动滑块体验游戏内设置，改动实时同步到下方 JSON 与同版本演示场景；点“预览效果”或按 Esc 可在聊天中检验。', 'Click toggles or drag sliders to try in-game settings. Changes sync live with the JSON below and guide demos; click Test in chat or press Esc to verify.') }}</span>
        </template>
      </div>
    </div>

    <p class="note">
      {{ t('本地模拟，改动只保存在当前标签页并实时同步至下方配置生成器，不会改写本地游戏文件，刷新网页即恢复默认。', 'Local simulation. Changes stay in this tab, sync live with the generator below, never touch your game files, and reset on refresh.') }}
    </p>

    <nav class="page-nav" :aria-label="t('本页导航', 'On this page')">
      <span class="page-nav-label">{{ t('本页直达', 'Jump to') }}</span>
      <a href="#settings">{{ t('游戏内入口与速查', 'In-game & quick map') }}</a>
      <a href="#file-limit">{{ t('文件大小上限', 'File size limits') }}</a>
      <a href="#manual">{{ t('手动编辑与重载', 'Manual JSON & reload') }}</a>
      <a href="#generator">{{ t(`全部 ${data?.fields?.length ?? 0} 项字段与导出`, `All ${data?.fields?.length ?? 0} fields & export`) }}</a>
    </nav>
  </section>
</template>

<style scoped>
.settings-sim { margin: 12px 0 24px; color: var(--ink-2); font-size: 13.5px; line-height: 1.5; }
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
.controls {
  display: flex;
  align-items: center;
  gap: 8px 12px;
  flex-wrap: wrap;
  min-height: 48px;
  padding: 9px 14px;
  background: var(--surface-subtle);
  border-bottom: 1px solid var(--line);
  border-radius: calc(var(--radius-lg) - 1px) calc(var(--radius-lg) - 1px) 0 0;
}
.mode-tabs {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 3px;
  background: var(--canvas);
  border: 1px solid var(--line);
  border-radius: var(--radius-md);
}
.mode-tabs button {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  min-height: 30px;
  padding: 4px 11px;
  border-radius: 7px;
  border: 1px solid transparent;
  background: transparent;
  color: var(--ink-2);
  font: inherit;
  font-size: 13px;
  font-weight: 560;
  cursor: pointer;
  transition: background 0.14s var(--ease), color 0.14s var(--ease), border-color 0.14s var(--ease), box-shadow 0.14s var(--ease);
}
.mode-tabs button:hover:not(.active) {
  color: var(--ink-1);
  background: var(--surface-subtle);
}
.mode-tabs button.active {
  background: var(--surface);
  color: var(--brand);
  border-color: var(--line);
  box-shadow: var(--shadow-xs);
  font-weight: 640;
}
.input-tools {
  margin-left: auto;
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}
.changed-pill {
  display: inline-flex;
  align-items: center;
  padding: 3px 9px;
  border-radius: 999px;
  background: var(--brand-soft);
  color: var(--brand);
  font-size: 12px;
  font-weight: 620;
}
.input-tools button,
.jump-json {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  min-height: 32px;
  padding: 4px 10px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--line-strong);
  background: var(--surface);
  color: var(--ink-1);
  font: inherit;
  font-size: 13px;
  font-weight: 550;
  cursor: pointer;
  text-decoration: none;
  box-shadow: var(--shadow-xs);
  transition: color 0.14s var(--ease), border-color 0.14s var(--ease), background 0.14s var(--ease);
}
.input-tools button:hover:not(:disabled),
.jump-json:hover {
  border-color: var(--brand);
  color: var(--brand);
}
.input-tools button:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}
.jump-json {
  background: var(--brand-soft);
  border-color: rgba(8, 118, 82, 0.3);
  color: var(--brand);
  font-weight: 600;
}
.hint {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
  padding: 11px 14px;
  background: var(--brand-softer);
  border-top: 1px solid var(--line);
  border-radius: 0 0 calc(var(--radius-lg) - 1px) calc(var(--radius-lg) - 1px);
  color: var(--hint-ink);
  font-size: 13.5px;
}
.hint svg { flex-shrink: 0; color: var(--brand); }
.hint > span { flex: 1; min-width: 200px; }
.mapping-text code {
  font-family: var(--vp-font-family-mono);
  font-size: 12.5px;
  font-weight: 600;
  color: var(--brand);
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: 5px;
  padding: 1px 6px;
  margin: 0 2px;
}
.mapping-link {
  display: inline-flex;
  align-items: center;
  padding: 3px 10px;
  border-radius: var(--radius-sm);
  background: var(--surface);
  border: 1px solid rgba(8, 118, 82, 0.3);
  color: var(--brand);
  font-size: 12.5px;
  font-weight: 600;
  text-decoration: none;
  white-space: nowrap;
  transition: background 0.14s var(--ease), border-color 0.14s var(--ease);
}
.mapping-link:hover {
  background: var(--brand-soft);
  border-color: var(--brand);
}
.note {
  font-size: 12px;
  margin: 8px 4px 0;
  color: var(--muted);
  line-height: 1.55;
}
.page-nav {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
  margin-top: 14px;
  padding: 10px 14px;
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: var(--radius-md);
  box-shadow: var(--shadow-xs);
}
.page-nav-label {
  font-size: 12px;
  font-weight: 650;
  color: var(--muted);
  margin-right: 4px;
}
.page-nav a {
  display: inline-flex;
  align-items: center;
  padding: 3px 10px;
  border-radius: 999px;
  background: var(--surface-subtle);
  border: 1px solid var(--line);
  color: var(--ink-2);
  font-size: 12.5px;
  font-weight: 560;
  text-decoration: none;
  transition: color 0.14s var(--ease), background 0.14s var(--ease), border-color 0.14s var(--ease);
}
.page-nav a:hover {
  color: var(--brand);
  background: var(--brand-soft);
  border-color: rgba(8, 118, 82, 0.32);
}
@media (max-width: 760px) {
  .desktop-only-notice { display: flex; }
  .workbench, .note { display: none; }
  .page-nav { padding: 10px 12px; }
}
</style>
