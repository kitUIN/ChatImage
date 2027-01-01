# ChatImage 本地测试

[English](README_EN.md)

游戏内回归使用独立项目 **ChatImageTestRunner**。内建 36 项基线使用 Windows x64、Minecraft 1.20.1、Forge 47.4.32 和 Java 17。其他版本的构建、协议单测和 CI 使用下方的 [Python 工具](#python-工具)。

## 无人值守基础回归

在主节点按同级 ChatImageTestRunner 的 `UNATTENDED.md` 完成一次 `baseline-config`，测试工作区源码时配置 `--build`。之后 AI 或 CI 只需提交一份 v1 `check` 计划并接收最终 JSON。以下示例在 ChatImage 根目录运行，覆盖 Forge 1.20.1 的 `chat`、`S01`、`S02`、`N01`，共四项。

```powershell
& ..\ChatImageTestRunner\artifacts\win-x64\Cli\Runner.Cli.exe baseline --plan ..\ChatImageTestRunner\examples\forge-smoke.json
```

加 `--preview` 只读展开。需要断开时加 `--detach`，保存返回的 `runId`，使用 `wait --run <编号>` 等待并读取同一份报告。通过批次以 `tasks[].verifiedCases` 核对归档证据。不要轮询游戏日志或重复提交。该入口不执行第三方兼容性任务。

## 托管兼容矩阵

在同级 ChatImageTestRunner 项目阅读 `UNATTENDED.md`，使用 v2 计划和新版 CLI。首次部署核实执行机本地 EULA、图形会话、资源使用与分发许可、配对和可信目录。主机导入可信安装后，执行期间无需旧脚本或子节点 AI。下例在 ChatImage 根目录运行，使用独立验收计划和新数据目录。只在本机已有许可时传授权开关。

```powershell
$tr = '..\ChatImageTestRunner'
$r = "$tr\artifacts\win-x64\Cli\Runner.Cli.exe"
$data = "$tr\.local\managed\example"
$plan = "$tr\examples\k16-acceptance.json"
$catalog = "$tr\.local\managed\catalog\catalog.json"
& $r plan --plan $plan --catalog $catalog
$t = & $r submit --plan $plan --catalog $catalog --data-dir $data --allow-server --allow-network --consent-project . --strict | ConvertFrom-Json
if ($LASTEXITCODE) { throw $t.error }
& $r wait --ticket $t.ticket --data-dir $data
& $r result --ticket $t.ticket --data-dir $data
```

`wait` 可断开后重连。`pause`、`resume`、`cancel`、`verify` 使用 `--ticket` 和同一数据目录。`diagnose` 另传 `--id P07.K16.V37`。只把通过原始证据复核且稳定的分项计入覆盖。文件检查、环境准备、启动验证与游戏通过分开统计。完成事件能否唤醒外部 AI 取决于外部平台。

## 测试当前改动

示例假设 `ChatImage` 和 `ChatImageTestRunner` 位于同一父目录。若只有 Runner 源码，先用 .NET 10 SDK 和 PowerShell 7 在其根目录执行 `.\tools\Publish.ps1` 生成桌面程序和 CLI。已有程序可直接替换示例中的路径。下文命令从 **ChatImage 仓库根目录** 执行。

1. 在主节点准备与 [code_version.txt](../code_version.txt) 匹配的 ChatImageCode 本地 Maven 包、Forge 分发文件、Gradle 缓存及 Zulu JDK。文件位置见 Runner 项目中的 `src/Runner.Minecraft/README.md`。运行客户端需要可交互的图形桌面。
2. 打开 `..\ChatImageTestRunner\artifacts\win-x64\App\Runner.App.exe`，选择“主节点”，将项目目录设为 ChatImage 仓库根目录。
3. 在“测试计划”中勾选“运行前从源码构建”，选择用例，点击“只读预览”，确认后运行整批测试。首页的“启动测试”只用已有成品跑 `boot`，不会构建当前改动。

也可以在 PowerShell 中运行聊天、静图和 GIF 回归。若桌面程序和 CLI 共用数据目录，请先退出桌面程序。

```powershell
$runner = '..\ChatImageTestRunner\artifacts\win-x64\Cli\Runner.Cli.exe'
& $runner plan --mode full --cases chat,media,gif
& $runner check --project . --build --mode full --cases chat,media,gif
```

`plan` 只预览用例和前置条件，不启动游戏。`check --build` 测试当前源码。省略 `--build` 时需要已有的 `ChatImage-jar/ChatImage-<版本>-builds.json`、对应 JAR 和 [测试驱动](drivers/)。

## 选择范围与查看结果

| 模式 | 默认范围 |
| --- | --- |
| `fast` | 默认只跑 `boot`。用 `& $runner plan --mode fast --project . --affected --base HEAD` 按本地改动选例。 |
| `full` | 目前可执行的 36 项，含 21 项单人、2 项专服和 13 项联机。用 `--cases` 可缩小范围，Runner 自动补齐前置用例。 |
| `release` | [发布清单](../docs/ChatImage-Testing-Plan.md)共 38 项。其中 36 项可执行。旧聊天预览 `preview` 和混合服插件透传 `R08` 不适用于此版本。单人用例逐项隔离，验收以实际回放结果为准。 |

执行专服和联机前，在**实际执行的机器**上打开“主页 → 本机测试权限”，阅读 [Minecraft EULA](https://www.minecraft.net/zh-hans/eula) 并自行决定是否授权。联机需要同机运行两份图形客户端和一台回环专服，内存预算至少 5,632 MiB。下方 `eula` 只查询状态，已授权后再用 `check` 运行全部 36 项。

```powershell
& $runner eula
& $runner check --project . --build --mode full --allow-server --allow-network --memory 8192
```

在“测试报告”或 `%LOCALAPPDATA%\ChatImageTestRunner\reports\` 查看结果。用 `& $runner verify --batch <批次号>` 复核证据。PR 中分开列出构建结果、实际运行的版本与用例、受阻或未测项。对外分享时使用脱敏导出。

## Python 工具

以下脚本供 CI、跨版本构建、开发实例和迁移对照使用。需要 Git、Python 3.10+ 和目标 JDK。首次使用时可先创建并激活虚拟环境。

```sh
python -m pip install -r tests/requirements.txt
python tests/mc.py list
python tests/mc.py doctor forge-1.20
python tests/mc.py build forge-1.20
python -B -m unittest discover -s tests
```

- 生成工程用 JDK 21，Gradle 的 JDK 见[各加载器工作流](../.github/workflows/)。可通过 `JAVA_17_HOME` 等变量指定路径。未发布的核心库需在同级 ChatImageCode 仓库用 JDK 17 执行 `./gradlew build publishToMavenLocal`。
- 用 `python tests/mc.py affected --base origin/master` 查看受影响的目标。`python tests/mc.py build --all --jobs 2` 构建全部目标，包括 Bukkit。将各批次的 `report.json` 按时间顺序传给 [verify_v2_jars.py](verify_v2_jars.py)，加 `--all` 校验全部目标，再加 `--assemble` 生成本地 JAR、ZIP 和清单。
- 交互调试用 `python tests/mc.py client forge-1.20 --detach`。用 `status` 查任务，`stop <任务ID>` 停止对应实例。Python 工具的专服授权由 `python tests/mc.py eula --status` 单独查询。实例、日志和报告保存在 `tests/.local/`，不提交到 Git。
- [CI](../.github/workflows/test_runtime.yml) 运行 `python -B tests/check_runner.py` 并预览客户端和专服计划。[跨进程测试](test_v2_transport.py) 通过管道验证独立 JVM 之间的 V2 收发，不启动 Minecraft。另见[协议负载](protocol_load.md)、[版本目录](catalog.md)、[联机证据](network_evidence.md)和 [Python 节点池](node_pool.md)。

### 专服磁盘占用

Windows 上的 Python Forge 发行测试按 SHA-256 将依赖 JAR 存在 `tests/.local/server-jars-v1/`。同卷实例通过硬链接读取受写保护的副本。原安装、待测模组、启动参数、配置、日志和世界保持独立。跨卷、无法加写保护、缓存校验不通过或硬链接失败时，测试使用独立副本。全部请求的重启和验证通过后才清理本轮专服的 `tmp/`。

Runner 的专服使用各自数据目录中的 `cache/server-jars-v1/`。不要通过修改权限来编辑共享文件。调试时请先停服，将目标 JAR 复制到同目录下的新文件，再用新文件替换该实例的原路径。删除单个硬链接不会删除其他实例的文件。按路径累加的文件大小会重复计算共享内容。

## 兼容性测试范围

[模组与插件兼容性](../docs/ChatImage-Mod-Compatibility.md)单独验收。运行 `python -B -m unittest discover -s tests -p test_compatibility.py` 可检查[用例表](../docs/ChatImage-Mod-Compatibility-Cases.csv)中的分类、服务端类型和基础用例引用。这个检查不启动游戏。
