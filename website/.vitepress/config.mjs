import { defineConfig } from 'vitepress'
import { copyFileSync, readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { redirects } from '../scripts/redirects.mjs'

const navigation = JSON.parse(readFileSync(new URL('../.generated/navigation.json', import.meta.url), 'utf8'))

export default defineConfig({
  srcDir: '.generated',
  outDir: navigation.preview ? '.vitepress/dist-preview' : '.vitepress/dist',
  title: 'ChatImage',
  description: '在 Minecraft 聊天中分享图片，预览 GIF 和动态 WebP，调整动图倍速。',
  lang: 'zh-CN',
  locales: {
    root: { label: '简体中文', lang: 'zh-CN' },
    zh: { label: '简体中文', lang: 'zh-CN' },
    en: { label: 'English', lang: 'en', description: 'Share images in Minecraft chat and adjust playback for GIFs and animated WebP.' }
  },
  cleanUrls: true,
  appearance: false,
  scrollOffset: 84,
  markdown: {
    config(md) {
      // Keep column labels next to their values when long result rows stack on phones.
      md.core.ruler.push('compatibility-table', ({ env, tokens }) => {
        if (env.frontmatter?.id?.split('.')[0] !== 'compatibility') return
        let headers = []
        let column = 0
        for (const [i, token] of tokens.entries()) {
          if (token.type === 'table_open') headers = []
          if (token.type === 'tr_open') column = 0
          if (token.type === 'th_open') headers.push(tokens[i + 1].content)
          if (token.type === 'td_open') token.attrSet('data-column', headers[column++])
        }
      })
    }
  },
  head: [
    ['link', { rel: 'icon', type: 'image/png', href: '/media/logo.png' }],
    ['script', {}, `(() => { try { const s = localStorage.getItem('chatimage-theme'); if (s === 'dark' || (!s && matchMedia('(prefers-color-scheme: dark)').matches)) document.documentElement.classList.add('dark'); } catch {} })()`]
  ],
  themeConfig: navigation,
  buildEnd({ outDir }) {
    copyFileSync(resolve('node_modules/@fontsource/unifont/LICENSE'), resolve(outDir, 'media/unifont-license.txt'))
  },
  vite: {
    plugins: [redirects]
  }
})
