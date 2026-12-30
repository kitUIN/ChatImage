import { test, expect } from '@playwright/test'

const fixture = '/zh/2.0.0/guide/'
async function start(page, scene) {
  await page.goto(fixture + scene + '/', { waitUntil: 'networkidle' })
  await page.evaluate(() => document.fonts.ready)
  return page.locator('.stage')
}

test('the open chat uses the in-game GUI grid and keeps every website control outside', async ({ page }) => {
  const stage = await start(page, 'cicode')
  const bounds = await stage.evaluate(root => {
    const frame = root.getBoundingClientRect()
    function relative(selector) {
      const rect = root.querySelector(selector).getBoundingClientRect()
      return [rect.left - frame.left, frame.bottom - rect.bottom, rect.width, rect.height]
    }
    return {
      composer: relative('.composer'), message: relative('.message'), label: relative('.label'),
      width: frame.width, fonts: [...document.fonts].filter(font => font.status === 'loaded').map(font => font.family)
    }
  })
  expect(bounds.fonts).toEqual(expect.arrayContaining(['ChatImage Latin', 'ChatImage Unicode']))
  expect(bounds.composer).toEqual([4, 4, bounds.width - 8, 24])
  expect(bounds.message).toEqual([0, 80, 664, 18])
  expect(bounds.label).toEqual([188, 80, 52, 18])
  await expect(stage.locator('.send, .select-file, [placeholder]')).toHaveCount(0)
  await stage.locator('.label').hover()
  await expect(stage.locator('.popup img')).toBeVisible()
  const picture = await stage.locator('.popup img').boundingBox()
  expect([picture.width, picture.height]).toEqual([250, 150])
  await stage.locator('.label').click()
  await page.mouse.move(5, 5)
  await expect(stage.locator('.popup')).not.toBeVisible()
})

test('T reopens chat and the history keys restore the unsent draft', async ({ page }) => {
  const stage = await start(page, 'playground')
  const chat = stage.locator('.composer input')
  await expect(chat).toHaveAttribute('maxlength', '256')
  for (const message of ['first', 'second', 'second']) {
    await chat.fill(message)
    await chat.press('Enter')
    await expect(chat).toHaveCount(0)
    await page.keyboard.press('t')
    await expect(chat).toBeFocused()
  }
  await chat.fill('draft')
  for (const [key, expected] of [['ArrowUp', 'second'], ['ArrowUp', 'first'], ['ArrowDown', 'second'], ['ArrowDown', 'draft']]) {
    await chat.press(key)
    await expect(chat).toHaveValue(expected)
  }
  await chat.press('Escape')
  await expect(chat).toHaveCount(0)
  await stage.press('t')
  await expect(chat).toHaveValue('draft')
  await chat.fill('a'.repeat(256))
  await chat.press('b')
  await expect(chat).toHaveValue('a'.repeat(256))
})

test('a 2:1 preview matches the recorded 854×480 game frame in the browser', async ({ page }) => {
  const stage = await start(page, 'local-images')
  await stage.evaluate(async root => {
    Object.assign(root.style, { width: '854px', height: '480px' })
    const canvas = document.createElement('canvas')
    canvas.width = 512
    canvas.height = 256
    const ctx = canvas.getContext('2d')
    ctx.fillStyle = '#339966'
    ctx.fillRect(0, 0, 512, 256)
    const bytes = await new Promise(resolve => canvas.toBlob(resolve))
    const transfer = new DataTransfer()
    transfer.items.add(new File([bytes], 'chart.png', { type: 'image/png' }))
    root.dispatchEvent(new DragEvent('drop', { bubbles: true, dataTransfer: transfer }))
  })
  const field = stage.locator('.composer input')
  const tag = (await field.inputValue()).match(/\[\[CICode,.*?\]\]/)[0]
  await field.fill('123456789' + tag.replace(']]', ',name=chart.png]]'))
  await field.press('Enter')
  await expect(stage).toHaveClass(/closed/)
  await page.keyboard.press('t')
  await stage.locator('.label').hover({ position: { x: 1, y: 10 } })
  await expect(stage.locator('.popup img')).toBeVisible()
  const rects = await stage.evaluate(root => {
    const frame = root.getBoundingClientRect()
    return ['.label', '.popup', '.popup img', '.composer'].map(selector => {
      const r = root.querySelector(selector).getBoundingClientRect()
      return [r.left - frame.left, r.top - frame.top, r.width, r.height]
    })
  })
  expect(rects).toEqual([
    [180,382,112,18],
    [184,332,270,144],
    [194,342,250,124],
    [4,452,846,24]
  ])
})

test('command parameters, system messages and confirmation are native to the game view', async ({ page }) => {
  const stage = await start(page, 'commands')
  const colors = await stage.locator('.mirror span').evaluateAll(nodes => nodes.map(el => getComputedStyle(el).color))
  expect(colors).toContain('rgb(85, 255, 255)')
  expect(colors).toContain('rgb(255, 255, 85)')
  await start(page, 'local-images')
  await page.getByLabel('模拟服务器').selectOption('off')
  await stage.locator('.composer input').press('Enter')
  await expect(stage.locator('.system')).toHaveText('服务器不支持 ChatImage V2，图片未发送')
  await start(page, 'confirmation')
  await stage.locator('.label').click()
  await expect(stage.locator('.composer')).toHaveCount(0)
  await expect(stage.locator('.choices button')).toHaveText(['是', '否'])
  await page.keyboard.press('Escape')
  await expect(stage.locator('.label')).toBeFocused()
  await expect(stage.locator('.popup img')).toHaveCount(0)
})
