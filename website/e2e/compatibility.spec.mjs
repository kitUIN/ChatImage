import { test, expect } from '@playwright/test'

const root = '/zh/2.0.0/compatibility/'
test.beforeEach(({ page }) => {
  page.on('pageerror', error => { throw error })
})

test('category navigation, hybrid server coverage and language switching', async ({ page }) => {
  await page.goto(root, { waitUntil: 'networkidle' })
  const categories = page.getByRole('navigation', { name: '兼容性分类' })
  await expect(categories.locator('strong')).toHaveText(['客户端', '服务端', '模组', '插件', '已知限制与排查', '版本测试报告'])
  await categories.getByText('服务端').click()
  await expect(page).toHaveURL(root + 'servers/')
  await page.locator('.sidebar details').filter({ hasText: '服务端' }).getByText('CatServer').click()
  await expect(page.locator('h1')).toHaveText('CatServer')
  await expect(page.locator('.sidebar [aria-current]')).toHaveText('CatServer')
  await expect(page.locator('.vp-doc table').first()).toContainText('23.05.26-1')
  await expect(page.locator('.vp-doc table').first()).toContainText('2026-12-29')
  await expect(page.locator('.vp-doc table').last()).toContainText('部分验证')
  await expect(page.locator('.vp-doc table').last()).toContainText('未测')
  await expect(page.locator('.k16')).toHaveCount(0)
  await page.locator('.language summary').click()
  await page.locator('.language').getByRole('link', { name: 'English' }).click()
  await expect(page).toHaveURL('/en/2.0.0/compatibility/servers/catserver/')
  await expect(page.locator('.vp-doc')).toContainText('Two-client image transfers remain untested')
})

test('two-client records filter exactly and show build identity without polluting blocked rows', async ({ page }) => {
  await page.goto(root + 'clients/', { waitUntil: 'networkidle' })
  const results = page.locator('#results')
  const rows = results.locator('tbody')
  await expect(rows).toHaveCount(73)
  await results.getByLabel('Minecraft').selectOption('1.18.1')
  await expect(rows).toHaveCount(1)
  await rows.getByRole('button').click()
  await expect(rows).toContainText('dfbd57e84fab')
  await expect(rows).toContainText('1.18.2+forge.jar')
  await results.getByRole('button', { name: '重置' }).click()
  await results.getByRole('combobox', { name: '结果' }).selectOption('blocked')
  await expect(rows).toHaveCount(4)
  await expect(rows.locator('button')).toHaveCount(0)
  await results.getByLabel('服务端').selectOption('Leaves')
  await expect(rows).toHaveCount(1)
  await expect(rows).toContainText('Latest')
  await rows.getByRole('link').click()
  await expect(page).toHaveURL(root + 'servers/leaves/')
  await expect(rows).toHaveCount(28)
  await expect(results.locator('.count')).toContainText('27 通过')
})

test('mobile topic selector opens nested server pages without page overflow', async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 740 })
  await page.goto(root, { waitUntil: 'networkidle' })
  for (const slug of ['servers.catserver', 'servers.paper', 'mods', 'plugins.trchat', 'clients']) {
    await page.locator('.mobile-select select').selectOption('compatibility.' + slug)
    await expect(page).toHaveURL(root + slug.replaceAll('.', '/') + '/')
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
    if (slug === 'servers.catserver') {
      const first = page.locator('.vp-doc tbody tr').first()
      await expect(first).toHaveCSS('display', 'grid')
      await expect(first.locator('[data-column="测试日期"]')).toHaveText('2026-12-29')
    }
  }
})

test.describe('no script', () => {
  test.use({ javaScriptEnabled: false })
  test('static tables expose dated results even with scripting disabled', async ({ page }) => {
    await page.goto('/en/2.0.0/compatibility/servers/paper/')
    await expect(page.locator('#results tbody')).toHaveCount(45)
    await expect(page.locator('#results')).toContainText('2026-12-30')
    await expect(page.locator('#results .blocked')).toHaveCount(3)
  })
})
