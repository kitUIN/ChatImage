import { builds } from './builds.mjs'

const version = '2.0.0'
const date = '2026-12-29'
const rows = []
for (const [loader, build, declaredVersions, sha256] of builds) {
  // NeoForge's 1.21.0 file targets Minecraft 1.21. Keep its file name intact.
  const target = build === '1.21.0' ? '1.21' : build
  const declared = declaredVersions.split(' ')
  for (const minecraft of new Set([...declared, target])) {
    rows.push({
      version, date, loader, minecraft, build, sha256,
      jar: 'ChatImage-' + version + '+' + build + '+' + loader.toLowerCase() + '.jar',
      system: null, side: 'both', thirdParty: null,
      status: minecraft === target ? 'built' : 'pending',
      declared: declared.includes(minecraft),
      mismatch: !declared.includes(target),
    })
  }
}

// Each run identifies its own JAR. The package list and the game tests used
// different builds with the same file name.
const forge = {
  version, date, loader: 'Forge', loaderVersion: '47.4.32', minecraft: '1.20.1',
  system: 'Windows', arch: 'x64', java: 17, thirdParty: null,
  jar: 'ChatImage-2.0.0+1.20.1+forge.jar', status: 'verified',
}
const singlePlayerAndRestart = 'a7c00f361605e9124bb98d09f5ea26b70837b3f6611dac46c8fd806116ccef38'
rows.unshift(
  {
    ...forge, side: 'client',
    sha256: '513706e8abe2fd3f35d46d44fc7d9a8529b981eb6f3f3c49d30da9a6d0f50d61',
    note: {
      zh: '客户端聊天与设置实测通过，修改动图倍速并重载配置后依然正常生效。',
      en: 'Client chat and settings checks passed, and playback rate changes persisted after reloading the config.',
    },
  },
  {
    ...forge, side: 'both',
    sha256: '07189b333168ac71a07f4c317896e74b1dffc0548c95f85af0102c16f95039d7',
    note: {
      zh: '本机专用服搭配双客户端实测通过：包含 PNG、GIF 双向传输、发图人离线后首次查看、断线重连和草稿保留。',
      en: 'Local dedicated server with two clients passed checks for two-way PNG/GIF transfers, first view after sender disconnect, reconnecting, and draft preservation.',
    },
  },
  {
    ...forge, side: 'client', sha256: singlePlayerAndRestart,
    note: {
      zh: '单人模式实测通过：包含启动、进世界、聊天、命令、图片与 GIF 预览、内置服附件传输以及历史消息恢复。',
      en: 'Single-player checks passed for startup, joining a world, chat, commands, image/GIF previews, integrated-server attachments, and history recovery.',
    },
  },
  {
    ...forge, side: 'server', sha256: singlePlayerAndRestart,
    note: {
      zh: '该构建的专用服务器已验证正常启动与重启后的世界持久化，两项均通过。',
      en: 'Dedicated server verification for this build covered startup and world persistence across restarts; both passed.',
    },
  },
)

export const compatibility = {
  version, date, rows,
  limitations: [
    {
      status: 'unsupported', system: 'macOS', side: 'client',
      note: {
        zh: 'macOS 客户端暂不支持粘贴剪贴板图片，请直接拖入文件；Windows 和 Linux 粘贴依赖 AWT 剪贴板权限。',
        en: 'Clipboard image pasting is not supported on macOS yet—drag and drop files instead. Windows and Linux pasting requires AWT clipboard access.',
      },
    },
  ],
  integrations: [
    {
      id: 'mods', title: { zh: '模组', en: 'Mods' }, status: 'partial', page: 'compatibility.mods',
      note: {
        zh: '下列模组的测试范围各不相同。共装结果按 Minecraft 版本、加载器和安装端列出，未列结果的组合仍待验证。',
        en: 'Coverage varies by mod. See the results for each Minecraft version, loader and installation side. Unlisted combinations remain unverified.',
      },
      projects: [
        { name: 'Chat Heads' }, { name: 'No Chat Reports' }, { name: 'Styled Chat' },
        { name: 'Fuji' }, { name: 'Mod Menu' },
        { name: 'Chat Patches', id: 'chatpatches', url: 'https://modrinth.com/mod/chatpatches' },
        { name: 'Modern UI' }, { name: 'Sodium' }, { name: 'Embeddium' },
        { name: 'Iris' }, { name: 'Oculus' },
      ],
    },
    {
      id: 'plugins', title: { zh: '插件', en: 'Plugins' }, status: 'partial', page: 'compatibility.plugins',
      note: {
        zh: 'ChatImage Bukkit 在 Paper、Leaves 纯插件服上完成双客户端传图。混合服（Arclight、Mohist、CatServer）和聊天插件的结果分别记录。',
        en: 'ChatImage Bukkit completed two-client transfers on Paper and Leaves. Hybrid servers (Arclight, Mohist and CatServer) and chat plugins have separate records.',
      },
    },
    {
      id: 'third-party', title: { zh: '第三方', en: 'Third-party integrations' },
      note: {
        zh: '以下第三方项目仅供接入参考，无需兼容性测试，链接不代表官方已验证支持。',
        en: 'Listed for integration reference only—outside our compatibility test scope and not an official verification claim.',
      },
      projects: [
        { name: 'QueQiao', url: 'https://github.com/17TheWord/QueQiao' },
        { name: 'ChatBridge - CQCode', url: 'https://github.com/TISUnion/ChatBridge' },
        { name: 'mc-plugin - Yunzai', url: 'https://github.com/CikeyQi/mc-plugin' },
      ],
    },
  ],
}
