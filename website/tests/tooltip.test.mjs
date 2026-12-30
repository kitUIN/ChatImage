import test from 'node:test'
import assert from 'node:assert/strict'
import { imageBox, textBox } from '../.vitepress/theme/simulator/tooltip.mjs'
import { dimensions } from '../.vitepress/theme/simulator/session.mjs'

const screen = { width: 427, height: 240 }
const limits = dimensions

test('Forge 1.20.1 at 854×480 and GUI scale 2 matches the recorded 2:1 hover frame', () => {
  const box = imageBox(screen, { x: 90, y: 200 }, { width: 512, height: 256 }, limits)
  assert.deepEqual(box, { x: 92, y: 166, width: 125, height: 62, padding: [5,5,5,5] })
  const [top,right,bottom,left] = box.padding
  assert.equal((box.x + left) * 2, 194)
  assert.equal((box.y + top) * 2, 342)
  assert.equal(2 * (box.width + left + right), 270)
  assert.equal(2 * (box.height + top + bottom), 144)
})

test('sizing keeps the limiting dimension, scales down only, and clamps near edges', () => {
  const mouse = { x: 425, y: 220 }
  const cabin = imageBox(screen, mouse, { width: 412, height: 248 }, limits)
  assert.deepEqual(cabin, { x: 290, y: 153, width: 125, height: 75, padding: [5,5,5,5] })
  const tiny = imageBox(screen, { x: 0, y: 0 }, { width: 7, height: 3 }, limits)
  assert.deepEqual(tiny, { x: 2, y: 0, width: 7, height: 3, padding: [5,5,5,5] })
  const portrait = imageBox({ width: 160, height: 135 }, mouse, { width: 120, height: 360 },
    { ...limits, paddingTop: 24, paddingBottom: 24, paddingLeft: 2, paddingRight: 8 })
  assert.equal(portrait.width, 25)
  assert.equal(portrait.height, 75)
  assert.deepEqual(portrait.padding, [28,12,28,6])
  assert.ok(portrait.y + portrait.height + portrait.padding[0] + portrait.padding[2] <= 135)
})

test('text tooltips switch sides at the edge, independently of image placement', () => {
  assert.deepEqual(textBox(screen, { x: 90, y: 200 }, 80, 1),
    { x: 98, y: 184, width: 80, height: 8, padding: [4,4,4,4] })
  assert.equal(textBox(screen, { x: 405, y: 200 }, 80, 2).x, 309)
  const long = textBox(screen, { x: 335, y: 210 }, 80, 21)
  const [top, right, bottom, left] = long.padding
  assert.ok(long.x + long.width + left + right <= screen.width)
  assert.ok(long.y + long.height + top + bottom <= screen.height)
})
