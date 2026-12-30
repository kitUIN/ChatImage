# Python 运行器的共享目录节点池

本文供旧版 Python 工具迁移对照使用。[ChatImageTestRunner](README.md) 通过“节点管理”配对 Worker，按完整会话分配任务，无需配置共享目录。

主机在 `check`、`client-test` 或 `server-test` 中直接调度，本机也执行分到的会话。执行器在另一台机器主动领取会话。两台机器只需访问同一块私有共享盘，执行器不监听端口。可将客户端验收分给 Windows 图形机，同时在主机验证专服启动和重启。

调度单位是一组必须在同一进程或目录中完成的用例。S01 与 S02 留在同一台机器上。离线联机也以整组分配，专服和两名玩家在获分配的节点内只走 `127.0.0.1`。多机分担不同测试组不需要公网专服或游戏账号。跨机器拆开 A 和 B 的 `--placement split` 仅用于离线排程模拟。

若要两台机器同时跑联机，每台都需要至少两个图形槽、一个专服槽、足够的内存和本机专服授权。在 `--plan` 的 `sessions` 中，`identity_node` 表示离线角色的占用范围。两台机器可同时使用各自的 `ChatImageA` 和 `ChatImageB`，同一台机器上的这对角色仍需串行使用。已授权账号的别名在整个节点池内互斥。

## 1. 准备两台机器

1. 两边准备同一份工作区，包括未提交的源码、用例和驱动。按[本地测试指南](README.md)安装 Python 依赖、对应 JDK 和同版本 Maven 核心库。Windows 客户端节点还需要有图形会话、游戏资源和 Gradle 依赖缓存。第一次使用该构建目标时可在节点执行 `python -B tests/mc.py prepare forge-1.20 --instance build` 准备独立驱动用的 Wrapper 和映射。
2. 为测试账号挂载专用的私有读写目录。使用已配置访问控制和传输加密的共享，例如强制加密的 SMB 共享。需要支持跨机原子创建目录、同目录重命名以及及时可见的文件更新。网盘异步同步目录不满足这些条件。不要在共享盘放个人游戏目录、节点私钥或其它凭据。原始游戏日志、帧和本轮测试附件引用只适合在受信机器之间传递。
3. 在两边分别执行下列命令，按实际能力修改节点别名与资源上限。执行器接单后会再次检查本机资源、图形、Java 和专服 EULA。没有专服授权的节点可只运行客户端。

```powershell
# 主机
python -B tests/mc.py node-info --name main
python -B tests/mc.py pool-key --output tests/.local/win-01.key

# 子机
python -B tests/mc.py node-info --name win-01
```

每个执行器使用独立的 32 字节配对密钥。通过已有的受信密钥传输方式将同一份密钥放到子机本地的 `tests/.local/win-01.key`，限制为执行测试的本机用户可读。命令不会打印密钥，也不覆盖已有文件。两机配置文件均在各自的 `tests/.local/`，路径相对于配置文件所在目录解析。示例中主机把共享目录挂载为 `Z:/chatimage-lab`，子机挂载为 `Y:/lab`。

## 2. 主机配置

创建 `tests/.local/pools/lab.json`。下面的示例让主机只开服、子机只跑单人用例。按实际资源给能运行双端联机的节点分配至少两个图形槽、一个专服槽和对应的内存及磁盘预算。同时需要该节点自己的 EULA 授权。

```json
{
  "share": "Z:/chatimage-lab",
  "keys": {"win-01": "../win-01.key"},
  "claim_s": 60, "lease_s": 30, "timeout_s": 1800,
  "nodes": [
    {"name":"main", "primary":true, "os":"Windows", "arch":"AMD64",
     "java":[17,21], "graphics":0, "memory_mb":8192, "disk_mb":16384, "server_slots":1, "eula":true},
    {"name":"win-01", "os":"Windows", "arch":"AMD64",
     "java":[17,21], "graphics":1, "memory_mb":8192, "disk_mb":16384, "server_slots":0, "eula":false}
  ]
}
```

