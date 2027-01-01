// IDs are permanent. A path, title or tag can change without moving the source.
export const groups = {
  start: ['入门', 'Get started'],
  guide: ['使用指南', 'Guides'],
  reference: ['配置与参考', 'Reference'],
  server: ['服主指南', 'Server setup'],
  compatibility: ['兼容性', 'Compatibility'],
  faq: ['常见问题', 'Troubleshooting'],
  developer: ['开发者', 'Developers']
}

export const tags = {
  loaders: ['Fabric', 'Forge', 'NeoForge'],
  systems: ['Windows', 'Linux', 'macOS']
}

const universal = [...tags.loaders, ...tags.systems]
export function topic(id, zh, en, keywords = '', options = {}) {
  return {
    id, title: { zh, en }, keywords, group: id.split('.')[0],
    path: id.replaceAll('.', '/'), tags: universal, ...options
  }
}

function guide(id, zh, en, keywords) {
  return topic('guide.' + id, zh, en, keywords, { scenario: id })
}

function serverReport(name, keywords, loaders = tags.loaders) {
  return topic('compatibility.servers.' + name.toLowerCase(), name, name, keywords, {
    parent: 'compatibility.servers', tags: [...loaders, 'Windows'],
    k16: ['Paper', 'Leaves'].includes(name) ? name : undefined,
  })
}

function addonReport(section, slug, name, loaders = tags.loaders) {
  const parent = 'compatibility.' + section
  return topic(parent + '.' + slug, name, name, slug, { parent, tags: [...loaders, 'Windows'] })
}

const tested = [...tags.loaders, 'Windows']
const testPage = (parent, slug, zh, en, keywords, loaders = tags.loaders) =>
  topic(parent + '.' + slug, zh, en, keywords, { parent, tags: [...loaders, 'Windows'] })

