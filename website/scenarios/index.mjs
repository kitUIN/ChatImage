// Documents use these public URLs. Only these exact examples resolve to local assets.
export const cabin = 'https://chatimage.kituin.fun/media/cabin.png'
const pines = 'https://chatimage.kituin.fun/media/pines.png'
const river = 'https://chatimage.kituin.fun/media/river.gif'
export const samples = new Map([cabin, pines, river].map(url => [url, new URL(url).pathname]))

const cq = `[CQ:image,file=cabin.png,url=${cabin}]`
const ci = (name, url = cabin, extra = '') => `[[CICode,url=${url},name=${name}${extra}]]`
const token = 'ci-draft://00000000000000000000000001.png'
const attachment = '[[CICode,url=' + token + ']]'

function example(draft, hint, messages = [draft]) {
  return { draft, hint, messages }
}

export const scenarios = {
  'network-images': {
    controls: ['links'],
    steps: ['preview', 'hideLinks', 'showLinks', 'send'],
    zh: example(cabin, '把鼠标移到绿色的 [图片] 上，或点一下试试。', ['湖边的新家 ' + cabin]),
    en: example(cabin, 'Hover over the green [Image] label—or tap it on touchscreens.', ['Our lakeside home ' + cabin])
  },
  cicode: {
    controls: ['generator'],
    steps: ['preview', 'rename', 'send', 'preview'],
    zh: { ...example('看看我的新家 ' + ci('小屋'), '先悬停看看 [小屋]，再试着把 name=小屋 改成 name=我的家发出去。'), rename: '我的家' },
    en: { ...example('My new home ' + ci('Cabin'), 'Hover over [Cabin], then try changing name=Cabin to name=Home.'), rename: 'Home' }
  },
  cqcode: {
    controls: ['cq'],
    steps: ['preview', 'hideCq', 'showCq', 'send'],
    zh: example(cq, '关掉 CQCode 识别，看看桥接过来的原始消息长什么样。', ['[群聊] ' + cq]),
    en: example(cq, 'Switch off CQCode to see the raw bridged tag underneath.', ['[Bridge] ' + cq])
  },
  commands: {
    controls: ['command'],
    steps: ['send', 'preview', 'defaultName', 'send'],
    zh: example('/chatimage send "小屋" ' + cabin, '按回车试试命令发图，再切到默认名称对比一下。', []),
    en: example('/chatimage send "Cabin" ' + cabin, 'Hit Enter to run the command, then try the default label too.', [])
  },
  book: {
    controls: ['permission'],
    steps: ['preview', 'nextPage', 'preview', 'prompt', 'confirm', 'preview', 'firstPage'],
    zh: {
      hint: '悬停绿色文字看图，点书角的箭头翻页。也可以聚焦书页后按 ← 或 →。',
      pages: [
        { title: '湖畔手记', body: '沿着湖岸走到尽头，\n就能看见我的小屋。\n窗边那盏灯是给你留的。', text: '查看小屋', hover: ci('小屋') },
        { title: '松林小径', body: '屋后有一条小路，\n穿过松林就到了山顶。\n这是我在路上拍的照片。', text: '查看松林', hover: ci('松林', pines, ',nsfw=true') }
      ]
    },
    en: {
      hint: 'Hover over the green text. Click a corner arrow or focus the book and press ← or → to turn the page.',
      pages: [
        { title: 'By the lake', body: 'Follow the shore to my cabin. I left a light in the window for you.', text: 'View cabin', hover: ci('Cabin') },
        { title: 'The pine trail', body: 'A path behind the cabin winds up through the pines. I took this photo on the way.', text: 'View pines', hover: ci('Pines', pines, ',nsfw=true') }
      ]
    }
  },
  'local-images': {
    anchor: 'no-v2',
    controls: ['server', 'sample', 'file'],
    steps: ['send', 'preview', 'noV2', 'send'],
    zh: { ...example('看看我的新家 ' + attachment, '按回车开始模拟上传，中途按 Esc 可以随时取消。', []), token },
    en: { ...example('My new home ' + attachment, 'Press Enter to simulate uploading—hit Esc anytime to cancel.', []), token }
  },
  gif: {
    controls: ['gifRate', 'file'],
    gifRate: 1,
    steps: ['preview', 'slow', 'fast', 'normal'],
    zh: example(river, '鼠标移上去看小鱼跃出水面，调完倍速再悬停感受一下变化。'),
    en: example(river, 'Hover to watch the fish jump, then adjust the speed and hover again.')
  },
  preview: {
    controls: ['size'],
    steps: ['preview', 'shrink', 'nextImage', 'resize'],
    zh: example(ci('宽图') + ' ' + ci('竖图', pines), '分别悬停两个标签，调一下宽高上限和边距再对比。'),
    en: example(ci('Wide') + ' ' + ci('Tall', pines), 'Hover over both labels, tweak the size limits and padding, then compare.')
  },
  confirmation: {
    controls: ['permission'],
    steps: ['preview', 'prompt', 'deny', 'preview', 'prompt', 'confirm', 'preview'],
    zh: example(ci('小屋', cabin, ',nsfw=true'), '点一下 [小屋]，先选取消试试，再点一次确认查看。'),
    en: example(ci('Cabin', cabin, ',nsfw=true'), 'Click [Cabin], try canceling first, then click again to confirm.')
  },
  retry: {
    controls: ['retry'],
    steps: ['preview', 'retry'],
    zh: example(cabin, '先悬停触发一次超时提示，再按住 Ctrl 或 ⌘ 点击标签重试。'),
    en: example(cabin, 'Hover to trigger a timeout, then Ctrl-click or ⌘-click the label to retry.')
  },
  playground: {
    anchor: 'game-settings',
    controls: ['links', 'cq', 'server', 'file', 'clear'],
    steps: ['mix', 'send', 'preview', 'nextImage'],
    zh: { ...example('', '在这里随便混排文字、链接和图片码，也可以直接拖图进来试。', []), mix: ci('河流', river) + ' 和 ' + cabin },
    en: { ...example('', 'Mix text, URLs, and image codes freely—or drag your own image in.', []), mix: ci('River', river) + ' and ' + cabin }
  }
}

// Preview fixture. Changing the demo does not change the documented game default.
export const previewGifPatch = { gifRate: 0.5 }
