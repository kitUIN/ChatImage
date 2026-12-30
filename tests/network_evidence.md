# V2 联机证据格式

游戏内联机回归使用 [ChatImageTestRunner](README.md)，可用 `verify --batch <批次号>` 复核。下文的命令和目录结构适用于 Python 运行器的历史记录与迁移对照。

[单机执行器](multiplayer.py)对 Forge 1.20.1 新建仅绑定 `127.0.0.1` 的离线专服，使用 ChatImageA 与 ChatImageB 登录。它先等 A 的远程 V2 握手成功再启动 B，双方同时在线后做双向聊天和附件检查。每次尝试使用新世界、两个独立游戏目录和两份客户端缓存。共享本机磁盘时，发送端移走原文件后才放行接收端首次悬浮。测试结束后核对三端退出和端口释放。

[判定器](network_evidence.py)可单独复核一轮双向联机，或一轮断线恢复。它不会打开端口或启动游戏。发行批次还通过 [report.py](report.py) 核对完整文件清单、控制台名单、JAR 和驱动摘要以及游戏加载来源。测试目录中的模拟记录只用于检查判定器。

```powershell
python -B tests/mc.py server-test --target forge-1.20 --mc 1.20.1 --server forge --scenario N06 R01
python -B tests/network_evidence.py $networkAttempt
python -B tests/network_evidence.py $reconnectAttempt --reconnect
python -B -m unittest discover -s tests -p test_network_evidence.py -v
```

命令成功时输出 `evidence_complete`、用例和逐次传输观察。缺少事件、源文件、缓存、实采帧或退出结果均返回非零。调度器使用 `verify_network(folder, expected=fields, reconnect=False)`，从冻结计划传入预期的 `plan_id`、`task_id`、`attempt`、`lease_id`、`jar_sha256`、`roles` 和 `placement`，防止把其他尝试或单机结果计入本轮。运行身份认证、进程和端口监督、发行包核验仍由调度器执行。

N 系列共享同一个会话，证据位于批次的 `evidence/<任务>/N01/<尝试>/network/`，R01 使用独立的 `evidence/<任务>/R01/<尝试>/network/`。选择较早步骤时，将相同的 `--through N01` 等参数传给独立判定器。默认要求完整 N01–N06。

## 本轮目录

```text
session.json
events/{A,B,server,coordinator}.jsonl
sources/<发送角色>/<step>/fixtures.json
sources/<发送角色>/<step>/source.bin
cache/<接收角色>/<step>.bin
frames/<接收角色>/<step>/frames.csv
frames/<接收角色>/<step>/*.png
```

所有路径以尝试目录为根，禁用符号链接。发送者原图移走后保留为 `source.bin`，接收者从自己实际写入的历史缓存导出 `.bin`。两端分别采集，结束后在受信节点汇合。不得把素材、种子、完整引用、绝对路径、登录凭据或任何一端的证据目录交给另一端。原始记录仅供本轮内部使用。

`session.json` 必须包含下列字段。

| 字段 | 内容 |
| --- | --- |
| `session_id`、`plan_id`、`task_id`、`lease_id`、`attempt` | 本轮唯一标识和正整数尝试号 |
| `runtime_mc`、`jar_sha256`、`world` | 实际 MC、锁定成品的小写十六进制 SHA-256、本轮世界标识 |
| `roles` | 从 A、B、server 到节点标识的映射。A 与专服同节点 |
| `placement`、`connection` | 单机用 `local` 和 `loopback`，跨机用 `split` 和 `tunnel` 并核对 B 位于另一节点 |
| `players` | A、B 对应的两个不同且非零的 32 位小写十六进制玩家标识。可用受信节点生成的本轮稳定代号 |
| `seeds` | 按发送角色登记的本轮素材种子，供汇总核对 |

本机批次另存 `authentication=offline`、`through`、驱动摘要与端口。驱动只在回环连接停留于 Forge 登录页超过五秒且 Netty 自动读取已经启用时请求一次读取。记录在客户端日志的 `CHATIMAGE_LOGIN_READ` 和验证结果的 `login_read_requests` 中。进入游戏后不执行此操作。

每份 JSONL 按本地顺序写入，第一条 `seq=1`，后续连续递增。每行均含 `endpoint`（与文件名相同）、`session_id`、`case_id`、`step`、`seq`、`monotonic_ns`、`type`。客户端还记录从正整数开始的连接代次 `generation`。只有 R01 重新加入时 A 的代次加一。各 JVM 时钟独立。

协调器仅记录步骤信号及 `observed`，后者把角色映射到它确认收到的本地事件序号。执行端在对应事件中把信号的协调器序号写为 `barrier`。下述每个屏障都按此关系双向核对。

## 入服和普通聊天

步骤 0 的 `case_id` 为 `N01`。三端首条均为 `LOADED`，记录 `node`、`lease_id`、`jar_sha256` 和 `runtime_mc`。

- 专服依次记录 `READY(world)`、`ONLINE(world, players)`。玩家数组须同时包含 A 和 B。
- 两客户端依次记录 `JOINED(world, player)`、`HELLO`、`WELCOME`，然后各一次 `TEXT_SENT(message)` 和 `TEXT_RECEIVED(message, from)`。双方使用 `ci-<session_id>-<发送角色>`，`from` 为实际对端玩家标识。
- 协调器 `READY` 关联三端该步最后一条事件。

## 附件与画面

