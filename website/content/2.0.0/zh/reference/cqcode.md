## 图片段的基本写法 {#image}

```text
[CQ:image,file=cabin.png,url=https://chatimage.kituin.fun/media/cabin.png]
```

CQ 图片码用一对方括号包住，必须以 `[CQ:image,` 开头。ChatImage 会读取其中的第一个 `url` 字段，`file` 字段可以省略；但如果消息里只有文件名或平台内部 ID、没有可访问的 `url`，客户端没法拉图，也就不会识别。显示名称由看图玩家的客户端按默认语言提供。

## 特殊字符转义 {#escape}

CQ 码参数里的 `,`、`[`、`]` 和 `&` 需要分别转义成 `&#44;`、`&#91;`、`&#93;` 和 `&amp;`。例如查询参数 `?w=40&amp;h=30` 解析后会还原成 `?w=40&h=30`。注意这和 [CICode 的转义规则](doc:reference.cicode#escape)不完全一样。

## 关闭 CQCode 识别 {#toggle}

把配置里的 `cqCode` 设为 `false` 后，聊天里会完整保留原始 CQ 码；格式不完整的图片段，以及它里面包含的网址，同样不会触发单独预览。想直观看看区别，可以去 [CQCode 桥接](doc:guide.cqcode)里切一下开关。
