# 离线版本目录与节点快照

[默认目录](catalog.json)收录 2.0.0 样本涉及的 MC 正式版，以及已经登记的部分发行构建。目录允许逐步补齐。缺少构建、兼容性依据或本地锁的行会出现在计划中。仅凭目录存在不能声明某分支已经查全或测试通过。

## 更新目录

按[版本矩阵](../docs/ChatImage-Server-Matrix.csv)核查每个 Minecraft 正式版对应的 Forge、Fabric 和 NeoForge 构建。对 Arclight、Mohist、CatServer 等混合端，另核对具体发行文件内置的加载器及版本。以各项目的正式发布记录为准。Forge 和 NeoForge 仅提供 Latest 构建或测试版时也要登记，保留实际渠道。

准备与默认目录结构相同的 JSON 快照。同一版本的多个稳定构建分别登记，保留全部仍有效的上游构建。只提交本次新增行会让其余记录显示为下架。

```sh
python -B tests/mc_catalog.py tests/.local/upstream.json
python -B tests/mc_catalog.py tests/.local/upstream.json --output tests/.local/review.json
```

第一条命令只显示差异。第二条命令另写新文件，保留原先的本地锁，拒绝覆盖已有文件。可用 `--base` 指定另一个本地目录快照。工具读取已核对的快照，不联网抓取发行站点。检查 `upstream` 的新增、下架、来源及版本变化，复核 `locks` 的缺包和摘要变更，再显式更新本地锁。运行期间禁止自动升级。

| 数据 | 填法 |
| --- | --- |
| `releases` | 排除快照和预发布后的正式版 ID。发布范围内的中间版也要列入。运行版本将 `1.21.0` 归一为 `1.21`，构建记录保留原值。 |
| `builds` | 每行按 `mc`、`loader`、`loader_version`、`build` 定位。服务端另填 `server`，例如 `arclight`。标明 `java` 主版本、`sha256`、`source`、`checked` 及 `basis`。只有可核实的正式构建填写 `stability: stable`。同一 MC 的 Forge、NeoForge 客户端和原版专服分别选版。某分支没有稳定构建时，纳入标为 `latest` 或 `preview` 的构建以及版本号明确标示的测试版。保留实际渠道，照常核验来源、摘要、依赖、驱动与兼容关系。 |
| `clients`、`incompatible_clients` | 填在服务端构建行，分别列出已确认兼容与明确不兼容的同一底层加载器客户端版本。不在两张列表内的配对待核实。 |
| `locks` | 使用与构建行一致的键和文件 SHA-256。用 `dependencies` 对象将依赖名映射到 SHA-256，必要时用 `versions` 标记外装模块版本。客户端另填独立驱动的 `driver_sha256`。所有摘要均为小写十六进制。 |
| `apis` | 在 Fabric 客户端构建行和锁定行中列出与该 MC 及 Loader 适配的稳定完整 API。键为 API 版本，值为 SHA-256。每个版本独立生成 `with-api` 安装任务，保留 `minimal`。 |
| `gaps` | 按 `mc`、`loader` 及可选 `server` 给出分支结论。要判定 `NO_STABLE` 或 `N/A`，需附 `source`、`checked`（YYYY-MM-DD）及 `basis`。`NO_STABLE` 不会跳过已登记的 Forge 或 NeoForge 替补构建。缺少构建来源或锁文件仍记 `BLOCKED`。 |

[计划器](plan.py)用仓库构建标记和发布范围生成候选，用制品快照补充真实构建版及包内约束。缺少制品时使用模板的目标分支估计构建版并注明来源。旧生成目录里有发布文件夹却没有有效构建标记时，`publication_mismatches` 会列出差异。六类服务端的适用性次数和 L3、L4 的具体任务条数应分别阅读，缺口占位行也会保留。

## 模拟双机分配

**本机回环联机**无需节点快照。省略 `--pool` 时，`server-test` 将本机请求标为 `authentication=offline`，新建专服只监听 `127.0.0.1`。本机 L4 使用 `ChatImageA`、`ChatImageB` 两个独立角色，无需配置 `identities` 或登录账号。有图形会话时运行器为双端任务预估两个图形槽，仍要检查内存、磁盘、Java 和本机 EULA 授权。两个客户端都须实际渲染并进服。同一节点的离线角色不可重复占用，不同节点可并行使用同名离线角色。`--offline` 仅控制依赖缓存。

**下例为静态分配模拟。** 管理实际任务时，按[多机运行指南](node_pool.md)配置受信共享目录和配对密钥。 `--pool lab --placement split --plan` 读取 `tests/.local/pools/lab.json`。快照可使用 JSON 数组或下面的对象。只填写匿名身份代号，凭据和真实游戏会话留在执行节点。快照中的 EULA 值只供模拟分配使用。实际分发的离线联机组必须在一个节点内启动全部三端。

```json
{
  "nodes": [
    {"name": "main", "primary": true, "java": [17, 21], "graphics": 1,
     "identities": ["test-a"], "eula": true, "server_slots": 1, "build_slots": 1,
     "memory_mb": 12288, "disk_mb": 24576},
    {"name": "win-01", "java": [17], "graphics": 1, "identities": ["test-b"],
     "eula": false, "server_slots": 0, "build_slots": 0,
     "memory_mb": 8192, "disk_mb": 16384}
  ]
}
```

`worker.load_pool` 读取快照。省略主节点标记时选择第一台。可选 `drivers` 列出本机已有的驱动摘要。未填图形、内存或磁盘容量时按零计算。节点可用内存和磁盘以 MiB 计，默认预算见 [coordinator.py](coordinator.py) 的 `BUDGETS`。

`coordinator.assign` 独立检查资源，允许对缺少成品的计划先做调度模拟。池内模拟可把同机任务分给任一合适节点。`split` 要求主节点保留专服与 A 的槽位，另一节点提供 B，两位玩家使用独立身份。单人 L2 可显式使用本地单人测试身份。每节点同时运行的任务数还受 `jobs` 限制。没有历史耗时的任务权重为 1，此时 `start` 和 `end` 只表示排程顺序，无法换算成秒数。

本地 `LeaseBook` 回归覆盖失联、重试、证据续传和旧结果隔离。调度模拟不启动网络服务，不建立隧道，也不验证远端机器的实际登录或进程退出。跨机游戏验收仍需真实执行和三端证据。
