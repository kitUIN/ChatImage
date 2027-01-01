export const playbackRate = { key: 'gifRate', label: 'gif', min: 0.1, max: 4, step: 0.05 }
export const fileLimit = { key: 'fileLimitMiB', label: 'file.size', min: 1, max: 16 }
export const defaultLimitMiB = 10
export const formatRate = value => value.toFixed(2) + '×'
export const frameDelay = (milliseconds, rate) => (milliseconds || 100) / rate

// ConfigScreen and LimitPaddingScreen, in row-major keyboard order.
// The in-game NSFW warning button is the inverse of the "nsfw" config value.
export const mainOptions = [
  { key: 'nsfw', label: 'nsfw', inverted: true },
  playbackRate,
  { key: 'timeout', label: 'timeout', min: 3, max: 60 },
  { key: 'size', label: 'padding' },
  { key: 'cq', label: 'cq' },
  { key: 'links', label: 'uri' },
  { key: 'dragUseCicode', label: 'drag' },
  { key: 'dragImage', label: 'image.drag' },
  { key: 'experimentalTextComponentCompatibility', label: 'experimental.component' },
  { key: 'autoUseFileName', label: 'filename' },
  fileLimit
]

export function sizeOptions({ width, height }) {
  return [
    { key: 'paddingLeft', label: 'left.padding', min: 0, max: Math.floor(width / 2) },
    { key: 'paddingRight', label: 'right.padding', min: 0, max: Math.floor(width / 2) },
    { key: 'paddingTop', label: 'top.padding', min: 0, max: Math.floor(height / 2) },
    { key: 'paddingBottom', label: 'bottom.padding', min: 0, max: Math.floor(height / 2) },
    { key: 'width', label: 'width.limit', min: 1, max: width },
    { key: 'height', label: 'height.limit', min: 1, max: height }
  ]
}

export function displayValue(option, value) {
  if (option.key === 'gifRate') return formatRate(value)
  return option.inverted ? !value : value
}

export function fraction(option, value) {
  return Math.min(1, Math.max(0, (value - option.min) / Math.max(1, option.max - option.min)))
}

export function sliderValue(option, position) {
  const step = option.step ?? 1
  const ticks = Math.round((option.max - option.min) / step)
  const tick = Math.round(Math.max(0, Math.min(1, position)) * ticks)
  return Number((option.min + tick * step).toFixed(2))
}

// Cycle through the controls on the active game screen.
export function cycleFocus(event) {
  const widgets = Array.from(event.currentTarget.querySelectorAll('button, input[type="range"], input[type="text"]'))
  const step = event.shiftKey ? -1 : 1
  const current = widgets.indexOf(document.activeElement)
  const next = current < 0 ? (step > 0 ? 0 : widgets.length - 1) : (current + step + widgets.length) % widgets.length
  widgets[next]?.focus()
}
