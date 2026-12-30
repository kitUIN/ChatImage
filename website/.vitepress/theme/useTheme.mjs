import { onMounted, ref } from 'vue'

const STORAGE_KEY = 'chatimage-theme'
const dark = ref(false)
let initialized = false

function apply(isDark) {
  dark.value = isDark
  if (typeof document !== 'undefined') {
    document.documentElement.classList.toggle('dark', isDark)
  }
}

export function useTheme() {
  onMounted(() => {
    if (initialized) return
    initialized = true
    let saved = null
    try { saved = localStorage.getItem(STORAGE_KEY) } catch {}
    const media = window.matchMedia('(prefers-color-scheme: dark)')
    apply(saved ? saved === 'dark' : media.matches)
    media.addEventListener?.('change', event => {
      try { if (localStorage.getItem(STORAGE_KEY)) return } catch {}
      apply(event.matches)
    })
  })

  function toggle() {
    const next = !dark.value
    apply(next)
    try { localStorage.setItem(STORAGE_KEY, next ? 'dark' : 'light') } catch {}
  }

  return { dark, toggle }
}