| step | case_id | 方向 | 素材 |
| --- | --- | --- | --- |
| 1–3 | N02 | A → B | 依次 chart.png、loop.gif、chunks.gif，各自同时检查 N03、N04 |
| 4–6 | N05 | B → A | 同上，使用本轮新素材 |
| 7 | N06 | A → B | 新的 chunks.gif，在 A 离线后首次查看 |

每次发送调用 [fixtures.generate](fixtures.py)，按当前 `case_id`、发送角色、角色种子和 `message=step` 生成素材及清单。独立收集以下信号和事件。

1. 协调器 `SEND` 放行，发送端 `BEGIN(barrier)`。发送端记录上传帧、建议事件 `SUGGEST(message)` 和真实提交 `CHAT_SENT(message)`。接收端从实际 `CHAT_RECEIVED(message, from)` 开始。消息中只允许一个本次完整附件引用。
2. 协调器 `MOVE` 关联双方的实际聊天事件。发送端记录 `SOURCE_MOVED(barrier, original_missing=true, sha256)`。N06 另要求 A 记录 `LEFT(barrier)`，专服记录 `OFFLINE(barrier, world, player, players)`，离开者为 A，剩余玩家只有 B。
3. 协调器 `OPEN` 关联源文件移走和适用的专服离线证据。接收端先写 `PERMITTED(barrier)`，再写实际 `HOVER(ref)`、下载帧、`CACHE(ref, sha256)` 和 `PREVIEW_DONE(ref)`。重复悬浮不得产生第二次 GET。协调器 `DONE` 关联预览结束事件。
4. 接收端按 [frames.verify_media](frames.py) 的同一套规则保存单个素材的帧缓冲。CSV 无表头，依次为画面名、采样和命中的单调纳秒、窗口宽高、GUI 缩放、预览框左上及宽高、GUI 宽高、指针坐标。首次命中时间与 `HOVER` 相同。静态图用 `chart`、`away`、`return`。GIF 用 `gif-` 或 `chunks-` 前缀，加从 000 起的连续编号和 `away`、`return`。首帧、移开和返回保留完整截图，其他帧保存预览裁片。连续帧需证明两轮和尾段播放。

### 逐帧协议字段

所有帧按真实类型写入 `type`。每个端点取自己收发边界的观察。握手帧含 `features`、`max_chunk`、`max_file`。其他帧都带本次方向的非零完整 `transfer_id`（32 位小写十六进制）。参考 [V2Trace](drivers/network/V2Trace.java) 的管道事件。

| 帧 | 追加字段 |
| --- | --- |
| PUT | size、sha256 |
| ACCEPT | chunk_size、start |
| STORED | ref、size、sha256、ttl_seconds |
| GET | ref |
| META | ref、size、sha256、chunk_size、start |
| DATA | index、raw_len、wire_len、codec、sha256（本片解压后的字节） |
| ACK、NACK | 分别为 next、missing |
| FIN、RECEIVED | 无 |

所有 ref 保留 `ci://` 和扩展名。按完整传输 ID 和各自协商的片长计算片数与尾片长度。文件、分片摘要、引用、聊天时序及请求时序共用 [verify_events](v2_events.py)。日志里的 8 位短标识只能辅助定位。

## R01 独立尝试

使用全新目录，以相同的步骤 0 入服。步骤 1、2 都用 `R01`。每步先中断一个多片上传，再重新协商并按上述完整链路从 A 向 B 发送新的 chunks.gif。中断的源文件另存为同一素材目录下的 `interrupted.bin`。

1. 协调器 `INTERRUPT`，A 写 `INTERRUPT_BEGIN(barrier)`、PUT、ACCEPT、已发出的 DATA 和 ACK。步骤 1 在至少一片且未发完时断开。步骤 2 发完并记录 FIN，服务端扣住 STORED。A 写 `DISCONNECTED(transfer_id)`，不得提交旧消息。
2. 本机驱动在 A 的 Netty 通道注入故障，记录 `interception=client`。步骤 1 在第二片写出前关闭连接，步骤 2 在应用接收前暂扣真实 `STORED`。断点记录为 `sources/A/<step>/breakpoint.json` 的 `UPLOAD_CUT` 或 `STORED_HELD`，与传输 ID 和屏障绑定。专服独立记录 `OFFLINE(world, player, players)`，确认只剩 B。重连后把暂扣确认交给旧连接的处理器，再检查草稿及发言次数。此模式不读取专服内部存储。判定器也接受专服驱动提供的 `ABORTED(published=false)` 或 `STORED_HELD(ref, sha256, ttl_seconds)`，均需 `transfer_id`、`barrier` 和 `chat_visible=false`。
3. 协调器 `RESUME` 关联 A 的断开和专服离线事件。A 在新代次写 `JOINED(world, player, barrier)`、HELLO、WELCOME，再写 `DRAINED(transfer_id, draft_unchanged=true)` 证明旧回调已处理。专服用 `ONLINE(world, players, barrier)` 确认双方再次在线。协调器 `SEND` 必须关联 DRAINED 与 ONLINE。

## 退出和错误

常规步骤 8 或 R01 步骤 3 使用 `case_id=exit`。协调器先写 `STOP_CLIENTS`，收到两份退出结果后 `STOP_SERVER` 关联两个客户端的 `EXIT` 序号。三端监督器都要写 `EXIT(barrier, exit_code=0, released=true)`。提前退出即使代码为 0 也不通过。判定器在首个缺失或异常处返回错误，保留原始尝试目录。
