**ChatImage 2.0.0 · Windows x64 · 2026-12-29 至 2026-12-30**

## ChatImage Bukkit {#bukkit}

服务端插件文件为 `ChatImage-2.0.0+1.16.5+bukkit.jar`，文件名中的 1.16.5 是 API 基线。双客户端测试使用它提供 V2 附件服务，玩家需要安装对应的客户端模组。

| 服务端 | 双客户端通过 | 阻塞 | 测试内容 |
| --- | ---: | ---: | --- |
| [Paper](doc:compatibility.servers.paper) | 42 | 3 | 双向 PNG 和 GIF、分块下载、断线重连 |
| [Leaves](doc:compatibility.servers.leaves) | 27 | 1 | 双向 PNG 和 GIF、分块下载、断线重连 |

## 聊天插件共装 {#chat}

以下对照单独记录。协议收包只能说明另一端收到了什么，画面结果以实际运行游戏的版本为准。

| 插件 | 测试环境 | 主要结果 |
| --- | --- | --- |
| [EssentialsX Chat](doc:compatibility.plugins.essentialsx-chat) | Paper 1.20.1、1.21.8 | 链接权限影响网址和附件引用 |
| [SweetChat](doc:compatibility.plugins.sweetchat) | Leaves 1.21.8 | 默认规则改写外链，附件引用完整 |
| [TrChat](doc:compatibility.plugins.trchat) | Arclight 1.20.1 | 修复版通过网站按钮和分段链接预览测试 |

配置方法见[聊天链接排查](doc:server.setup#chat-plugins)。
