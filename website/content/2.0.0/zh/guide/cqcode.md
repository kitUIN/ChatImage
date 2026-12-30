如果你所在的服务器接了 QQ 群消息桥，群里发过来的图片往往会带着一层 CQ 码。ChatImage 可以直接识别其中的图片链接，省去手动点开网址的麻烦。

## 识别群聊桥接过来的图片 {#bridge}

```text
[CQ:image,file=cabin.png,url=https://chatimage.kituin.fun/media/cabin.png]
```

开启“识别CQ码”时，这条消息会直接显示成默认图片名，鼠标移上去就能看图。关掉开关后，聊天里会立刻还原成完整的 CQ 码原文——即使你开着“识别网络图片链接”，被包在 CQ 码里的网址也不会被单独拆出来预览。

## 只有文件名没有网址怎么办 {#file}

可以试着把示例里的 `,url=` 和后面的网址删掉，只留 `[CQ:image,file=cabin.png]`。因为没有可访问的地址，客户端拿不到图，这段文字就会原样显示。

如果桥接过来的图片总是只剩文件名，需要让消息桥把玩家能访问的 `url` 一并带上，或者改发[带名称的 CICode](doc:guide.cicode)。更详细的字段和转义规则请看 [CQCode 语法](doc:reference.cqcode)。
