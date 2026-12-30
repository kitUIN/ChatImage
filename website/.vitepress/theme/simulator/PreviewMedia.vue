<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { frameDelay } from './settings.mjs'

const props = defineProps({ image: Object, gifRate: Number, timeout: Number, fileLimitMib: Number })
const emit = defineEmits(['error', 'ready'])
const canvas = ref()
const source = props.image.src
const file = typeof source !== 'string'
const gif = file ? source.type === 'image/gif' || /\.gif$/i.test(source.name) : /\.gif(?:[?#]|$)/i.test(source)
const controller = new AbortController()
let timer, deadline
const url = file && !gif ? URL.createObjectURL(source) : source

onBeforeUnmount(() => {
  controller.abort()
  clearTimeout(timer)
  clearTimeout(deadline)
  if (file && !gif) URL.revokeObjectURL(url)
})

async function data() {
  if (file) return source.arrayBuffer()
  const response = await fetch(source, {
    signal: controller.signal, credentials: 'omit', referrerPolicy: 'no-referrer'
  })
  if (!response.ok) throw new Error('GIF unavailable')
  const reader = response.body.getReader()
  const chunks = []
  let size = 0
  while (true) {
    const { done, value } = await reader.read()
    if (done) return new Blob(chunks).arrayBuffer()
    size += value.length
    if (size > props.fileLimitMib * 1024 * 1024) {
      reader.cancel()
      throw new Error('GIF too large')
    }
    chunks.push(value)
  }
}

function ready(width, height) {
  clearTimeout(deadline)
  emit('ready', { width, height })
}

onMounted(async () => {
  deadline = setTimeout(() => {
    controller.abort()
    emit('error', 'timeout')
  }, props.timeout * 1000)
  if (!gif) return
  try {
    const [bytes, { parseGIF, decompressFrame }] = await Promise.all([data(), import('gifuct-js')])
    if (!canvas.value) return
    const { lsd, frames, gct } = parseGIF(bytes)
    const images = frames.filter(frame => frame.image)
    // Decode one patch at a time. Limit both the canvas and the patch before allocation.
    const valid = ({ width, height }) => width && height && width * height <= 4096 * 2160
    if (!images.length || !valid(lsd) || !images.every(({ image }) => valid(image.descriptor))) {
      throw new Error('Invalid GIF bounds')
    }
    const screen = canvas.value
    screen.width = lsd.width
    screen.height = lsd.height
    const ctx = screen.getContext('2d')
    const patch = document.createElement('canvas')
    const paint = patch.getContext('2d')
    let index = 0
    function draw() {
      if (!canvas.value) return
      const frame = decompressFrame(images[index], gct, true)
      const { left, top, width, height } = frame.dims
      const previous = frame.disposalType === 3 && ctx.getImageData(left, top, width, height)
      patch.width = width
      patch.height = height
      paint.putImageData(new ImageData(frame.patch, width, height), 0, 0)
      ctx.drawImage(patch, left, top)
      if (images.length === 1) return
      timer = setTimeout(() => {
        if (previous) ctx.putImageData(previous, left, top)
        if (frame.disposalType === 2) ctx.clearRect(left, top, width, height)
        index = (index + 1) % images.length
        if (!index) ctx.clearRect(0, 0, screen.width, screen.height)
        try { draw() } catch { emit('error') }
      }, frameDelay(frame.delay, props.gifRate))
    }
    draw()
    ready(lsd.width, lsd.height)
  } catch {
    if (!controller.signal.aborted) emit('error')
  }
})
</script>

<template>
  <canvas v-if="gif" ref="canvas" role="img" :aria-label="image.text" />
  <img v-else referrerpolicy="no-referrer" :src="url" :alt="image.text" @error="emit('error')"
    @load="ready($event.target.naturalWidth, $event.target.naturalHeight)">
</template>

<style scoped>
img, canvas {
  display: block;
  object-fit: contain;
  image-rendering: pixelated;
  width: var(--preview-width);
  height: var(--preview-height);
  max-width: none;
}
</style>
