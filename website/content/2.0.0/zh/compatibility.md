## 双客户端实测 {#choose}

2026-12-29 至 12-30，ChatImage 2.0.0 在 Windows x64 上完成 **69 组双客户端测试，全部通过**。另有 4 组受版本条件限制，未启动。点开服务端名称，查看每个 Minecraft 版本的测试日期、加载器和结果。

| 服务端 | Fabric 通过 | Forge 通过 | NeoForge 通过 | 阻塞 |
| --- | ---: | ---: | ---: | ---: |
| [Paper](doc:compatibility.servers.paper) | 23 | 9 | 10 | 3 |
| [Leaves](doc:compatibility.servers.leaves) | 14 | 6 | 7 | 1 |

在[客户端实测表](doc:compatibility.clients#results)中选择你的游戏版本和加载器。混合服请直接查 [CatServer](doc:compatibility.servers.catserver)、[Arclight](doc:compatibility.servers.arclight) 或 [Mohist](doc:compatibility.servers.mohist)。聊天模组和插件有单独的共装记录。

[构建与基础环境查询](#matrix)保留早期构建和单项测试。同名 JAR 的 SHA-256 可能不同，实测结果只适用于记录中的成品。下载与发布情况见[安装指南](doc:start.install#download)。

## 系统差异与测试范围 {#limits}

- **操作系统**：macOS 客户端不支持剪贴板贴图，需要[直接拖放文件](doc:guide.paste#drop)；Windows 和 Linux 的粘贴功能依赖 AWT 剪贴板。无论用什么系统，网络图和本地附件对[服务端的要求](doc:server.setup)都是一样的。
- **模组、插件与第三方**：构建表收录 Fabric、Forge、NeoForge [模组](#mods)。Bukkit 服主可以看[插件](#plugins)一栏，再按[服务端指南](doc:server.setup#check)检查部署。[第三方项目](#third-party)列表只供接入参考。

## 与聊天模组或插件共用时怎样排查 {#chat-addons}

如果图片链接被改写，先看 [EssentialsX Chat、SweetChat 和 TrChat 的配置对照](doc:server.setup#chat-plugins)。自己开发消息桥时可以按[接入检查清单](doc:developer.integration#check)验证。

若游戏无法启动，在独立实例中固定 Minecraft、加载器和 Java 版本，分别单装 ChatImage、单装目标模组、最后共装，两边都保留所需前置。以下是 ChatImage 2.0.0 测试中的特定组合。

| 环境 | 排查结果 |
| --- | --- |
| Fabric 1.19 + Chat Patches 1.19-1.5.1 | 若日志提到 `wmch` 缺少 Cloth Config，补齐 Cloth Config 8.3.164 后可进入单人世界 |
| Fabric 1.20.5、1.21、1.21.2 + Chat Patches | YACL 要与实际游戏版本及 Fabric API 匹配。单人验证通过的 YACL 依次为 `3.4.2+1.20.5-fabric`、`3.6.2+1.21-fabric`、`3.6.2+1.21.2-fabric` |
| Fabric 1.21.2 + Styled Chat 2.6.1+1.21 | 单装也在 `TameableEntityMixin` 注入时失败。换用 [2.7.0+1.21.2](doc:compatibility.mods.styled-chat) 后复测通过 |

### 聊天历史与头像 {#history}

在 Fabric 1.20.1 的离线测试中，Chat Patches 8.0.1 与 Chat Heads 0.15.9 共装时，重启后旧消息的头像消失。移除接收端 ChatImage 也能复现。装有 ChatImage 时，新消息头像和历史图片预览正常。

Fabric 1.20.6 的 Chat Patches 206.6.7-secure 在先退出世界、再关闭客户端时出现保存异常，直接在世界内正常关游戏的对照能保存记录。

### 服务端状态与停服警告 {#server-checks}

- 在 Minecraft 1.20.2、Forge 48.1.0 上，No Chat Reports 2.3.1 单装和共装时，状态响应都没有 `preventsChatReports` 字段。两种组合下，接收端都收到了转换成系统消息的普通聊天和 CICode，文字完整。仅装 ChatImage 时收到的是玩家聊天。该对照使用离线角色，未验证在线签名或举报流程。
- Arclight 1.21.1 注销频道后，全局列表可能仍有名称。请核对具体插件的注册和监听器，独立测试插件也能留下名称。
- Arclight 1.20.1 上，TrChat 2.5.2 和 PlaceholderAPI 2.12.3 的停服线程警告在移除 ChatImage 后仍出现。反馈时请附上[脱敏日志和单装对照](doc:faq#report)。
