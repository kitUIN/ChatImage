import { redirects } from './redirects.mjs'
import { readFileSync } from 'node:fs'

const { preview } = JSON.parse(readFileSync('.generated/navigation.json', 'utf8'))

export default {
  appType: 'mpa',
  build: { outDir: preview ? '.vitepress/dist-preview' : '.vitepress/dist' },
  plugins: [redirects]
}
