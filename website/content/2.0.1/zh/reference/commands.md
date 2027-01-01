## 先发默认名称，再试自定义名字 {#send}

先发第一条看看默认的 `[图片]` 效果，再发第二条对比一下自定义名称 `[山间 小屋]`：

```text
/chatimage url https://chatimage.kituin.fun/media/cabin.png
/chatimage send "山间 小屋" https://chatimage.kituin.fun/media/cabin.png
```

- `/chatimage url <url>`：用看图玩家客户端语言对应的默认名称。
- `/chatimage send <name> <url>`：自己指定显示名。名字里带空格、中文或标点时用英文双引号括起来，图片地址放在最后。
- 命令展开成 CICode 后同样受 256 字符限制；要在一条消息里图文混排或发多张图，直接用 [CICode](doc:guide.cicode) 更方便。

## 查看帮助与重载配置 {#help}

输入 `/chatimage help` 可以列出所有命令，点一下里面的条目就能直接填进聊天框。手改过配置文件后，在游戏里跑一条 `/chatimage reload`，再回看之前的消息就能立刻看到识别效果有没有变。

> **Forge 1.16.5** 是通过聊天事件拦截发图命令的，没有注册客户端的 `help` 和 `reload` 命令。调设置可以直接用游戏内界面，手改配置文件后重启客户端生效。

## 常用快捷键一览 {#keys}

1. 打开 ChatImage 设置：默认 `End`，可在按键绑定里改。
2. [粘贴图片](doc:guide.paste#paste)：支持 AWT 的 Windows / Linux 客户端用 `Ctrl + V`，macOS 请直接拖放文件。
3. 按 `Enter` 提交草稿。上传期间，快捷栏上方的操作栏（Action Bar）会持续显示“图片上传中，按 Esc 取消”。按 `Esc` 可取消上传并保留草稿。上传结束后提示自动消失，失败原因会保留在聊天记录里。
4. 失败重试：看到可重试提示时，按住 `Ctrl` 点击图片名（macOS 按 `⌘`）。

## 上传一直没完成怎么办 {#timeout}

先按 `Esc` 确认草稿还在，换一张小图再发一次试试；还是不行的话，按[排查附件超时](doc:faq.timeout)一步步定位是上传还是下载环节的问题。
