import { tags as dimensions } from '../../../catalog/pages.mjs'

export function validValue(field, value) {
  switch (field.type) {
    case 'integer':
      return Number.isInteger(value) && value >= field.min && value <= field.max
    case 'number':
      return Number.isFinite(value) && value >= field.min && value <= field.max
    case 'boolean':
      return typeof value === 'boolean'
    case 'string':
      return typeof value === 'string' && value.trim() !== '' && !value.includes('\0')
    default:
      return false
  }
}

export function defaults(schema) {
  return Object.fromEntries((schema?.fields ?? []).map(field => [field.key, field.default]))
}

export function createConfig(schema, values) {
  if (!schema?.fields?.length) return null
  const entries = []
  for (const field of schema.fields) {
    if (!validValue(field, values[field.key])) return null
    entries.push([field.key, values[field.key]])
  }
  return JSON.stringify(Object.fromEntries(entries), null, 2) + '\n'
}

export function selectRows(rows, minecraft, tags) {
  const loaders = tags.filter(tag => dimensions.loaders.includes(tag))
  const systems = tags.filter(tag => dimensions.systems.includes(tag))
  return rows.filter(row =>
    (!minecraft || minecraft === row.minecraft) &&
    (!loaders.length || loaders.includes(row.loader)) &&
    (!systems.length || systems.includes(row.system)),
  )
}
