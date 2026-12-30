# ChatImage 测试范围

游戏内回归使用 **ChatImageTestRunner**。36 项基线环境为 Windows x64、Minecraft 1.20.1、Forge 47.4.32 和 Java 17。准备环境、测试当前源码和查看报告的步骤见[本地测试指南](../tests/README.md)。

独立兼容矩阵可用[托管计划](../tests/README.md#托管兼容矩阵)执行纯插件服 K15 和 K16。单列专服、双客户端和实际版本，禁止以预检、仅启动或部分证据抵扣完整测试。

## 发布清单

[客户端用例](ChatImage-Client-Cases.csv)与[专服及联机用例](ChatImage-Server-Cases.csv)记录了 38 项验收要求。Runner 的 `plan --mode release` 列出每项的适用性和驱动状态。`plan --mode full` 列出当前可执行的 36 项游戏用例。

| 层级 | 当前检查 | 需要核对的证据 |
| --- | --- | --- |
| L1 构建与协议 | 各目标的 Gradle 构建、[离线测试](../tests/check_runner.py)和[成品校验](../tests/verify_v2_jars.py)，单独执行 | 目标版本、输入指纹、核心库与 JAR 摘要、测试结果 |
| L2 单人 | [客户端清单](ChatImage-Client-Cases.csv)除 `preview` 外的 21 项 | 主菜单、进入世界、聊天交互、实际预览帧、输入及草稿事件、确认前后 HTTP 请求、重启及配置、内置服回环和历史缓存 |
| L3 专服 | `S01`、`S02` | 加载的成品、状态查询、正常停服、重启后读回同一世界的标记 |
| L4 联机 | `N01`–`N06`、`R01`–`R07` | 两名玩家同时在线、双向收发、发送者离线后的首次下载与播放、断线重连、并发、降级、重启、过期和磁盘故障 |

联机在对应的 `S02` 通过后执行。专服与两份独立客户端在同一节点通过回环地址连接。分配给 Worker 时，整组会话留在同一台机器上。检查发送端和接收端的文件摘要、[V2 事件顺序](ChatImage-Protocol-V2.md)及接收端连续画面。单人回环只能说明内置服的行为。

## 其他版本与兼容性

- [2.0.0 版本矩阵](ChatImage-Server-Matrix.csv)记录发布包与待核对的 Minecraft 版本。结合[版本目录](../tests/catalog.md)选择候选组合，按[客户端方案](ChatImage-Client-Testing.md)和[服务端方案](ChatImage-Server-Testing.md)单独验证其他版本。编译版本和实际运行版本分别记录。
- [模组与插件兼容性](ChatImage-Mod-Compatibility.md#1-重点组合)发布前按[版本与端计划表](ChatImage-Compatibility-Plan.csv)覆盖每个运行 MC 和适用平台。先测 6 个重点场景，再补齐其余分支。日常仅测改动涉及的组合。按[独立用例表](ChatImage-Mod-Compatibility-Cases.csv)核对目标功能和 ChatImage 的表现。第三方接入项目仅供参考。
- 报告列出实际运行的用例及证据，标明失败、受阻、未测和不适用项。仅预览计划、没有命中改动或缺少驱动时，不能记为游戏内通过。
