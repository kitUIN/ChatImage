## 发图命令 {#send}

| 命令 | 作用 |
| --- | --- |
| `/chatimage send <name> <url>` | 按自定义名称和链接生成一条 CICode 并发送 |
| `/chatimage url <url>` | 直接发送图片，按看图玩家的游戏语言显示默认名称 |

```text
/chatimage send "我的 小屋" https://chatimage.kituin.fun/media/cabin.png
/chatimage url https://chatimage.kituin.fun/media/cabin.png
```

名称里带空格、中文或标点时，用英文双引号括起来；图片地址始终放在最后。命令展开成 CICode 后同样不能超过 256 个字符。如果想在一条消息里同时发文字和多张图片，直接写 [CICode](doc:reference.cicode) 会更顺手。

用命令发本地图片时，在地址位置直接[拖入或粘贴一张图](doc:guide.commands#local)就行。即便开着“自动使用文件名”，`send` 也会保留你填的名称，`url` 也会保持默认名称。

## 帮助与重载配置 {#help}

输入 `/chatimage help` 可以列出所有命令，直接点击其中的条目就能填进输入框。手动改过客户端配置文件后，执行 `/chatimage reload` 就能马上生效，回头翻一下旧消息就能看到变化。

> **Forge 1.16.5 说明**：该版本通过聊天事件处理两条发图命令，没有注册客户端的 `help` 和 `reload`。平时可以直接在游戏设置界面里改，手改配置文件后重启游戏生效。

## 快捷键一览 {#keys}

| 操作 | 按键 |
| --- | --- |
| 打开 ChatImage 设置 | 默认 `End`，可在游戏按键绑定中修改 |
| [粘贴剪贴板图片](doc:guide.paste#paste) | 支持 AWT 的 Windows / Linux 客户端按 `Ctrl + V` |
| 提交草稿 / 取消上传 | `Enter` 发送，上传中途按 `Esc` 取消并保留草稿 |
| [重试失败的图片预览](doc:guide.retry) | 看到重试提示时，`Ctrl` + 点击图片名（macOS 用 `⌘` + 点击） |
