<script setup>
import { CircleCheck, CircleAlert, CircleX, Minus } from '@lucide/vue'
import { statuses } from '../../../data/test-cases.mjs'
import { useDocs } from '../useDocs.mjs'

const { t } = useDocs()
defineProps({ status: { type: String, default: 'missing' }, small: Boolean })
const icons = { pass: CircleCheck, fail: CircleX, hold: CircleAlert, missing: Minus }
</script>

<template>
  <span :class="['badge', status, { icon: small }]" :title="t(...(statuses[status] ?? statuses.missing))">
    <component :is="icons[status] ?? Minus" :size="small ? 16 : 13.5" aria-hidden="true"/>
    <span :class="{ hidden: small }">{{ t(...(statuses[status] ?? statuses.missing)) }}</span>
  </span>
</template>

<style scoped>
.badge {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 5px;
  padding: 2.5px 9px;
  border-radius: 999px;
  font-size: 12px;
  font-weight: 620;
  line-height: 1.45;
  white-space: nowrap;
  color: var(--muted);
  background: var(--surface-subtle);
  border: 1px solid var(--line);
}
.badge.icon {
  width: 28px;
  height: 28px;
  padding: 0;
  border-radius: 50%;
}
.pass {
  color: #0b5c40;
  background: #e3f5ec;
  border-color: #bae4cf;
}
.hold {
  color: var(--warn-ink);
  background: var(--warn-bg);
  border-color: var(--warn-border);
}
.fail {
  color: var(--danger-ink);
  background: var(--danger-bg);
  border-color: var(--danger-border);
}
:global(html.dark) .pass {
  color: #6de0b5;
  background: rgba(50, 196, 144, 0.14);
  border-color: rgba(50, 196, 144, 0.3);
}
.hidden {
  position: absolute;
  width: 1px;
  height: 1px;
  overflow: hidden;
  clip-path: inset(50%);
}
</style>
