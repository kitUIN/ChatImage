**ChatImage 2.0.0 · Windows x64 · 2026-12-29 至 2026-12-30**

按模组和实际启用的功能查结果。同一款模组在不同 Minecraft 小版本上可能需要不同的前置依赖。

## 客户端共装 {#client}

| 模组版本 | Minecraft / 加载器 | 测试日期 | 实测结果 |
| --- | --- | --- | --- |
| Chat Patches 8.0.1、Chat Heads 0.15.9 | 1.20.1 / Fabric 0.20.1 | 2026-12-29 | 消息合并、搜索和历史预览通过。重启后旧头像消失，移除 ChatImage 后仍能复现 |
| Embeddium 0.3.31、Oculus 1.8.0 | 1.20.1 / Forge 47.4.32 | 2026-12-29 | 单装 Embeddium、加装 Oculus 后关闭光影、开启 NeutralV41 三种配置均通过收发和重连 |
| Iris 1.9.7、Sodium 0.7.3 | 1.21.10 / Fabric 0.20.1 | 2026-12-29 | 共同加载并通过单人预览，未开启光影 |
| Chat Patches 8.0.1、YACL 3.9.12 | 26.1.2、26.2、26.3、26.4、26.4.1 / Fabric 0.20.1 | 2026-12-30 | 五个版本的单人静图和 GIF 预览均通过，未覆盖全部历史记录功能 |

## 专服共装 {#server}

2026-12-30 的 44 组专服共装测试中，复测后通过 42 组，另有 2 组只完成部分检查。点击模组名查看每组使用的版本。

| 模组 | 通过 | 部分验证 | 检查范围 |
| --- | ---: | ---: | --- |
| [Styled Chat](doc:compatibility.mods.styled-chat) | 26 | 0 | 载入、重启和重载响应 |
| [No Chat Reports](doc:compatibility.mods.no-chat-reports) | 14 | 2 | 加载与服务器状态字段 |
| [Fuji](doc:compatibility.mods.fuji) | 2 | 0 | `chat.style` 启用状态 |

遇到启动冲突或存档问题，请参考[依赖和历史记录排查](doc:compatibility#chat-addons)。
