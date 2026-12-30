这里是一片空白的聊天沙盒，你可以把各种图片语法混在一起随便试，不用担心弄乱游戏里的配置。

## 把三种写法混在一条消息里 {#mix}

复制下面这一行发出去试试：

```text
https://chatimage.kituin.fun/media/cabin.png 和 [[CICode,url=https://chatimage.kituin.fun/media/pines.png,name=松林]] 还有 [CQ:image,url=https://chatimage.kituin.fun/media/river.gif]
```

两种识别都开着时，依次把鼠标移到三个绿色标签上，分别能看到小屋、松林和河流。关掉“链接识别”，第一处就会变回原始网址；再关掉“CQCode 识别”，第三处也会退回 CQ 码；只有中间手写的 CICode 始终生效。

## 怎么接着折腾 {#session}

你可以从其他指南页把示例和当前设置一键带到这里，也可以随时清空历史重新开始。只有按回车或点发送才会把消息送进聊天栏；刷新网页就会清空本次试验，复制页面链接也只会分享默认场景，不会把你输入的内容带出去。

> 预览自己贴进去的站外链接时，浏览器会直接请求对应图站，别往里粘贴带密钥或私密令牌的网址。另外，模拟器无法直接读取你手打的本机文件路径，想试用本地图片请去[本地图片](doc:guide.local-images)里选文件。
