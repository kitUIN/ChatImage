如果你想在自定义命令、成书或插件消息里让一段普通文字支持悬停看图，可以直接借用 Minecraft 原生的悬浮事件，或者调用客户端提供的工具方法。

## 让任意文字悬停显示图片 {#hover}

用目标 Minecraft 版本的文本组件 API 创建一个 `show_text` 悬浮事件，把下面这行完整内容作为提示的全部文本即可：

```text
[[CICode,url=https://chatimage.kituin.fun/media/cabin.png,name=小屋]]
```

比如把可见正文写成“查看小屋”，装了 ChatImage 的玩家把鼠标移上去就会直接弹出图片。要注意提示文本里**只能有这一条 CICode**——多加空格、说明文字或第二条图片码都会让它退回普通的纯文字悬浮提示，所以说明请写在可见正文里。另外不同 Minecraft 版本的文本组件序列化格式有所区别，按目标版本构造即可。

在[成书模拟器](doc:guide.book)里可以分别修改书页文字和悬浮提示，试试图片预览、查看确认和普通翻页链接。

## 文本组件的识别边界 {#components}

ChatImage 会在聊天消息自动换行之前先生成带图片预览的显示组件，聊天历史和日志里存的依然是原文。

开启 `experimentalTextComponentCompatibility` 时，客户端会尽量把被颜色或样式切碎的连续文字拼起来识别。关掉之后，横跨多个子组件的图片码会原样保留成文字。使用翻译组件时，每个参数是分开扫描的，别把同一条图片码拆进多个翻译参数里。

这个开关也控制[聊天插件链接按钮](doc:server.setup#chat-plugins)的识别。插件如要把图片网址替换成 `[链接]` 这样的按钮，请同时满足以下条件。

1. 在空文本父组件上设置 `OPEN_URL`，目标为完整的 HTTP(S) 图片直链。父组件的 `SHOW_TEXT` 提示须显示完全相同的地址。地址与前后说明之间要有空白字符或换行，以免把另一个链接的前半段当成目标。
2. 让子组件组成方括号标签。括号内用 1 到 32 个字母、汉字、数字、空格、下划线或连字符。子组件可以分色，不能另设点击、悬浮或插入操作。
3. 按钮须替代 CICode 的整个 `url=` 值，或者独立代表一条裸链接。后一种情况还需开启 `checkImageUri`，预览旁会保留原按钮。只替代地址片段、替代名称或嵌在 CQ 码里的按钮都不会按图片网址处理。

## 在客户端代码里构造组件 {#api}

模组构建中可以直接使用 `io.github.kituin.ChatImageCode.ChatImageCode` 和 `io.github.kituin.chatimage.tool.ChatImageStyle`。在返回文本组件、并处理 `InvalidChatImageCodeException` 的方法里这样写：

```java
ChatImageCode code = ChatImageCode.lazy(ChatImageCode.parseExact(encoded));
return ChatImageStyle.messageFromCode(code);
```

- `parseExact` 要求整段输入恰好是一条完整的 CICode；
- `lazy` 会把图片加载推迟到玩家真正悬停时，不会在解析聊天阶段发请求；
- 如果需要保留已有样式，可以改调 `messageFromCode(code, base)`。

所有版本都使用原版 `show_text`。如果成书、命令或插件曾使用自定义图片悬浮动作，请将提示内容改为一条完整的 CICode。客户端代码请针对目标版本编译，跨平台消息桥也可以直接发[文本图片码](doc:developer.integration)。
