## 服务端到底要不要装 ChatImage {#side}

要看你们在服里怎么发图：

| 使用场景 | 需要什么条件 |
| --- | --- |
| 只发和看 HTTP(S) 网络图片 | 想看图的玩家装客户端模组、且自己能访问图站即可；服务器只要不拦截原消息就行 |
| 在聊天里发本机截图 | 发图玩家和当前后端服务器都要支持 V2，好让服务器收下并暂存附件 |
| 首次看别人发的本机截图 | 看图玩家也要装支持 V2 的客户端，并且连在存着那张图的同一台服务器上 |

原版客户端没法直接看图，单纯用来转发聊天的插件也不能代替 V2 附件服务。

## 不同服务端怎么装 {#backend}

先停服，再按你实际承载玩家的后端类型选对应方式。**同一台后端只装一份 ChatImage 服务端就够了**：

| 服务端类型 | 放哪个文件 | 配置文件路径 |
| --- | --- | --- |
| Fabric / Forge / NeoForge 模组服 | 把[对应版本的模组](doc:start.install)放进 `mods/` | `config/chatimageconfig.json` |
| Bukkit 系插件服 | 把 `ChatImage-2.0.0+1.16.5+bukkit.jar` 放进 `plugins/` | `plugins/ChatImage/chatimageconfig.json` |

Bukkit 插件以 1.16.5 API 为基线，只负责 V2 附件收发，不会修改聊天格式。装之前可以顺手看一下[插件兼容性记录](doc:compatibility#plugins)。

混合服上，如果 Bukkit 插件启动时检测到已经加载了 ChatImage 模组，就会打印警告并自动停用。此时请修改模组的配置文件。部署前先核对 [CatServer](doc:compatibility.servers.catserver)、[Arclight](doc:compatibility.servers.arclight) 或 [Mohist](doc:compatibility.servers.mohist) 的实测范围。

## 开服后怎么确认通了 {#check}

1. 启动服务端，看看上面表格里对应的配置文件有没有正常生成。要改[文件上限或缓存目录](doc:server.attachments#config)的话，改完重启服务端生效。找两位装好 V2 客户端模组的玩家连进同一个后端。
2. 先发一条[网络图片](doc:guide.network-images)确认聊天通畅，再拖一张小 PNG 发出去，让**另一位玩家**把鼠标移上去第一次预览（发图人自己可能直接命中本地缓存，算不上验证下载）。
3. 如果发图时提示“服务器不支持 ChatImage V2，图片未发送”，先确认玩家连的是不是装了服务端的那个后端，用了代理服的话再去看[代理与排错](doc:server.proxy)。即便暂时没配通 V2，普通聊天和网络图片也不会受影响。

> **建议写进服规**：服务器是按 `ci://` 引用分发原图的，同服里只要拿到引用的人都能拉取图片。最好在服务器公告或指南里向玩家说明[附件的可见范围、大小上限和保留时间](doc:server.attachments)。

## 聊天插件改了图片链接怎么办 {#chat-plugins}

附件上传成功后，聊天插件还会处理包含 `ci://` 引用的消息。请用普通玩家权限发送一条带图片直链的 CICode，再上传一张新的小 PNG。让同一后端的另一位玩家核对收到的原文并首次悬停。若整条消息消失，先查频道和过滤记录。若只是颜色或样式分段，文字依然完整，检查客户端的[跨文本组件识别](doc:developer.style#components)。

先看接收端能否恢复预览。

- **本地附件**只在 `ci://` 后恰好有 32 位小写十六进制字符、一个 ASCII 空格和受支持的小写扩展名时，才会在显示时把这个空格当成点。支持 `png`、`jpg`、`jpeg`、`jfif`、`gif`、`bmp`、`ico`、`webp`。聊天原文、历史和 V2 协议保持不变。[裸引用](doc:reference.links#attachments)仍需开启 `checkImageUri`。
- **网络图片**的 HTTP(S) 地址可能本来就含有空格，客户端不会猜测哪些空格应当换成点。EssentialsX Chat 改写外链时，仍需按服规配置发送者权限。
- **链接按钮**如 SweetChat 的 `[链接]`、TrChat 的 `[网站]`，开启 `experimentalTextComponentCompatibility` 后才会尝试识别。方括号标签的 `OPEN_URL` 点击目标必须是完整的 HTTP(S) 图片地址，悬浮提示也必须显示同一地址。单独发的裸链接还需开启 `checkImageUri`。详见[组件条件](doc:developer.style#components)。

下表记录了原始插件配置下的现象和保留原文的办法。需要调整时先备份配置，在测试服只改对应规则，保留其他过滤规则。重启后让同一位玩家换新图片复测。

| 测试环境 | 接收端现象 | 服主可以怎么做 |
| --- | --- | --- |
| Paper 1.20.1 + EssentialsX Chat 2.20.1，Paper 1.21.8 + 2.21.2 | `photo.png` 变成 `photo png`，`ci://` 引用里的扩展名也会被拆开 | 检查**发送者**的 `essentials.chat.url` 权限。它允许发普通网址，请按服规只授予允许分享链接的玩家或组 |
| Leaves 1.21.8 + SweetChat 1.0.8 | CICode 中的 HTTP 地址变成“链接”，附件引用保持完整 | 在 `plugins/SweetChat/replacements.yml` 里移除把网址替换为“链接”的那一条 `https?` 正则及其替换内容 |
| Arclight 1.20.1 + TrChat 2.5.2 | 网址变成按钮，或回环地址中的 IP 被单独做成可复制文本 | 要保留网址原文，可在 `plugins/TrChat/function.yml` 的 `Custom` 下同时停用 `shareUrl` 和 `glowIP` 两条规则。只停用前者仍会拆分 IP |

在 Paper 1.20.1 的双客户端测试中，修复后的接收端可以预览默认权限下被改写的 V2 附件。HTTP 外链仍受权限影响，错误路径含 `%20`，图站返回 404。给发送者授予链接权限后，原路径返回 200。

TrChat 2.5.2 的原始链接按钮和仅保留 IP 高亮的拆分地址都通过了双客户端预览复测。测试使用回环 IP，域名链接请单独测试。两个 1.21.8 环境核对了接收消息和附件字节，尚未在原环境验证游戏内悬停。
