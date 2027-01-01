## 实测概览 {#choose}

- **ChatImage 2.0.1** 在 Windows x64 上完成 **1000 项实测，全部通过**。其中 24 项使用[预发布或实验版服务端](doc:compatibility.reports.v201#plugin-builds)。可查看 [2.0.1 测试结果](doc:compatibility.reports.v201) 或按加载器查询 [Fabric](doc:compatibility.clients.fabric)、[Forge](doc:compatibility.clients.forge)、[NeoForge](doc:compatibility.clients.neoforge) 功能矩阵。
- **ChatImage 2.0.0**（Windows x64）：完成 **69 组插件服双客户端测试，全部通过**，另有 4 组受阻。

| 服务端（2.0.0） | Fabric 通过 | Forge 通过 | NeoForge 通过 | 受阻 |
| --- | ---: | ---: | ---: | ---: |
| [Paper](doc:compatibility.servers.paper) | 23 | 9 | 10 | 3 |
| [Leaves](doc:compatibility.servers.leaves) | 14 | 6 | 7 | 1 |

混合服请直接查 [CatServer](doc:compatibility.servers.catserver)、[Arclight](doc:compatibility.servers.arclight) 或 [Mohist](doc:compatibility.servers.mohist)。下方[构建与基础环境查询](#matrix)保留 2.0.0 的构建声明与单项记录；下载说明见[安装指南](doc:start.install#download)。

## 系统差异与测试范围 {#limits}

- **操作系统**：macOS 客户端不支持剪贴板贴图，请[直接拖放文件](doc:guide.paste#drop)；Windows 和 Linux 的粘贴功能依赖 AWT 剪贴板。所有系统的网络图和本地附件对[服务端的要求](doc:server.setup)一致。
- **模组、插件与第三方**：下方列出 [模组](#mods)、[插件](#plugins) 与[第三方项目](#third-party)兼容参考；Bukkit 服主可先对照[服务端指南](doc:server.setup#check)。

## 聊天模组与插件共装注意项 {#chat-addons}

图片链接被改写时，请对照 [EssentialsX Chat、SweetChat 和 TrChat 配置](doc:server.setup#chat-plugins)；自建消息桥可参考[接入检查清单](doc:developer.integration#check)。

启动冲突时请固定游戏、加载器与 Java 版本并补齐所需前置。以下为 2.0.0 已记录的特定组合：

| 环境 | 兼容说明 |
| --- | --- |
| Fabric 1.19 + Chat Patches 1.19-1.5.1 | 缺少 Cloth Config 时补齐 `8.3.164` 可正常进入单人世界 |
| Fabric 1.20.5 / 1.21 / 1.21.2 + Chat Patches | YACL 需匹配游戏版本与 Fabric API，已通过版本依次为 `3.4.2+1.20.5-fabric`、`3.6.2+1.21-fabric`、`3.6.2+1.21.2-fabric` |
| Fabric 1.21.2 + Styled Chat | 2.6.1+1.21 存在注入异常，请使用 [2.7.0+1.21.2](doc:compatibility.mods.styled-chat) |

### 聊天历史与头像 {#history}

- Fabric 1.20.1 共装 Chat Patches 8.0.1 与 Chat Heads 0.15.9 时，新消息头像和历史图片预览正常；重启后旧消息头像消失（移除 ChatImage 同样出现）。
- Fabric 1.20.6 使用 Chat Patches 206.6.7-secure 时，先退回主菜单再关闭游戏可能保存异常，在世界内直接关闭游戏可正常保存。

### 服务端状态与停服警告 {#server-checks}

- Forge 1.20.2 共装 No Chat Reports 2.3.1 时，聊天与 CICode 文本完整（转为系统消息），但状态响应不含 `preventsChatReports` 字段（单装 NCR 同样如此）。
- Arclight 1.21.1 注销频道后全局列表可能残留名称；Arclight 1.20.1 上 TrChat 2.5.2 与 PlaceholderAPI 2.12.3 的停服线程警告与 ChatImage 无关。反馈请附[脱敏日志](doc:faq#report)。