`share` 缺省时保留[静态节点快照](catalog.md)的行为。选择了实时配置后，`--plan` 仍是只读操作，不接触共享队列、配对密钥或游戏进程。主机核对目标和 JAR 后，向节点队列放入本组的冻结计划与对应发布 JAR。节点不需要提前构建完全相同的发布包。

## 3. 执行器配置

在子机创建 `tests/.local/worker.json`。本地白名单控制此执行器能运行哪些目标和层级。示例仅接受指定主机签发的 Forge 1.20 单人测试。若允许本节点跑专服或整组离线联机，分别把 `L3` 或 `L4` 加入 `layers`，并更新主机上该节点的能力快照。

```json
{
  "pool": "lab", "name": "win-01",
  "share": "Y:/lab", "key": "win-01.key",
  "targets": ["forge-1.20"], "layers": ["L2"],
  "offline": true
}
```

- `offline` 为 true 时总是使用安装及依赖缓存。主机的 `--offline` 同样生效。此选项和游戏服务器的离线身份模式互相独立。
- 可用 `catalog` 指定子机本地的锁目录快照。须与主机的快照完全相同。配置 `artifacts` 时，额外要求子机本地批准的制品清单中有同一目标、相同摘要且通过验证的 JAR。
- 可在子机设置 `plan_ids` 字符串数组，只接受列出的计划 ID。先用主机的同一命令加 `--plan` 确认计划内容并复制 `plan_id`。工作区、驱动或模式变化时重新核对。

## 4. 启动和核验

先在主机检查分配结果。下面的例子使用主机最近的已验证构建，也可加 `--artifacts <构建批次>/artifacts.json` 指定构建。

```powershell
python -B tests/mc.py check --target forge-1.20 --mc 1.20.1 --server forge --scenario boot S02 --pool lab --offline --plan
```

确认 `sessions` 中的 boot 分给 win-01，S01 和 S02 同组分给 main，且两组都显示 `ready: true`。随后分别在子机和主机执行下面的命令。

```powershell
# 子机。处理一组后退出，180 秒内没有领到任务也退出
python -B tests/mc.py worker --config tests/.local/worker.json --once --timeout 180

# 主机。完成派发、本机执行和归档
python -B tests/mc.py check --target forge-1.20 --mc 1.20.1 --server forge --scenario boot S02 --pool lab --offline
```

常驻执行器省略 `--once` 和 `--timeout`。两端可用 `--jobs` 调整每节点并发会话数，主机分给该节点的同时运行数不要高于执行器的 `--jobs`。跨多个会话的验收请使用常驻执行器。主机输出的 `check-report.json` 和 `summary.md` 是本批次结论，逐项查看 `node` 和 `session_id`。执行器退出表示回传完成，功能是否通过以主机独立复核的报告为准。

## 故障和留存

- 共享队列中的每次分配都有新编号。执行器原子领取后先发随机挑战，收到主机对本次挑战的授权才启动本机程序。控制消息通过 HMAC-SHA-256 校验。数据保密由挂载盘及加密通道提供。执行器只调用本仓库的测试入口，不接受下发的命令或启动参数。
- `claim_s` 限制等待领取的时间，`lease_s` 限制两端失联的时间，`timeout_s` 限制整组时长。两端独立使用本地单调时钟。失联或取消后，执行器中断本轮子进程并给客户端和专服留出退出时间。清理异常须先核对工作目录和存活进程再重试。迟到回传不会替换新尝试。
- 子机复核仓库输入、运行器、核心库、JAR、依赖锁和用例，主机复核完整证据集并再次调用断言。缺文件、错误节点、跨计划、错误尝试号或摘要不匹配会导致失败。查阅子机 `tests/.local/pool-runs/<批次>/` 下的 `assignment.json`、`reply.json` 和现场。主机已核对的证据位于普通报告的 `evidence/`。
- 队列目录为共享盘下的 `chatimage-v1/<池名>/<节点>/<分配编号>/`。保留近期会话用于定位故障。维护时只归档或清理已关闭的历史分配，保护共享盘访问权限。
