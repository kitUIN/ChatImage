import { readFileSync } from 'node:fs'

const rules = JSON.parse(readFileSync(new URL('../.generated/redirects.json', import.meta.url), 'utf8'))

function redirect(server) {
  server.middlewares.use((req, res, next) => {
    if (req.url === '/favicon.ico') {
      res.writeHead(302, { Location: '/media/logo.png' })
      return res.end()
    }
    const path = req.url.split('?')[0].replace(/\/?$/, '/')
    if (!Object.hasOwn(rules, path)) return next()
    res.writeHead(302, { Location: rules[path] })
    res.end()
  })
}

export const redirects = {
  name: 'chatimage-version-redirects',
  configureServer: redirect,
  configurePreviewServer: redirect
}
