## 游戏内怎么打开设置 {#settings}

进游戏按默认键 `End` 即可打开 ChatImage 设置界面（改过按键时在游戏按键绑定里搜 ChatImage；Fabric 装了 Mod Menu 也可以从模组列表进入）。

上方模拟器直接还原了游戏内两级设置界面，在任意指南页也可以按 `End` 或点“设置”打开。你在网页里做的调整会实时同步到下方 JSON 配置生成器与同版本的其他演示场景，点“返回”或按 `Esc` 可切换到聊天里立刻检验效果；所有改动仅保留在当前标签页，刷新即恢复默认。

| 你想调整什么 | 游戏内选项 | 对应 JSON 字段 |
| --- | --- | --- |
| 把绿色标签变回原始网址 | 关闭“识别网络图片链接” | [`checkImageUri`](#checkImageUri) |
| 调整预览框宽高与留白 | 进入[图片大小设置](doc:guide.preview) | [`limitWidth`](#limitWidth) / [`padding*`](#paddingLeft) |
| 调快或放慢 GIF / 动态 WebP | 调整[动图倍速](doc:guide.gif)（数值越大越快） | [`gifRate`](#gifRate) |
| 拖入文件时自动带上文件名 | 开启[自动使用文件名](doc:guide.paste#name)（去掉后缀，他人可见） | [`autoUseFileName`](#autoUseFileName) |
| 跳过 `nsfw=true` 查看确认 | 关闭“NSFW警告” | [`nsfw`](#nsfw)（设为 `true`） |

## 文件大小上限在哪边改 {#file-limit}

游戏内的“文件上限 (MiB)”滑块范围为 `1–16 MiB`（默认 `10 MiB`）。手动编辑配置文件时，[`MaxFileSize`](#MaxFileSize) 的单位是 **KiB**——例如 `5 MiB` 对应 `5120`。

| 你想调整什么 | 在哪改 | 什么时候生效 |
| --- | --- | --- |
| 看网络图片 | 自己的客户端 | 下次请求新图时 |
| 接收 V2 本地附件 | 自己的客户端 | 重连服务器后重新协商 |
| 单人世界里上传本地图 | 自己的客户端 | 退出并重新进入世界 |
| 联机服务器里上传本地图 | [服务端配置](doc:server.attachments#config) | 重启服务端后 |

切换服务器不会改写你的本地配置。若对方是早期不支持分别协商上传/接收上限的 V2 端，两个方向会自动取两边较小的值。你可以在[本地图片模拟器](doc:guide.local-images#limits)里直接对照两端的区别。

## 手动编辑配置文件与热重载 {#manual}

1. **生成并备份**：先启动一次游戏生成配置，然后备份对应实例中的 `config/chatimageconfig.json`。编辑时保留其他字段，不要改动键名大小写。
2. **按合法 JSON 保存**：使用 UTF-8 编码，例如 `"gifRate": 1.0`、`"checkImageUri": true`。数字与布尔值不要加引号，最后一项后面不要多写逗号。
3. **游戏内热重载**：回到游戏输入 `/chatimage reload` 即可生效（Forge 1.16.5 需要重启客户端）。回看一条旧网址消息、再悬停一张 GIF 即可马上确认。

> **旧配置兼容**：若旧配置文件只有 `gifSpeed`（`0–20` 的整数），客户端会自动按 `4 / (gifSpeed + 1)` 换算（例如 `7` 换算为 `0.5` 倍速）；两个字段同时存在时以 `gifRate` 为准，下次保存时会自动清理 `gifSpeed`。

> **解析失败与排错**：JSON 语法错误时会沿用上一次成功的配置（首次读取失败则回退到默认值）。若重载看似成功但设置未变化，请在客户端日志中搜索 `ChatImage configuration not loaded`，核对是否改错了实例目录或数值超出范围。
