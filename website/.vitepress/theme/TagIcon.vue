<script setup>
defineProps({
  tag: { type: String, required: true },
  size: { type: Number, default: 14 }
})
</script>

<template>
  <!-- Modrinth official loader icons: Fabric, Forge, NeoForge, Bukkit -->
  <svg v-if="tag === 'Fabric'" :width="size" :height="size" viewBox="0 0 24 24" fill="none"
    fill-rule="evenodd" clip-rule="evenodd" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path stroke="currentColor" stroke-width="23"
      d="m820 761-85.6-87.6c-4.6-4.7-10.4-9.6-25.9 1-19.9 13.6-8.4 21.9-5.2 25.4 8.2 9 84.1 89 97.2 104 2.5 2.8-20.3-22.5-6.5-39.7 5.4-7 18-12 26-3 6.5 7.3 10.7 18-3.4 29.7-24.7 20.4-102 82.4-127 103-12.5 10.3-28.5 2.3-35.8-6-7.5-8.9-30.6-34.6-51.3-58.2-5.5-6.3-4.1-19.6 2.3-25 35-30.3 91.9-73.8 111.9-90.8"
      transform="matrix(.08671 0 0 .0867 -49.8 -56)"/>
  </svg>
  <svg v-else-if="tag === 'Forge'" :width="size" :height="size" viewBox="0 0 24 24" fill="none"
    fill-rule="evenodd" clip-rule="evenodd" stroke-linecap="round" stroke-linejoin="round" stroke-miterlimit="1.5" aria-hidden="true">
    <path stroke="currentColor" stroke-width="2"
      d="M2 7.5h8v-2h12v2s-7 3.4-7 6 3.1 3.1 3.1 3.1l.9 3.9H5l1-4.1s3.8.1 4-2.9c.2-2.7-6.5-.7-8-6Z"/>
  </svg>
  <svg v-else-if="tag === 'NeoForge'" :width="size" :height="size" viewBox="0 0 24 24" fill="none" aria-hidden="true">
    <g stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="2">
      <path d="m12 19.2v2m0-2v2"/>
      <path d="m8.4 1.3c0.5 1.5 0.7 3 0.1 4.6-0.2 0.5-0.9 1.5-1.6 1.5m8.7-6.1c-0.5 1.5-0.7 3-0.1 4.6 0.2 0.6 0.9 1.5 1.6 1.5"/>
      <path d="m3.6 15.8h-1.7m18.5 0h1.7"/>
      <path d="m3.2 12.1h-1.7m19.3 0h1.8"/>
      <path d="m8.1 12.7v1.6m7.8-1.6v1.6"/>
      <path d="m10.8 18h1.2m0 1.2-1.2-1.2m2.4 0h-1.2m0 1.2 1.2-1.2"/>
      <path d="m4 9.7c-0.5 1.2-0.8 2.4-0.8 3.7 0 3.1 2.9 6.3 5.3 8.2 0.9 0.7 2.2 1.1 3.4 1.1m0.1-17.8c-1.1 0-2.1 0.2-3.2 0.7m11.2 4.1c0.5 1.2 0.8 2.4 0.8 3.7 0 3.1-2.9 6.3-5.3 8.2-0.9 0.7-2.2 1.1-3.4 1.1m-0.1-17.8c1.1 0 2.1 0.2 3.2 0.7"/>
      <path d="m4 9.7c-0.2-1.8-0.3-3.7 0.5-5.5s2.2-2.6 3.9-3m11.6 8.5c0.2-1.9 0.3-3.7-0.5-5.5s-2.2-2.6-3.9-3"/>
      <path d="m12 21.2-2.4 0.4m2.4-0.4 2.4 0.4"/>
    </g>
  </svg>
  <svg v-else-if="tag === 'Bukkit'" :width="size" :height="size" viewBox="0 0 292 319" fill="none"
    fill-rule="evenodd" clip-rule="evenodd" stroke-linecap="round" stroke-linejoin="round" stroke="currentColor" aria-hidden="true">
    <g transform="matrix(1,0,0,1,0,-5)">
      <path d="M12,109.5L12,155L34.5,224L57.5,224L57.5,271L81,294L160,294L160,172L259.087,172L265,155L265,109.5M12,109.5L12,64L34.5,64L34.5,41L81,17L195.5,17L241,41L241,64L265,64L265,109.5M12,109.5L81,109.5L81,132L195.5,132L195.5,109.5L265,109.5M264.087,204L264.087,244M207.5,272L207.5,312M250,272L250,312L280,312L280,272L250,272ZM192.5,204L192.5,244L222.5,244L222.5,204L192.5,204Z"
        fill="none" fill-rule="nonzero" stroke-width="24"/>
    </g>
  </svg>
  <!-- OS icons: Windows, Linux, macOS -->
  <svg v-else-if="tag === 'Windows'" :width="size" :height="size" viewBox="0 0 16 16" fill="currentColor" aria-hidden="true">
    <path d="M2 3.1 7.4 2.3v5.1H2V3.1Zm6.2-.9 5.8-.8v6H8.2V2.2ZM2 8.2h5.4v5.2L2 12.6V8.2Zm6.2 0H14v6l-5.8-.8V8.2Z"/>
  </svg>
  <svg v-else-if="tag === 'Linux'" :width="size" :height="size" viewBox="0 0 16 16" fill="none" aria-hidden="true">
    <rect x="2" y="2.6" width="12" height="10.8" rx="2.2" stroke="currentColor" stroke-width="1.4"/>
    <path d="M4.8 6.4 6.9 8 4.8 9.6M8.2 9.8h2.8" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/>
  </svg>
  <svg v-else-if="tag === 'macOS'" :width="size" :height="size" viewBox="0 0 16 16" fill="none" aria-hidden="true">
    <path d="M6.2 6.2V4.5a1.65 1.65 0 1 0-1.65 1.65h6.9A1.65 1.65 0 1 0 9.8 4.5v7a1.65 1.65 0 1 0 1.65-1.65h-6.9A1.65 1.65 0 1 0 6.2 11.5V6.2Z" stroke="currentColor" stroke-width="1.35" stroke-linejoin="round"/>
  </svg>
</template>
