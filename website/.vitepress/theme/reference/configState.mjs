import { computed, reactive, watch } from 'vue'
import { defaults, validValue } from './model.mjs'
import { defaultPreferences, getPreferences, resetPreferences, saveSetting } from '../simulator/session.mjs'

// Mapping between in-game SettingsScreen keys and chatimageconfig.json keys.
export const SIM_TO_JSON = {
  nsfw: 'nsfw',
  gifRate: 'gifRate',
  timeout: 'timeout',
  cq: 'cqCode',
  links: 'checkImageUri',
  dragUseCicode: 'dragUseCicode',
  dragImage: 'dragImage',
  experimentalTextComponentCompatibility: 'experimentalTextComponentCompatibility',
  autoUseFileName: 'autoUseFileName',
  fileLimitMiB: 'MaxFileSize',
  paddingLeft: 'paddingLeft',
  paddingRight: 'paddingRight',
  paddingTop: 'paddingTop',
  paddingBottom: 'paddingBottom',
  width: 'limitWidth',
  height: 'limitHeight',
}

export const JSON_TO_SIM = Object.fromEntries(
  Object.entries(SIM_TO_JSON).map(([sim, json]) => [json, sim]),
)

export const IN_GAME_KEYS = new Set(Object.values(SIM_TO_JSON))

export function simToJsonValue(simKey, value) {
  if (simKey === 'fileLimitMiB') return Math.round(value) * 1024
  return value
}

export function jsonToSimValue(jsonKey, value) {
  if (jsonKey === 'MaxFileSize') return Math.max(1, Math.min(16, Math.round(value / 1024)))
  return value
}

// Per-version client-side store so SettingsSimulator and ConfigTool stay
// synced in real time without leaking edits across versions or SSR requests.
const stores = new Map()

function createStore(version, schema) {
  const values = reactive(defaults(schema))
  const sim = reactive({ ...defaultPreferences })
  const store = { values, sim, schema }
  syncStoreFromPreferences(store, version)
  return store
}

function syncStoreFromPreferences(store, version) {
  const prefs = getPreferences(version)
  for (const [simKey, value] of Object.entries(prefs)) {
    if (simKey in store.sim && store.sim[simKey] !== value) {
      store.sim[simKey] = value
      const jsonKey = SIM_TO_JSON[simKey]
      if (jsonKey && jsonKey in store.values) {
        store.values[jsonKey] = simToJsonValue(simKey, value)
      }
    }
  }
}

export function getConfigStore(version, schema) {
  if (typeof window === 'undefined') return createStore(version, schema)
  const key = version + ':' + (schema?.version ?? '')
  if (!stores.has(key)) stores.set(key, createStore(version, schema))
  const store = stores.get(key)
  syncStoreFromPreferences(store, version)
  return store
}

export function useConfigState(getVersion, getSchema) {
  const store = computed(() => getConfigStore(getVersion(), getSchema()))

  watch(() => [getVersion(), getSchema()], ([version]) => {
    syncStoreFromPreferences(store.value, version)
  }, { immediate: true })

  const fieldsByKey = computed(() =>
    Object.fromEntries((getSchema()?.fields ?? []).map(field => [field.key, field])),
  )

  function setJsonField(key, value) {
    const active = store.value
    active.values[key] = value
    const field = fieldsByKey.value[key]
    const simKey = JSON_TO_SIM[key]
    if (simKey && field && validValue(field, value)) {
      const simVal = jsonToSimValue(key, value)
      active.sim[simKey] = simVal
      saveSetting(getVersion(), simKey, simVal)
    }
  }

  function setSimField(simKey, value) {
    const active = store.value
    active.sim[simKey] = value
    saveSetting(getVersion(), simKey, value)
    const jsonKey = SIM_TO_JSON[simKey]
    if (jsonKey && jsonKey in active.values) {
      active.values[jsonKey] = simToJsonValue(simKey, value)
    }
  }

  function resetField(key) {
    const field = fieldsByKey.value[key]
    if (!field) return
    setJsonField(key, field.default)
  }

  function resetAll() {
    const active = store.value
    const initial = defaults(getSchema())
    for (const [k, v] of Object.entries(initial)) active.values[k] = v
    for (const [k, v] of Object.entries(defaultPreferences)) active.sim[k] = v
    resetPreferences(getVersion())
  }

  const modifiedKeys = computed(() => {
    const active = store.value
    return (getSchema()?.fields ?? [])
      .filter(field => active.values[field.key] !== field.default)
      .map(field => field.key)
  })

  return {
    values: computed(() => store.value.values),
    sim: computed(() => store.value.sim),
    modifiedKeys,
    setJsonField,
    setSimField,
    resetField,
    resetAll,
  }
}
