## 哪些裸链接会被自动识别 {#extensions}

`checkImageUri` 默认开启。只要聊天里出现常见的 HTTP(S) 图片链接，且路径以以下后缀结尾（不区分大小写），ChatImage 就会自动把它变成可悬停预览的图片名：

```text
.png  .png!thumbnail  .jpg  .jpeg  .gif  .webp  .bmp  .ico
```

后缀后面可以带常见查询参数或锚点（比如 `https://chatimage.kituin.fun/media/cabin.png?size=small`）；没写 `http://` 或 `https://` 的普通域名会默认按 HTTPS 尝试。发消息时最好在链接前后各留一个空格，免得旁边的文字或标点被连成网址的一部分。

WebP 现已支持有损、无损静图以及动态 WebP，透明通道也能正常显示。无论是裸链接、CICode 还是本地附件，鼠标移到图片名上就能看；动态 WebP 和 GIF 共用[动图倍速设置](doc:guide.gif#settings)。

## 聊天里只显示 `ci://` 怎么办 {#attachments}

“识别网络图片链接”同样管着裸的 `ci://` 附件引用。按 `End` 打开这个开关，再回头看原消息就会变成图片名。关掉它时，裸的 `ci://` 会保留成文字，但包在 [CICode](doc:reference.cicode#url) 里的附件照样能正常预览。本地附件由当前服务器直接下发，不需要在浏览器里打开。

## 链接明明有效，为什么没识别成图片 {#limits}

- **后缀不标准**：如果图片后缀藏在查询参数里、地址压根没有后缀，或者参数比较复杂，建议改用[完整的 CICode](doc:reference.cicode#url)明确包起来。另外，拖入文件支持的格式和裸链接识别的后缀并不完全一致。
- **在无效标签内部**：写坏的 CICode，或者关闭识别后的 CQ 码，里面的链接不会再被单独挑出来预览。
- **被聊天插件拆色**：如果同一条链接被服务器插件切成了多种颜色或样式，检查一下 `experimentalTextComponentCompatibility` 有没有开，原理可以看[文本组件边界](doc:developer.style#components)。

如果还是只显示原始链接，可以先去[网络图片](doc:guide.network-images)里试试识别开关；如果已经出现了绿色名字但图打不开，请参考[加载失败与重试](doc:guide.retry)。
