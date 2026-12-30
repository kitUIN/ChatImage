**ChatImage 2.0.0 · TrChat 2.5.2 · PlaceholderAPI 2.12.3 · 复测日期 2026-12-30**

测试使用 [Arclight](doc:compatibility.servers.arclight) Trials 1.0.6、Minecraft 1.20.1 和 Forge 47.3.22。模组和 Bukkit 插件同时安装，插件检测到模组后停用。

## 双客户端测试结果 {#results}

| 规则 | 聊天显示 | 修复版结果 |
| --- | --- | --- |
| 关闭 `shareUrl`，保留 `glowIP` | IP 单独成段 | 通过，仍能识别完整图片链接并预览 |
| 同时启用两条规则 | 网址变成按钮 | 通过，原按钮可点击，旁边能预览图片 |

两种配置下，拦截消息都没有到达接收端，也没有触发下载。下一条放行消息只收到一次。实测地址为回环 IP，域名链接和玩家名扩展未覆盖。请核对[实验性组件识别的开启条件](doc:server.setup#chat-plugins)。
