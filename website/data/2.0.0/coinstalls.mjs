// Scope notes from the 2.0.0 add-on pages. Kept separate from standalone passes.
export const clientMods = {
  'chat-patches': 'Chat Patches', 'chat-heads': 'Chat Heads',
  iris: 'Iris', sodium: 'Sodium', embeddium: 'Embeddium', oculus: 'Oculus',
}

const entries = [
  ['chat-patches chat-heads', '1.20.1', 'Fabric', 'solo',
    '旧消息预览正常。重启后头像消失，移除 ChatImage 也可复现。', 'History previews worked. Missing avatars after restart also occurred without ChatImage.'],
  ['chat-patches', '26.1.2 26.2 26.3 26.4 26.4.1', 'Fabric', 'solo',
    '静图与 GIF 预览通过，聊天历史只做了部分检查。', 'PNG and GIF previews passed. History coverage was limited.'],
  ['iris sodium', '1.21.10', 'Fabric', 'solo',
    '单人预览通过，未启用光影。', 'Single-player previews passed with shaders disabled.'],
  ['embeddium oculus', '1.20.1', 'Forge', 'mod',
    '收发和重连通过，包括开启 NeutralV41 的组合。', 'Transfers and reconnects passed, including with NeutralV41 enabled.'],
  ['fuji', '1.21.1 26.2', 'Fabric', 'mod',
    '已验证 chat.style 启用和专服重启，未测双端传图。', 'Verified chat.style activation and server restart. Two-client transfers were untested.'],
  ['styled-chat', '1.20.1', 'Fabric', 'mod',
    '两张图与带颜色的前缀、可点击的后缀可同时交互。', 'Two images worked alongside colored prefixes and clickable suffixes.'],
  ['styled-chat', '1.18.2 1.19 1.19.2 1.19.3 1.19.4 1.20 1.20.2 1.20.3 1.20.4 1.20.5 1.20.6 1.21 1.21.2 1.21.3 1.21.4 1.21.5 1.21.6 1.21.7 1.21.8 1.21.9 1.21.10 26.1.2 26.3 26.4 26.4.1', 'Fabric', 'mod',
    '已验证载入、重启和重载响应，请核对对应的 Styled Chat 构建。', 'Load, restart and reload passed. Match the specific Styled Chat build.'],
  ['no-chat-reports', '1.19 1.20.2', 'Forge', 'mod',
    '部分验证。状态响应缺少有效的 preventsChatReports 布尔值。', 'Partial verification. The status response lacked a valid preventsChatReports boolean.'],
  ['no-chat-reports', '1.19.1', 'Fabric', 'mod', '重启后状态字段检查通过。', 'Status field checked after restart.'],
  ['no-chat-reports', '1.19.2 1.19.3 1.19.4', 'Forge', 'mod', '重启后状态字段检查通过。', 'Status field checked after restart.'],
  ['no-chat-reports', '1.20.4 1.20.6 1.21 1.21.1 1.21.3 1.21.4 1.21.5 26.1.2 26.2 26.3', 'NeoForge', 'mod',
    '重启后状态字段检查通过。', 'Status field checked after restart.'],
  ['essentialsx-chat', '1.20.1', 'Forge', 'Paper',
    '外链预览受 essentials.chat.url 权限影响。请核对权限与修复包。', 'URL previews depend on essentials.chat.url. Check permissions and the corrected build.'],
  ['essentialsx-chat', '1.21.8', '', 'Paper',
    '只核对了权限和收包，未验证该客户端画面。', 'Permission and packet checks only. Client rendering was unverified.'],
  ['sweetchat', '1.21.8', '', 'Leaves',
    '默认规则改写外链，附件引用完整。仅核对收包。', 'Default rules rewrote URLs and kept attachment references intact. Packet checks only.'],
  ['trchat arclight', '1.20.1', 'Forge', 'mod',
    'Arclight 1.0.6 与 Forge 47.3.22 的修复版验证了 TrChat 链接按钮。', 'The corrected build on Arclight 1.0.6 with Forge 47.3.22 passed TrChat link button tests.'],
  ['catserver', '1.16.5 1.18.2', 'Forge', 'mod',
    '单装重启通过，未测双端传图。', 'Standalone restart passed. Two-client transfers were untested.'],
]

export function coinstall(filters, t) {
  if (filters.release !== '2.0.0' || filters.os !== 'Windows') {
    return t('共装档案只覆盖 2.0.0 的 Windows 环境。', 'Add-on records cover only 2.0.0 on Windows.')
  }
  const key = filters.addon.split('.').at(-1)
  const item = entries.find(([names, versions, loader, play]) => names.split(' ').includes(key) &&
    versions.split(' ').includes(filters.mc) && (!loader || loader === filters.loader) && play === filters.play)
  return item ? t(item[4],item[5]) : t('当前筛选没有共装摘要，请核对专项记录。', 'No add-on summary for this selection. Check the detailed records.')
}
