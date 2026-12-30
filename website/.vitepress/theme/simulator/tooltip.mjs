// All dimensions in these functions use scaled GUI pixels. Convert to CSS only
// after integer rounding, just like the Forge 1.20.1 render path.
export function imageBox({ width: w, height: h }, mouse, source, config) {
  // Keep room for the frame on small screens, even with settings chosen in
  // a previously larger window. Do not alter the saved slider values.
  const horizontal = Math.floor((w - 13) / 2)
  const vertical = Math.floor((h - 13) / 2)
  const left = Math.min(config.paddingLeft, horizontal)
  const right = Math.min(config.paddingRight, horizontal)
  const top = Math.min(config.paddingTop, vertical)
  const bottom = Math.min(config.paddingBottom, vertical)
  // Multiply before dividing: a 412px source at a limit of 125 otherwise
  // produces 124.999... and loses an entire GUI pixel.
  const maxW = Math.min(config.width, w - left - right - 12, source.width)
  const maxH = Math.min(config.height, h - top - bottom - 12, source.height)
  const width = Math.max(1, Math.min(maxW, Math.floor(source.width * maxH / source.height)))
  const height = Math.max(1, Math.min(maxH, Math.floor(source.height * maxW / source.width)))
  return {
    x: Math.max(0, Math.min(mouse.x + 6, w - width - left - right - 6) - 4),
    y: Math.max(0, Math.min(mouse.y - 6, h - height - top - bottom - 6) - 4),
    width, height, padding: [top + 4, right + 4, bottom + 4, left + 4]
  }
}

export function textBox({ width: w, height: h }, mouse, width, lines) {
  const height = lines > 1 ? lines * 10 : 8
  const left = mouse.x + 12
  const padding = 4
  return {
    x: Math.max(0, (left + width + padding > w ? mouse.x - 12 - width : left) - padding),
    y: Math.max(0, Math.min(mouse.y - 12, h - height - padding) - padding),
    width, height, padding: [padding, padding, padding, padding]
  }
}
