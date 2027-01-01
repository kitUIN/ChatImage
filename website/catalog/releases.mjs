import { pages, topic } from './pages.mjs'
import { scenarios } from '../scenarios/index.mjs'

export const defaultVersion = '2.0.1'
export const releases = [
  {
    version: '2.0.0', state: 'public', core: '2.0.0',
    // The local 2.0.0 source has no published tag yet. Never link it to a moving branch.
    codeRef: null, data: '2.0.0', scenarios,
    changes: pages.map(page => ({ ...page, body: true, en: '2.0.0' }))
  },
  {
    version: '2.0.1', state: 'public', base: '2.0.0', codeRef: null,
    changes: [
      { id: 'reference.commands', body: true, en: '2.0.1' },
      { id: 'compatibility.clients.fabric', body: true, en: '2.0.1' },
      { id: 'compatibility.clients.neoforge', body: true, en: '2.0.1' },
      { id: 'compatibility.reports', body: true, en: '2.0.1' },
      {
        ...topic('compatibility.reports.mc121', '1.21.7–1.21.11 源码实测', '1.21.7–1.21.11 source builds',
          'Fabric NeoForge 1.21.7 1.21.8 1.21.9 1.21.10 1.21.11 GIF attachment transfers',
          { parent: 'compatibility.reports', tags: ['Fabric', 'NeoForge', 'Windows'] }),
        body: true, en: '2.0.1'
      },
      {
        id: 'compatibility.issues', body: true, en: '2.0.1',
        keywords: 'Leaves NeoForge neoforge:vanilla_filter 登录冲突 login troubleshooting',
        tags: ['NeoForge', 'Windows', 'Linux', 'macOS']
      },
      { ...topic('faq.timeout', '排查附件超时', 'Attachment timeouts'), body: true, en: '2.0.1' },
      {
        id: 'guide.paste', tags: ['Fabric', 'Forge', 'NeoForge', 'Windows', 'Linux'],
        alternatives: { macOS: { anchor: 'drop', zh: 'macOS 请使用拖放', en: 'On macOS, drop a file' } }
      }
    ]
  }
]
