// Public labels for compatibility test categories, scenarios, statuses and blockers.
export const groups = {
  native: ['原生基础', 'Native basics'],
  bukkit: ['纯 Bukkit', 'Bukkit only'],
  solo: ['单人扩展', 'Single-player features'],
  network: ['联机扩展', 'Network resilience'],
  legacy: ['基础记录', 'Baseline records'],
  'source-solo': ['单人世界', 'Single-player'],
  'source-server': ['双客户端联机', 'Two clients on a dedicated server'],
}

export const scenarios = {
  minimal: ['单人基础', 'Single-player basics', 'boot world chat media gif'],
  'with-api': ['完整 Fabric API', 'Full Fabric API', 'boot world chat media gif'],
  'mod-server': ['专服启动与重启', 'Server startup & restart', 'S01 S02'],
  'network-full': ['双向传图与重连', 'Two-way transfers & reconnect', 'N01 N02 N03 N04 N05 N06 R01'],
  transfer: ['专服启动与双向传图', 'Server startup and two-way transfers'],
  K15: ['插件启用与重启', 'Plugin startup & restart', 'S01 S02'],
  K16: ['插件服双向传图', 'Plugin server transfers', 'N01 N02 N03 N04 N05 R01'],
  'single-view': ['解析与预览', 'Parsing & previews', 'commands parse confirm layout history reload recovery'],
  'single-input': ['输入与草稿', 'Input & drafts', 'drop paste-text paste-image draft multi'],
  'single-attachment': ['附件回读', 'Attachment retrieval', 'attachment'],
  'single-settings': ['设置持久化', 'Settings persistence', 'settings'],
  'single-life': ['取消与重进', 'Cancel & rejoin', 'cancel rejoin'],
  'single-preview': ['旧版聊天预览', 'Legacy chat preview', 'preview'],
  R02: ['并发发送', 'Concurrent sends'],
  R03: ['编码协商', 'Encoding negotiation'],
  R04: ['无服务端支持降级', 'Fallback without server'],
  R05: ['下载中重启服务端', 'Server restart during download'],
  R06: ['引用过期处理', 'Expired reference'],
  R07: ['磁盘写入故障恢复', 'Disk write recovery'],
  baseline: ['单项实测', 'Baseline check', ''],
}

export const statuses = {
  pass: ['通过', 'Passed'],
  fail: ['失败', 'Failed'],
  hold: ['受阻', 'Blocked'],
  missing: ['无记录', 'No record'],
}

export const reasons = {
  LATEST_ONLY: ['仅有 Latest 构建，暂无稳定版加载器。', 'Only a Latest build is listed without a stable loader release.'],
  PRERELEASE_ONLY: ['仅有预发布加载器，暂无稳定构建。', 'Only a prerelease loader build is available.'],
  CORE: ['服务端核心缺少可用的稳定构建。', 'No eligible stable server build is available.'],
}
