import { pages, topic } from './pages.mjs'
import { scenarios, previewGifPatch } from '../scenarios/index.mjs'

export const defaultVersion = '2.0.0'
export const releases = [
  {
    version: '2.0.0', state: 'public', core: '2.0.0',
    // The local 2.0.0 source has no published tag yet. Never link it to a moving branch.
    codeRef: null, data: '2.0.0', scenarios,
    changes: pages.map(page => ({ ...page, body: true, en: '2.0.0' }))
  },
  {
    version: '2.0.1', state: 'preview', base: '2.0.0', codeRef: null,
    changes: [
      { id: 'reference.commands', body: true },
      { ...topic('faq.timeout', '排查附件超时', 'Attachment timeouts'), body: true },
      {
        id: 'guide.paste', tags: ['Fabric', 'Forge', 'NeoForge', 'Windows', 'Linux'],
        alternatives: { macOS: { anchor: 'drop', zh: 'macOS 请使用拖放', en: 'On macOS, drop a file' } }
      }
    ],
    scenarios: { gif: previewGifPatch }
  }
]
