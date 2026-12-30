嫌手打 `[[CICode,...]]` 太麻烦？直接用 `/chatimage` 命令就行，客户端会自动帮你展开成 CICode 发出去。

## 自定义名称 vs 默认名称 {#send}

下面两条命令可以逐条发出去对比一下效果：

```text
/chatimage send "小屋" https://chatimage.kituin.fun/media/cabin.png
/chatimage url https://chatimage.kituin.fun/media/cabin.png
```

第一条会显示你指定的 `[小屋]`，第二条则按看图玩家自己的游戏语言显示默认名称（比如中文显示 `[图片]`，英文显示 `[Image]`）。鼠标移上去看到的都是同一张图。

## 用命令直接发本地图片 {#local}

想用命令给本地截图起名也很简单：先输入 `/chatimage send "小屋"` 并敲一个空格，再把图片拖进聊天栏。看到后面自动填上 `ci-draft://` 占位符后按回车，上传完成就会在聊天里显示 `[小屋]`。

用默认名称同理，在 `/chatimage url ` 后面拖入文件即可。注意每条命令一次只能带一张图，想一口气发多张，直接[在普通聊天里拖入](doc:guide.local-images)更方便。两种方式都需要服务器支持 V2。

## 用 Tab 自动补全 {#completion}

点一下模拟器上方的“试试 / 补全”，或者直接在空聊天栏里打一个 `/`。按 `Tab` 会补出 `/chatimage`，再敲空格就能看到所有子命令。用 `↑`、`↓` 选定后按 `Tab` 填入（也可以直接鼠标点），连续按 `Tab` / `Shift + Tab` 可以前后切换候选项，按 `Esc` 收起列表，按 `Enter` 只发送当前输入框里的内容。

比如打完 `/chatimage s` 按 `Tab` 再加空格，后面灰色的 `<name> <url>` 只是参数提示，实际填的时候不用打尖括号。

## 名字带空格怎么写 {#edit}

把 `"小屋"` 改成 `"山间 小屋"`，保留外面的英文双引号，图片地址放在最后并用空格隔开就行。因为客户端最终还是会把命令展开成 CICode 发送，如果展开后超过 256 个字符的聊天长度上限，需要把名称或链接改短一点。

> 网页模拟器里只收录了 ChatImage 自己的命令。试试发一条 `/chatimage help`，点里面的命令可以直接填进输入框；模拟的 `/chatimage reload` 也只刷新当前场景的消息，不会动你电脑上的游戏配置。完整用法请看[命令与快捷键](doc:reference.commands)。
