# V2 协议负载专项

[运行器](protocol_load.py)使用 JDK 17、Pillow、与 `code_version.txt` 匹配的本地 Maven 核心库和 Gson 2.8.9。每个样本都在独立 JVM 中运行[负载驱动](drivers/network/V2LoadCheck.java)。发布者先通过真实 V2 上传固定的 PNG、4 帧 GIF 和多片 16 帧 GIF，随后离线。每个模拟查看者有独立连接，完成协商后同时请求三份原图。服务端使用核心库原有工作线程、队列和限速逻辑。接收器校验 META、分片顺序、原始字节和 FIN，随后发送 RECEIVED。

```powershell
# 快速验证，不保存基线
python -B tests/protocol_load.py --samples 1 --no-baseline

# 日常测量，首次完整成功自动保存基线，同条件再次运行时比较
python -B tests/protocol_load.py --viewers 1 10 50 --samples 5 --codec raw --window 8

# 测试另一组协商参数
python -B tests/protocol_load.py --codec gzip --window 4 --seed 73

# 从指定的同条件报告读取基线
python -B tests/protocol_load.py --baseline <先前的load.json>
```

输出为 `tests/.local/reports/<批次>/protocol-load/load.json`。对每个查看者规模保留各次样本、每次请求结果、样本数、中位数和最近秩法 P95。数值比较取当前值减基线值，不设置性能通过阈值。默认基线按主机、系统、CPU、JDK、JVM 参数、核心与依赖摘要、驱动和运行器摘要、素材摘要和种子、查看者规模、采样次数、编码与窗口隔离，保存在 `tests/.local/protocol-load/`。换条件会另建基线，指定的旧报告条件不匹配时拒绝比较。

| 指标 | 口径 |
| --- | --- |
| throughput_mib_s | 成功下载的原始字节换算为 MiB，除以该轮从发起第一条请求到完成或超时的秒数 |
| application_bytes | 本轮收发 V2 帧的总长度，含控制帧，不含初始上传和握手 |
| peak_waiting_meta | 每轮已发 GET 尚未看到 META 的请求峰值，含未应答请求 |
| admission_ms | 成功请求从 GET 发起到服务器发出 META 的等待，含管道投递与协议调度 |
| first_data_ms、completion_ms | 每个成功请求到第一片、到校验完成并发出 RECEIVED 的毫秒数 |
| failure_rate | 每轮失败请求数除以该轮全部请求数。另保留失败及请求总数 |

选项 `gzip` 允许核心按片选择压缩或 RAW。每轮都记录两种实际片数。请求失败、超时、字节不符、异常退出或传输临时文件残留返回非零。默认 CI 只跑 [统计与基线单测](test_protocol_load.py)，不启动负载。该专项测量 JVM 内字节管道，无法据此推算 Minecraft 网络流量、专服 tick、客户端帧率或三名实际玩家的并发体验。
