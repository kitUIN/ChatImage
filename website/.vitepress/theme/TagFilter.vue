<script setup>
import { tags } from '../../catalog/pages.mjs'
import TagIcon from './TagIcon.vue'

const props = defineProps({ lang: String, modelValue: Array })
const emit = defineEmits(['update:modelValue', 'clear'])
function toggle(tag) {
  const selected = props.modelValue
  emit('update:modelValue', selected.includes(tag) ? selected.filter(v => v !== tag) : [...selected, tag])
}
</script>

<template>
  <div class="filters">
    <div v-for="(group, key) of tags" :key="key" role="group" :aria-label="key">
      <button v-for="tag of group" :key="tag" type="button" :data-tag="tag"
        :aria-pressed="modelValue.includes(tag)" @click="toggle(tag)">
        <TagIcon :tag="tag" :size="14"/>{{ tag }}
      </button>
    </div>
    <button type="button" class="clear" @click="emit('update:modelValue', []); emit('clear')">{{ lang === 'zh' ? '清空筛选' : 'Clear filters' }}</button>
  </div>
</template>

<style scoped>
.filters, .filters div { display: flex; align-items: center; flex-wrap: wrap; gap: 6px }
.filters { gap: 8px 14px }
button {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  border: 1px solid var(--t-bd, var(--line-strong));
  color: var(--t-fg, var(--ink-2));
  background: var(--t-bg, var(--surface));
  font-size: 12.5px;
  font-weight: 580;
  line-height: 1.5;
  border-radius: 999px;
  padding: 4px 11px;
  cursor: pointer;
  transition: border-color 0.14s var(--ease), background 0.14s var(--ease), color 0.14s var(--ease), box-shadow 0.14s var(--ease), transform 0.14s var(--ease);
}
button:hover {
  border-color: var(--t-fg, var(--brand));
  transform: translateY(-0.5px);
  box-shadow: var(--shadow-xs);
}
button[aria-pressed="true"] {
  background: var(--t-solid, var(--brand-solid));
  border-color: var(--t-solid, var(--brand-solid));
  color: #fff;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.22);
}
button[aria-pressed="true"]:hover {
  filter: brightness(1.06);
  color: #fff;
}
.clear {
  border-color: transparent;
  background: transparent;
  color: var(--muted);
  padding-inline: 6px;
  text-decoration: underline;
  text-decoration-color: rgba(128, 155, 143, 0.45);
  text-underline-offset: 3px;
}
.clear:hover {
  background: transparent;
  border-color: transparent;
  color: var(--brand);
  text-decoration-color: var(--brand);
  transform: none;
  box-shadow: none;
}
</style>
