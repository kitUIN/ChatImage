---
name: chatimage-runtime
description: 在 ChatImage 仓库检查本机 JDK 和受改动影响的版本，借助 IDEA MCP 或命令行生成、构建、启动、停止和重置隔离测试实例。适用于环境排错、提交前检查、单客户端及联机调度。游戏内验收交给 chatimage-playtest。
---

# ChatImage 测试环境

## 托管兼容矩阵

对已部署的 K16 环境遵循[无人值守指南](../../../tests/README.md#托管兼容矩阵)。先用 plan 只读展开，再用 preflight 检查实际安装。只有本机已有明确授权时才能用 --launch。不要传输 EULA、账户或历史实例。 AI 一次提交完整计划，阻塞等待后读精简结果。只有失败时再按分项 diagnose，verify 用于原始证据重放。禁止自行恢复暂停的正式批次。执行阶段无需节点 AI、人工分组、临时服务或日志轮询。


## 游戏内回归

Forge 1.20.1 游戏内回归使用 [ChatImageTestRunner](../../../tests/README.md)。在 Windows x64 上从 ChatImage 仓库根运行，按实际安装位置调整路径。

```powershell
$runner = '..\ChatImageTestRunner\artifacts\win-x64\Cli\Runner.Cli.exe'
& $runner plan --mode fast --project . --affected --base HEAD
& $runner check --project . --build --mode full --cases chat,media,gif
```

第一条命令预览本地改动影响的用例。第二条命令独立运行指定用例，按任务调整 `--cases`。测试工作区时保留 `--build`。按[测试范围](../../../docs/ChatImage-Testing-Plan.md)区分 `full` 与 `release`。专服和联机按[联机实测](../chatimage-network-test/SKILL.md)核对执行节点的授权与资源，用户自行决定是否接受 EULA。

从 `%LOCALAPPDATA%\ChatImageTestRunner\reports\` 核对本轮批次和用例，用 `& $runner verify --batch <批次号>` 复核。其他版本须有对应驱动，单列未覆盖项。不要以桌面自动化、共享键鼠或桌面截屏代替游戏内证据。

## Python 构建与开发实例

跨版本构建、CI 和交互调试使用 `tests/mc.py`。先用 `python tests/mc.py list` 确认模块名，`doctor <模块>` 查看 JDK 分配。Python 的实例、日志和报告位于 `tests/.local/`。

- 本地改动用 `python tests/mc.py affected`，分支回归加 `--base origin/master` 或指定基线。公共模板可能影响全部加载器。用户限定版本时按其范围执行。零目标表示没有匹配的游戏构建输入，修改了测试工具时另跑 `python -m unittest discover -s tests`。
- IDEA MCP 可用时，传入实际项目绝对路径调用 `get_run_configurations`，检查已有配置的模块、任务和工作目录。优先用 `execute_terminal_command` 以 `executeInShell=false` 直接运行公共 CLI。先验证 `python tests/mc.py doctor <模块>`。交互式开发命令加 `--detach`，记录输出的任务 ID。查询 `status` 及本次日志后再决定是否重试，防止重复启动。IDEA 不可用时从仓库根直接执行同一命令。
- 如用户要求调试指定的 IDEA 配置，仅在其源码、加载器与隔离目录均匹配时用 `execute_run_configuration`，动态覆盖必须有配置能力标志。直接由 IDEA 启动的实例不受 CLI 管理，不要对它执行 CLI 重置或停止。
- 单目标用 `prepare <模块> --json` 获取真实版本、目录和输入指纹。构建用 `build <模块>`，批量用 `test --affected` 或 `build --all`，仅验证生成时加 `--prepare-only`。检查退出码及报告中的逐项结果。已有缓存可传 `--offline`，部分加载器仍会请求游戏资源。
- 用 `python tests/mc.py eula --status` 检查专服授权。缺少授权时请用户自行决定是否接受 [Minecraft EULA](https://www.minecraft.net/eula)。保留已有服务器配置及手动拒绝。若仅需交互调试，用 `client <模块> --detach`，独立 B 端加 `--second`，联机用 `network <模块> --detach`。开发服仅在缺少 `server.properties` 时创建仅监听 `127.0.0.1` 的离线配置。需要干净实例或历史提交时见[隔离快照](../chatimage-playtest/references/launch.md)。

## Python 实例状态与清理

用 `python tests/mc.py status` 核对本轮 ID、目录和版本。查看任务目录下的 `state.json`、各端日志与崩溃报告，忽略旧轮次。进程就绪只表示出现启动日志，进入世界和操作结果由[游戏实测](../chatimage-playtest/SKILL.md)单独核实。对外分享前脱敏。

只对本轮 ID 运行 `python tests/mc.py stop <ID>`，再核对退出状态。需要恢复默认数据时，先关闭对应实例，再执行 `reset <模块> --instance client-a` 等，记录备份路径。保留依赖、待复查日志和存档备份，不清空共享 Gradle 缓存。
