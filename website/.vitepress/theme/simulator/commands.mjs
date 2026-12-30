// The local command tree mirrors ImageCommands.register. Literal suggestions
// are sorted as Brigadier displays them. Free-form arguments only get usage text.
export const commandUsages = {
  help: '',
  reload: '',
  send: '<name> <url>',
  url: '<url>'
}
const subcommands = Object.keys(commandUsages)
export const nameToken = /^(?:"(?:[^"\\]|\\["\\])*"|'(?:[^'\\]|\\['\\])*'|[\w.+-]+)(?= |$)/
export const commandHead = new RegExp('^/chatimage(?= |$)(?: +(' + subcommands.join('|') + ')(?= |$))? *')

export function suggestions(text, cursor) {
  if (cursor < 1 || !text.startsWith('/')) return null
  const prefix = text.slice(0, cursor)
  const match = /^\/([^ ]*)(?:( +)([^ ]*)(?: +(.*))?)?$/.exec(prefix)
  if (!match) return null
  const [, root, separator, subcommand, args] = match
  if (separator && root !== 'chatimage') return null

  if (args !== undefined) {
    if (!Object.hasOwn(commandUsages, subcommand) || !commandUsages[subcommand]) return null
    const name = subcommand === 'send' && nameToken.exec(args)?.[0]
    const afterName = name && args.length > name.length
    const start = cursor - args.length + (afterName ? name.length + 1 : 0)
    return { start, usage: afterName ? '<url>' : commandUsages[subcommand] }
  }

  const token = separator ? subcommand : root
  const start = cursor - token.length
  const literals = separator ? subcommands : ['chatimage']
  const options = literals.filter(word => word !== token &&
    word.startsWith(token.toLowerCase()) && text.length - token.length + word.length <= 256)
  if (!options.length) return null
  return { start, options, before: text.slice(0, start), after: text.slice(cursor) }
}

// Keep the original replacement range across repeated Tabs, even when cycling
// from a short literal to a longer one with arguments after the cursor.
export function complete(menu, index) {
  const head = menu.before + menu.options[index]
  return { text: head + menu.after, cursor: head.length }
}