export const pages = [
  topic('start.quick', '快速开始', 'Quick start', '发图 第一张图片 first image'),
  topic('start.install', '安装与依赖', 'Installation', '下载 模组 放哪 download dependencies'),
  topic('start.upgrade', '从 1.x 升级', 'Upgrading from 1.x', '迁移 migration gifSpeed'),
  guide('network-images', '网络图片', 'Image URLs', '发图 图片链接 URL HTTP HTTPS'),
  guide('cicode', 'CICode 发图', 'Send CICode', '图片码生成器 名称 前后缀 generator'),
  guide('cqcode', 'CQCode 桥接', 'CQCode bridges', 'QQ 群聊'),
  guide('commands', '命令发图', 'Send with commands', '/chatimage send /chatimage url 指令预选 Tab 补全 autocomplete'),
  guide('book', '成书模拟器', 'Written book simulator', '书页 书本 翻页 悬浮提示 written_book show_text hoverEvent change_page'),
  guide('local-images', '本地图片', 'Local images', '附件 上传 file upload V2'),
  guide('gif', 'GIF 和动态 WebP', 'GIF and animated WebP', 'GIF 太快 动图倍速 gifRate playback speed'),
  guide('preview', '预览大小与边距', 'Size and padding', '预览框 宽度 高度 dimensions'),
  guide('confirmation', '查看确认', 'View confirmation', 'NSFW 确认查看'),
  guide('retry', '加载失败与重试', 'Retry a preview', 'Ctrl Command timeout'),
  guide('playground', '自由试验', 'Playground', '自由实验 测试 sandbox'),
  topic('guide.paste', '拖放与粘贴', 'Drop and paste', '剪贴板 粘贴没反应 文件名 clipboard AWT filename'),
  topic('reference.commands', '命令与快捷键', 'Commands and shortcuts', '/chatimage help reload End'),
  topic('reference.cicode', 'CICode 参数', 'CICode parameters', '语法 规范 转义 syntax escaping'),
  topic('reference.cqcode', 'CQCode 语法', 'CQCode syntax'),
  topic('reference.links', '图片链接识别', 'URL detection', '扩展名 格式 formats'),
  topic('reference.config', '设置与配置文件', 'Configuration', '配置生成器 重载 JSON settings'),
  topic('reference.cache', '缓存与资源占用', 'Cache and memory', '内存 显存 帧数 像素 disk texture frames pixels'),
  topic('server.setup', '检查服务器设置', 'Server requirements', '服主 服务端 安装 插件 混合端 Bukkit server setup hybrid'),
  topic('server.attachments', '附件传输与保留', 'Attachment limits', 'V2 权限 大小 过期 服务端缓存 serverCache maxFiles retention'),
  topic('server.proxy', '代理与排错', 'Proxy diagnostics', '代理服 proxy'),
  topic('compatibility', '兼容性查询', 'Compatibility matrix', '游戏版本 加载器 操作系统 模组 Minecraft mods'),
  topic('compatibility.clients', '客户端', 'Clients', '双客户端 图片传输 预览 重连 K16 R01', { tags: tested, k16: 'all' }),
  ...tags.loaders.map(name => testPage('compatibility.clients', name.toLowerCase(), name, name, '功能矩阵 feature matrix', [name])),
  topic('compatibility.servers', '服务端', 'Servers', '服务端核心 插件服 混合服 Bukkit hybrid', { tags: tested }),
  testPage('compatibility.servers', 'native', '原生模组服', 'Mod servers', '专服 互通 双向传图 N06 R01'),
  serverReport('Paper', '纯插件服 K16 Bukkit PaperMC'),
  serverReport('Leaves', '纯插件服 K16 Bukkit 内建频道'),
  serverReport('CatServer', '猫端 混合服 双装 插件单装 K15 K18 hybrid', ['Forge']),
  serverReport('Arclight', '混合服 双装 自停 K18 hybrid'),
  serverReport('Mohist', '混合服 阻塞 hybrid', ['Forge']),
  topic('compatibility.mods', '模组', 'Mods', '第三方模组 共装 依赖 ChatPatches mods', { tags: tested }),
  addonReport('mods', 'styled-chat', 'Styled Chat', ['Fabric']),
  addonReport('mods', 'no-chat-reports', 'No Chat Reports'),
  addonReport('mods', 'fuji', 'Fuji', ['Fabric']),
  topic('compatibility.plugins', '插件', 'Plugins', 'Bukkit 聊天插件 权限 链接改写 chat plugins', { tags: tested }),
  addonReport('plugins', 'essentialsx-chat', 'EssentialsX Chat'),
  addonReport('plugins', 'sweetchat', 'SweetChat'),
  addonReport('plugins', 'trchat', 'TrChat', ['Forge']),
  topic('compatibility.issues', '已知限制与排查', 'Known limitations', 'Fabric API 依赖 故障 驱动 兼容性问题 troubleshooting'),
  topic('compatibility.reports', '版本测试报告', 'Test reports', '实测快照 测试报告 导出 CSV JSON', { tags: tested }),
  testPage('compatibility.reports', 'v201', '2.0.1 测试结果', '2.0.1 test results', '1017 1.21.7 1.21.8 1.21.9 1.21.10 1.21.11 Bukkit 单人 联机 Fabric Forge NeoForge Paper Leaves'),
  testPage('compatibility.reports', 'v200', '2.0.0 测试结果', '2.0.0 test results', 'Paper Leaves K16'),
  testPage('compatibility.reports', 'compare', '版本对照', 'Compare versions', '历史对比 K16 changes'),
  topic('faq', '常见问题', 'Troubleshooting', '排错 反馈 粘贴没反应 提交问题 FAQ issues'),
  topic('developer.style', '文本与悬浮事件', 'Text and hover events', 'ChatImageStyle hoverEvent'),
  topic('developer.integration', '第三方接入', 'Integrations', '插件 API'),
  topic('developer.protocol', '附件协议 V2', 'Attachment protocol V2'),
  topic('developer.contribute', '贡献指南', 'Contributing', '构建 测试 build test')
]

export const legacy = {
  '/wiki/chatimage/quick/': 'start.quick',
  '/wiki/chatimage/code/': 'reference.cicode',
  '/wiki/chatimage/style/': 'developer.style',
  '/wiki/chatimage/error/': 'faq'
}
