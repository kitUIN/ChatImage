使用 Fabric、Forge 或 NeoForge 开服时，请查[原生模组服功能矩阵](doc:compatibility.servers.native)。使用 Paper 或 Leaves 可查[两版互通对照](doc:compatibility.reports.compare)。

**ChatImage 2.0.0 · Windows x64 · 2026-12-29 至 2026-12-30**

点击服务端名称查看具体构建、测试日期及各安装方式的结果。只在同一后端安装一份 ChatImage。详见[服务端配置](doc:server.setup#backend)。

## 测试结果 {#results}

| 服务端 | 类型 | 已验证的范围 |
| --- | --- | --- |
| [Paper](doc:compatibility.servers.paper) | 纯插件服 | 双客户端传图通过 42 组，另有 3 组阻塞 |
| [Leaves](doc:compatibility.servers.leaves) | 纯插件服 | 双客户端传图通过 27 组，另有 1 组阻塞 |
| [CatServer](doc:compatibility.servers.catserver) | 混合服 | 两版均通过插件单装、模组单装的重启检查。双装仅部分验证 |
| [Arclight](doc:compatibility.servers.arclight) | 混合服 | 部分版本已验证双客户端传图，其余按部署方式列出 |
| [Mohist](doc:compatibility.servers.mohist) | 混合服 | 6 个候选构建预检阻塞，未进入游戏 |

纯插件服的 69 组结果只覆盖 ChatImage Bukkit 提供附件服务的组合。使用聊天格式化插件时，另查[插件共装记录](doc:compatibility.plugins)。
