<script setup>
import { computed, ref } from 'vue'
import { encode, httpUrl } from './message.mjs'

const props = defineProps({ lang: String, fields: Object })
const emit = defineEmits(['insert', 'copy'])
const t = (zh, en) => props.lang === 'zh' ? zh : en
const code = computed(() => encode({ ...props.fields, url: props.fields.url.trim() }))
const result = ref()
</script>

<template>
  <form @submit.prevent="emit('insert', code)">
    <label class="full">URL <input type="url" v-model="fields.url" required></label>
    <label>{{ t('名称', 'Name') }} <input v-model="fields.name"></label>
    <label>{{ t('前缀', 'Prefix') }} <input v-model="fields.pre"></label>
    <label>{{ t('后缀', 'Suffix') }} <input v-model="fields.suf"></label>
    <label class="full check"><input type="checkbox" v-model="fields.nsfw">
      {{ t('查看前需确认', 'Require confirmation') }} (nsfw)</label>
    <template v-if="httpUrl(fields.url)">
      <input class="full" ref="result" readonly :aria-label="t('生成的图片码','Generated CICode')" :value="code" @focus="result.select()">
      <div class="full">
        <button type="submit">{{ t('填入聊天栏', 'Insert into chat') }}</button>
        <button type="button" @click="result.select(); emit('copy', code)">{{ t('复制图片码','Copy CICode') }}</button>
      </div>
    </template>
    <span v-else class="full" role="alert">{{ t('请输入有效的 HTTP(S) 地址。', 'Enter a valid HTTP(S) URL.') }}</span>
  </form>
</template>

<style scoped>
form {
  display: grid;
  grid-template-columns: 2fr 1fr 1fr;
  gap: 10px 12px;
  padding: 16px 14px;
  background: var(--canvas);
  border-top: 1px solid var(--line);
  border-radius: 0 0 calc(var(--radius-lg) - 1px) calc(var(--radius-lg) - 1px);
  font-size: 13px;
  color: var(--ink-2);
}
label, input { min-width: 0 }
label { display: flex; flex-direction: column; gap: 5px; font-weight: 550 }
.full { grid-column: 1 / -1 }
input:not([type=checkbox]) {
  display: block;
  width: 100%;
  box-sizing: border-box;
  border: 1px solid var(--line-strong);
  padding: 7px 10px;
  background: var(--surface);
  color: var(--ink-1);
  border-radius: var(--radius-sm);
  font-size: 13.5px;
  transition: border-color 0.14s var(--ease), box-shadow 0.14s var(--ease);
}
input:not([type=checkbox]):focus {
  border-color: var(--brand);
  box-shadow: 0 0 0 3px var(--brand-ring);
  outline: none !important;
}
input[readonly] {
  background: var(--brand-softer);
  border-color: var(--line-strong);
  font-family: var(--vp-font-family-mono);
  font-size: 12.5px;
  color: var(--brand);
}
.check { flex-direction: row; gap: 8px; align-items: center; cursor: pointer }
div.full { display: flex; gap: 8px; flex-wrap: wrap }
button {
  background: var(--brand-solid);
  border: 1px solid var(--brand-solid);
  color: #fff;
  padding: 7px 14px;
  border-radius: var(--radius-sm);
  font-weight: 600;
  font-size: 13px;
  cursor: pointer;
  transition: background 0.14s var(--ease), border-color 0.14s var(--ease);
}
button:hover { background: var(--brand-solid-hover); border-color: var(--brand-solid-hover) }
button + button {
  background: var(--surface);
  border-color: var(--line-strong);
  color: var(--ink-1);
}
button + button:hover {
  background: var(--surface-subtle);
  border-color: var(--brand);
  color: var(--brand);
}
span[role="alert"] { color: var(--danger-ink); font-weight: 550 }
@media (max-width: 560px) {
  form { grid-template-columns: 1fr 1fr }
  label:nth-child(2) { grid-column: 1 / -1 }
}
</style>
