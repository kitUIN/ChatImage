**ChatImage 2.0.0 · Windows x64 · 2026-12-29 至 2026-12-30**

在[双客户端测试结果](#results)中选择完整的 Minecraft 版本和加载器，展开“通过”可核对文件名和 SHA-256。也可以只看 [Paper](doc:compatibility.servers.paper) 或 [Leaves](doc:compatibility.servers.leaves)。

| 加载器 | 通过 | 阻塞 |
| --- | ---: | ---: |
| Fabric | 37 | 0 |
| Forge | 15 | 3 |
| NeoForge | 17 | 1 |

## 通过代表什么 {#scope}

每组使用两个独立的图形客户端和一个运行 ChatImage Bukkit 的本机回环专服。两位玩家双向发送 PNG、小 GIF 和分块大 GIF，检查频道握手、首次悬停下载、缓存一致性、游戏内画面与 GIF 连续播放。另开世界分别在上传中和收到存储确认时断线，检查草稿、重连和后续发图。聊天与命令建议还会检查本地路径和草稿占位符是否外泄。

69 组共完成 552 次传输。58 组使用原始构建，4 组使用 NeoForge 修复版，7 组使用 Forge 工作区修复版。试用同名旧包前请核对摘要。阻塞行没有完成游戏实测。
