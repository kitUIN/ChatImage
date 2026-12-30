成书里可以把一张图藏在一句话里。把鼠标移到第一页绿色的“查看小屋”上，就能看到照片。移开鼠标，书页上还是原来的文字。

## 翻页与确认查看 {#read}

1. 点右下角的箭头翻到第二页。焦点在书里时，也可以用 `←` 和 `→` 翻页，按 `Tab` 选中文字查看提示。
2. “查看松林”用一张普通风景照演示 [查看确认](doc:guide.confirmation#allow)。默认开启警告时，点文字后选“否”会回到这一页。选“是”后，再次悬停才会加载照片。想重新试一次，点“重置许可”。
3. 把鼠标移到蓝色的“返回首页”上，会看到普通的文字提示。点一下就能跳回第一页，原版的 `change_page` 仍然有效。

## 给书页文字加上图片 {#hover}

点“编辑书页”，把**书页文字**改为“我的家”，**悬浮提示**填下面这一整行。再悬停“我的家”，图片仍然是同一张小屋照片。

```text
[[CICode,url=https://chatimage.kituin.fun/media/cabin.png,name=小屋]]
```

试着在图片码前加上“照片”两个字，或者在末尾多敲一个空格。此时悬浮框会原样显示文字。删掉多余内容，只留一条完整的 [CICode](doc:reference.cicode)，图片就能再次显示。

## 在游戏里使用 {#component}

制作成书时，把图片码放进书页文本组件的 `show_text` 悬浮事件里。直接在书与笔里输入图片码只会写出文字。下面是 Java 版 1.20.1 的一个文本组件，编辑面板里的“复制组件 JSON”会按当前输入生成同样格式的片段。

```json
{
  "text": "查看小屋",
  "color": "dark_green",
  "underlined": true,
  "hoverEvent": {
    "action": "show_text",
    "contents": "[[CICode,url=https://chatimage.kituin.fun/media/cabin.png,name=小屋]]"
  }
}
```

阅读者需要安装 ChatImage 才能看到图片。其他游戏版本的组件写法可能不同，详见[文本与悬浮事件](doc:developer.style#hover)。
