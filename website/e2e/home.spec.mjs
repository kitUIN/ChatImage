import { test, expect } from '@playwright/test'
import { readFileSync } from 'node:fs'

test('the narrow homepage serves the mod icon and keeps links in the selected edition', async ({ page, request }) => {
  const icon = '/media/logo.png'
  const source = readFileSync(new URL('../../origin/src/main/resources/logo.png', import.meta.url))
  const response = await request.get(icon)
  expect(response.ok()).toBe(true)
  expect((await response.body()).equals(source)).toBe(true)

  await page.setViewportSize({ width: 360, height: 740 })
  for (const [base, send, install] of [
    ['/zh/2.0.0/', '发送第一张图片', '查看安装要求'],
    ['/en/2.0.1/', 'Send your first image', 'Installation']
  ]) {
    await page.goto(base, { waitUntil: 'networkidle' })
    await expect(page.locator('link[rel~="icon"]')).toHaveAttribute('href', icon)
    await expect(page.locator('.wordmark img')).toHaveAttribute('src', icon)
    const home = page.locator('.landing')
    await expect(home.locator('img[src="' + icon + '"]')).toBeVisible()
    for (const [name, path] of [[send, 'guide/network-images/'], [install, 'start/install/']]) {
      const link = home.getByRole('link', { name })
      await expect(link).toBeVisible()
      await expect(link).toHaveAttribute('href', base + path)
    }
    for (const href of [base + 'faq/', 'https://modrinth.com/mod/chatimage',
      'https://www.curseforge.com/minecraft/mc-mods/chatimage', 'https://github.com/kitUIN/ChatImage']) {
      await expect(home.locator('a[href="' + href + '"]')).toBeVisible()
    }
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
  }
})
