// ChatImageCode 2.0.0 ChatImageConfig.validate() sets the JSON limits.
// SliderSetting imposes narrower limits in the in-game UI.
const text = (zh, en) => ({ zh, en })
const pixels = text('界面像素', 'GUI px')
const mib = text('MiB', 'MiB')
const integer = (min, unit, max = 2147483647) => ({ min, max, unit })
const toggle = { type: 'boolean' }

function field(group, key, title, description, initial, example, limits = toggle) {
  return { group, key, title, description, default: initial, example, type: 'integer', ...limits }
}

const groups = [
  {
    id: 'parsing',
    title: text('聊天识别', 'Chat recognition'),
    effect: text('保存或重载后，已有聊天记录也会立刻刷新显示。', 'Saving or reloading refreshes existing chat messages right away.'),
  },
  {
    id: 'preview',
    title: text('图片预览', 'Image previews'),
    effect: text('保存或重载后，下一次悬停看图时生效。', 'Changes apply the next time you hover to preview an image.'),
  },
  {
    id: 'input',
    title: text('拖放和粘贴', 'Dropping and pasting'),
    effect: text('保存或重载后，下一次拖入或粘贴图片时生效。', 'Changes apply to the next image you drop or paste.'),
  },
  {
    id: 'requests',
    title: text('读取和下载', 'Reading and downloading'),
    effect: text('新发起的网络图请求立即生效；V2 附件上限会在连接服务器时协商。', 'New web image requests pick this up right away; V2 attachment limits negotiate on connect.'),
  },
  {
    id: 'storage',
    title: text('会话缓存', 'Session cache'),
    effect: text('保存或重载后更新缓存上限；断开服务器时会自动清理本次会话缓存。', 'Saving or reloading updates cache limits; disconnecting clears the session cache.'),
  },
]

