# 按仓库版本建立游戏实例

## 选择范围

- 先看本次 diff 和目标提交中的 `origin/`、`fabric/origin/`、`forge/origin/`、`neoforge/origin/`、`version-overlays/`（若有）及 `code_version.txt`。逐个加载器的改动测该加载器，公共聊天、解码器、资源和网络改动覆盖所有实际引用它的加载器。检查 Gradle 的 sourceSets 和 Sync，某些 NeoForge 覆盖层复用 Fabric 代码。
- 未指定版本时，先跑能复现的一个目标。再从受影响的条件分支各选一个代表，优先边界两侧、用户常用版本及最新目标。幂等回归使用相同游戏配置和同种素材，基线与候选各建新实例。明确标注抽样和剩余版本。
- 以每个版本目录的标记文件、`support_version.txt`、生成后的 `gradle.properties` 和运行日志交叉确认。支持范围里的其他补丁版本需另用对应游戏加载成品验证。Fabric 的 Quilt 发布标签不代表在 Quilt 上运行过。
- 例如 `forge-1.19.2` 默认运行 1.19.2，`forge-1.20` 运行 1.20.1。已声明支持其他版本时不要用开发环境的默认版本冒充。模板存在条件分支也不表示该分支有构建目录。

## 日常回归与开发调试

Windows x64 的 Forge 1.20.1 成品回归使用 [ChatImageTestRunner](../../../../tests/README.md)。按[环境管理技能](../../chatimage-runtime/SKILL.md)从仓库根预览用例并测试当前源码。检查每项任务报告、游戏帧和退出码。不得把共享桌面输入或屏幕捕获作为并行测试手段。

其他版本需核对相应驱动和环境。用 `python tests/mc.py doctor <模块>` 检查 JDK，`python tests/mc.py test --affected --jobs 2` 并行构建受影响目标。需要单独启动开发客户端时执行 `python tests/mc.py client <模块> --detach`，按本次 ID 管理。没有适配的版本单列未测。

## 指定提交或一次性快照

在仓库根使用 Python 3.10+ 和可执行生成工具的 JDK（可先用 21）。下列 PowerShell 示例在当前工作区取源码。验证特定提交时，列举和生成两次命令均加 `--ref <本地提交>`。先检查待执行的生成器、Wrapper 和 Gradle 脚本。外部 PR 宜在无个人凭据的隔离环境运行，复制目录只隔离数据文件。

```powershell
$script = '.agents/skills/chatimage-playtest/scripts/session.py'
python $script
$info = python $script fabric-1.21.9 | ConvertFrom-Json
if ($LASTEXITCODE -ne 0 -or !$info.module) { throw '生成失败' }
$info
```

脚本保留共享源码、加载器模板、别名映射、版本标记、工具和覆盖层，执行仓库 `init.sh` / `init.ps1` 使用的 ModMultiVersionTool。默认读取已跟踪文件与未忽略的新源码。直接改在生成目录、忽略文件或本地 Gradle 覆盖里的内容不会带入，先核实改动来源。新建会话时可指定 `--parent` 为仓库外短路径目录，`--java` 为生成器使用的 java 可执行文件。每次都会分配新目录。

生成结果中 `module` 是独立 Gradle 项目，`evidence` 的同级有 `session.json` 和 `source/`。保留输入指纹。实际版本以 `minecraft_version` 为准，`minecraft_version_name` 可能只是产物名的一部分。遇到缺文件、未知模块、未替换的别名或无活动版本时检查 `evidence/generate.log`、`.idea/ModAliasState.xml` 和目标标记，不能借旧目录补齐测试结果。

## 启动独立快照客户端

根据本次快照 `.github/workflows/test_<loader>.yml` 的规则、`jdk_rules.sh` 和模块 Wrapper 选择 Gradle 运行 JDK。`targetJavaVersion` 表示编译目标。两者可能不同，例如旧版 Fabric 的 Loom 可能需要 JDK 21，26.x 覆盖层可要求 JDK 25。用子进程环境设置 JAVA_HOME 和 PATH，避免修改系统默认值。

```powershell
Push-Location -LiteralPath $info.module
try {
    .\gradlew.bat --version
    if ($LASTEXITCODE) { throw '检查 JDK 和 Wrapper' }
    .\gradlew.bat tasks --all --console=plain
    if ($LASTEXITCODE) { throw '检查插件与依赖解析' }
    .\gradlew.bat runClient --console=plain
} finally {
    Pop-Location
}
```

在可继续操作桌面的终端会话启动最后一个命令。Unix 使用 `./gradlew`。若任务名不同，使用实际列出的客户端任务。观察当前实例新写入的 `logs/latest.log`、`debug.log` 和 `crash-reports/`。工作目录常为模块下的 `run/`，以本次任务输出为准。首次下载依赖和 assets 可能很久，结合日志判断是否有进展。区分下载错误、缺少前置、Mixin 注入失败、主菜单崩溃和进入世界后异常。开发实例不要再向 mods 放第二份 ChatImage。

## 成品和兼容性

1. 需要发版验收或开发环境出现类路径问题时，在生成模块中执行 `gradlew.bat clean build`（Unix 用 `./gradlew clean build`）。检查本次 `source/ChatImage-jar/<mod_version>/` 和模块 `build/libs/`。核对发布任务、模组元数据、依赖打包、时间及 SHA-256，排除 sources、dev、未重映射和旧文件。
2. 在获得授权的本机启动器或独立运行环境创建全新游戏目录，选择精确 MC 与加载器版本，安装本次成品及其必要前置。不要直接修改日常整合包。基准实例只带必要依赖，兼容测试再逐项加入指定模组。使用现有合法登录状态，不复制或输出启动凭据。
3. 重跑目标场景，区分开发与成品结果。加载器能找到类但游戏未进入世界时，仅报告相应阶段。遇到崩溃记录第一条相关异常及底层原因，保留原始失败证据，再用同版本基线重试。