const fields = [
  field('parsing', 'checkImageUri', text('识别图片链接', 'Recognize image URLs'),
    text('自动把裸 HTTP(S) 图片链接和 ci:// 附件引用转成图片名。关掉后 CICode 依然可用。', 'Automatically turns bare HTTP(S) image URLs and ci:// references into preview labels. Explicit CICode still works with this off.'), true, false),
  field('parsing', 'cqCode', text('识别 CQ 图片码', 'Recognize CQ images'),
    text('关掉后会原样保留整段 CQ 码，里面的网址也不会被单独识别。', 'Turn off to leave CQ tags as plain text without extracting their inner URLs.'), true, false),
  field('parsing', 'experimentalTextComponentCompatibility', text('跨文本组件识别', 'Match across text components'),
    text('尽量拼回被聊天插件拆成多段颜色的图片码。遇到聊天格式异常时可以关掉排查。', 'Stitches image codes split across styled chat segments by plugins. Try turning this off if formatting looks unusual.'), true, false),

  field('preview', 'nsfw', text('直接预览需要确认的图片', 'Skip the preview warning'),
    text('保持 false 时，标有 nsfw=true 的图片会先弹窗提醒；改成 true 会直接跳过确认。', 'Keep false to prompt before loading images marked nsfw=true; set to true to skip the confirmation.'), false, false),
  field('preview', 'gifRate', text('动图倍速', 'Playback rate'),
    text('同时控制 GIF 和动态 WebP 的播放速度：1.00× 原速、0.50× 半速、2.00× 双倍速。游戏内滑块每档 0.05×。',
      'Controls both GIF and animated WebP speed (1.00× original, 0.50× half, 2.00× double). The in-game slider moves in 0.05× steps.'), 1, 0.5,
    { type: 'number', min: 0.1, max: 4, unit: text('倍', '×') }),
  field('preview', 'limitWidth', text('预览宽度上限', 'Maximum preview width'),
    text('按原图比例缩小，不会把小图拉大。游戏滑块最高到当前界面宽度。', 'Scales down proportionally without stretching small images. The in-game slider caps at the GUI width.'), 125, 180, integer(1, pixels)),
  field('preview', 'limitHeight', text('预览高度上限', 'Maximum preview height'),
    text('按原图比例缩小，不会把小图拉大。游戏滑块最高到当前界面高度。', 'Scales down proportionally without stretching small images. The in-game slider caps at the GUI height.'), 125, 150, integer(1, pixels)),
  ...[
    ['Left', '左', 'Left', '宽', 'width'],
    ['Right', '右', 'Right', '宽', 'width'],
    ['Top', '上', 'Top', '高', 'height'],
    ['Bottom', '下', 'Bottom', '高', 'height'],
  ].map(([key, zh, en, size, dimension]) =>
    field('preview', 'padding' + key, text(zh + '边距', en + ' padding'),
      text('图片到提示框边缘的留白，建议保持在游戏滑块范围内（0 到界面' + size + '度的一半）。',
        'Spacing between the image and tooltip edge. Keeping it within the slider range (0 to half the GUI ' + dimension + ') works best.'),
      1, 4, integer(-2147483648, pixels))),

  field('input', 'dragImage', text('接受拖入的图片', 'Accept dropped images'),
    text('开启后可以把图片直接拖进聊天栏，按回车时再上传。', 'Lets you drag image files straight into chat; uploading starts when you press Enter.'), true, false),
  field('input', 'dragUseCicode', text('拖入时使用 CICode', 'Use CICode for drops'),
    text('关掉后拖入图片只插入裸占位符，上传后发裸 ci:// 引用。两种写法都需要 V2。', 'Turn off to insert a bare placeholder and send a bare ci:// reference after upload. Both require V2.'), true, false),
  field('input', 'pasteImageUseCicode', text('粘贴时使用 CICode', 'Use CICode for pastes'),
    text('关掉后粘贴图片只插入裸占位符，上传后发裸 ci:// 引用。粘贴依赖 AWT，macOS 请改用拖放。', 'Turn off to send a bare ci:// reference after upload. Clipboard pasting requires AWT; use drag and drop on macOS.'), true, false),
  field('input', 'autoUseFileName', text('自动使用文件名', 'Use file names'),
    text('拖入或粘贴文件时，自动去掉最后一个扩展名填进 CICode（别人能看到，发前可改）。直接粘贴截图仍用默认名。',
      'Fills CICode name with the file name minus its last extension (visible to others, editable before sending). Pasted screenshots keep the default label.'), false, true),

  field('requests', 'timeout', text('网络图片超时', 'Network image timeout'),
    text('限制网络图片的连接、读取和总耗时，游戏内滑块范围 3–60 秒。', 'Caps HTTP connection, read, and total request time for web images. The in-game slider runs from 3 to 60 seconds.'),
    60, 30, integer(1, text('秒', 's'), 2147483)),
  field('requests', 'MaxFileSize', text('单张图片大小上限', 'Image file size limit'),
    text('限制接收图片和单人世界上传（联机上传看服务器配置）。滑块范围 1–16 MiB、默认 10 MiB，修改后需重连或重进世界；V2 硬上限 16 MiB。',
      'Caps downloads and single-player uploads (the server sets multiplayer upload limits). Slider runs 1–16 MiB (default 10 MiB, V2 cap 16 MiB); reconnect or reopen your world after changing.'),
    10240, 5120, integer(1, text('KiB', 'KiB'))),

  field('storage', 'cachePath', text('缓存目录', 'Cache directory'),
    text('存放历史图片缓存和剪贴板临时文件的目录，请确保有写入权限（网页无法检测本机权限）。', 'Folder for session image cache and temporary clipboard files. Pick a writable path (this page cannot check local permissions).'),
    'ChatImageCache', 'ImageCache', { type: 'string' }),
  field('storage', 'maxTextureMemoryMB', text('纹理内存预算', 'Texture budget'),
    text('限制显存中的图片纹理预算；若某张图没有其他副本，仍会暂时保留，实际占用可能略超预算。', 'Memory budget for GPU textures; a texture is kept if no other copy exists, so usage can briefly exceed this.'), 128, 256, integer(0, mib)),
  field('storage', 'maxMemoryMB', text('原图内存预算', 'Original image memory'),
    text('限制内存里暂存的原图大小；空间不够时会尽量转存到磁盘。', 'Memory budget for compressed original images; spills over to disk cache when full.'), 64, 128, integer(0, mib)),
  field('storage', 'diskCacheEnabled', text('启用历史图片磁盘缓存', 'Cache image history on disk'),
    text('关掉后不再把新看过的历史图片写入硬盘，但剪贴板粘贴仍可能产生临时文件。', 'Turn off to stop writing newly viewed history images to disk (clipboard pasting may still use temporary files).'), true, false),
  field('storage', 'maxDiskCacheMB', text('磁盘缓存预算', 'Disk cache budget'),
    text('启用磁盘缓存时生效，设为 0 表示不再给新原图分配硬盘缓存空间。', 'Applies when disk caching is enabled; set to 0 to avoid allocating disk space for new originals.'), 1024, 512, integer(0, mib)),
]

export const config = { version: '2.0.0', filename: 'chatimageconfig.json', groups, fields }
