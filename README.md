<div align="right">
🌍<a href="README_EN.md">English</a> / 中文
</div>

<p align="center">
  <img src="https://github.com/kitUIN/ChatImage/assets/68675068/97d44fa0-ce85-4f6e-9ea9-91bbf7240fea" width="350" height="220" alt="ChatImage">
</p>
<div align="center">

# ChatImage

✨ 在 Minecraft 聊天栏中显示图片 ✨

</div>
<p align="center">
  <a>
    <img src="https://img.shields.io/badge/license-MIT-green" alt="license">
  </a>
  <a>
    <img src="https://img.shields.io/badge/Forge-395879" alt="Forge">
  </a>
  <a>
    <img src="https://img.shields.io/badge/Fabric-527551" alt="Fabric">
  </a>
  <a>
    <img src="https://img.shields.io/badge/NeoForge-cc6938" alt="NeoForge">
  </a>
  <a>
    <img src="https://img.shields.io/github/v/release/kitUIN/ChatImage" alt="release">
  </a>
</p>
<p align="center">
  <a href="https://chatimage.kituin.fun/">📖文档</a>
  ·
  <a href="https://github.com/kitUIN/ChatImage/issues/new/choose">🐛提交建议</a>
  ·
  <a href="https://www.curseforge.com/minecraft/mc-mods/chatimage">⬇️CurseForge</a>
  ·
  <a href="https://modrinth.com/mod/chatimage">⬇️Modrinth</a>
</p>

> [!TIP]
> 经过一年的“大睡理论”实践，现在开始重新恢复更新🤗

> [!WARNING]
> Forge 构建最高对应 Minecraft 1.20.3，更新的游戏版本请选用 Fabric 或 NeoForge。

## 快速上手

[2.0.0 更新日志](https://chatimage.kituin.fun/zh/2.0.0/releases/) · [从 1.x 升级](https://chatimage.kituin.fun/zh/2.0.0/start/upgrade/)

装好 ChatImage 后，进游戏在聊天栏发送下面这行文字，再按 `T` 打开聊天，把鼠标移到绿色的 `[小屋]` 上就能看到图片：

```text
[[CICode,url=https://blog.kituin.fun/img/bg.png,name=小屋]]
```

- **支持的图片**：除了常见静图外，还支持 GIF 以及静态、动态 WebP。
- **发送本地图片**：把图片直接拖进聊天栏或粘贴进来，按回车上传（macOS 目前需要拖入文件）；上传途中按 `Esc` 可以取消并保留草稿。
- **联机要求**：ChatImage 2.0.0 的本地图片传输使用 [V2 协议](docs/ChatImage-Protocol-V2.md)，需要发图端、服务端和看图端同时支持 V2。服务端没装时，普通聊天和 HTTP(S) 图片链接依然可以正常使用。另外，同服里只要拿到图片引用（`ci://`）的玩家都可以请求原图，发私人截图前记得裁掉敏感信息。
- **快捷设置**：游戏中按 `End` 打开设置界面。
  - **动图倍速（`gifRate`）**：同时控制 GIF 和动态 WebP 的播放速度，默认 `1.0` 为原速（`0.5` 半速、`2.0` 双倍速），滑块范围 `0.10×`–`4.00×`、步进 `0.05×`。旧配置里的 `gifSpeed` 会自动按原速度换算，并在下次保存时转为 `gifRate`。
  - **自动使用文件名**：默认关闭。开启后，拖入或粘贴 `海边.日落.png` 会自动在 CICode 中填入可编辑的 `海边.日落`（其他玩家也能看到这个名字）。直接粘贴剪贴板截图、使用裸引用，或加上文件名后消息超长时，仍会使用默认名称。

更多用法请看文档站：[交互指南](https://chatimage.kituin.fun/zh/latest/guide/network-images/) · [安装与依赖](https://chatimage.kituin.fun/zh/latest/start/install/) · [配置说明](https://chatimage.kituin.fun/zh/latest/reference/config/) · [兼容性](https://chatimage.kituin.fun/zh/latest/compatibility/) · [常见问题](https://chatimage.kituin.fun/zh/latest/faq/)（也可以[在本地运行或维护双语文档站](website/README.md)）。

## 服务端与插件服

- **Bukkit 插件服**：把 `ChatImage-2.0.0+1.16.5+bukkit.jar` 放进服务端的 `plugins/` 目录重启即可。插件基于 1.16.5 API，只负责 V2 附件收发，不会改动聊天格式；玩家仍然需要安装支持 V2 的客户端模组才能收发本地图片。
- **混合端（CatServer、Mohist 等）**：只装一份服务端实现就够了。如果 Bukkit 插件在启动时检测到已经加载了 ChatImage 模组，会自动打警告并停用自己，把附件交给模组处理；仅装了 Forge 而没装 ChatImage 模组时，插件会正常工作。

### 附件大小与缓存配置

模组服使用 `config/chatimageconfig.json`，Bukkit 插件使用 `plugins/ChatImage/chatimageconfig.json`，服务端启动时读取：

```json
{
  "MaxFileSize": 10240,
  "serverCache": {
    "directory": "ChatImageCache/server",
    "maxFiles": 1000
  }
}
```

- **`MaxFileSize`**：单位为 KiB，默认 10 MiB，V2 协议硬上限为 16 MiB。联机上传受服务端上限控制（换服不会改写你的本地设置）；在客户端调低“文件上限”会立刻限制下载，调高接收上限需要重连，调整单人世界上传上限需要重进世界。遇到不支持分别协商上传/接收上限的旧版 V2 时，双向会取双方较小值。
- **`directory`**：可填绝对路径，或相对于服务端工作目录的路径。校验通过后，服务端会直接以 `ci://` 后面的内容作为文件名存盘。外部工具可以只读访问原图，不要删改里面的 `.chatimage` 索引目录。
- **`maxFiles`**：可设为 `1` 到 `32768`，每个有效引用计 1 个文件。附件最长保留 24 小时，已提交内容总占用上限为 512 MiB。超出数量或容量时，服务端会按最近访问时间清理，跳过正在读取或刚上传不到 120 秒的文件；如果一时腾不出空间，会提示繁忙并保留发送者的草稿。注意把数量上限设得足够装下同一条消息里的所有附件。只要还没过期或被清理，发图人离线、服务端重启后依然可以查看。

## 参与开发

想了解共享模板、加载器适配和 26.x 版本条件的分工，可以先看[架构与修改入口](docs/Architecture.md)。

核心库版本写在 [code_version.txt](code_version.txt) 里。如果用到了尚未发布的版本，请先在同级的 ChatImageCode 仓库切到对应的 `gradle` 分支，用 JDK 17 执行 `./gradlew build publishToMavenLocal`（Windows 下用 `.\gradlew.bat build publishToMavenLocal`）发布到本地 Maven 仓库；远程构建前同样需要确保该版本可用。

游戏内回归测试使用 **ChatImageTestRunner**，目前支持 Windows x64 上的 Minecraft 1.20.1（Forge 47.4.32、Java 17）。[本地测试指南](tests/README.md)介绍了如何用桌面程序或命令行测试当前源码，以及如何为其他版本运行构建检查。

- **环境要求**
  - IntelliJ IDEA Ultimate（建议 2023.2.7 及以上）
  - [ModMultiVersion-0.14.0](https://plugins.jetbrains.com/plugin/24872-modmultiversion) 及以上
  - JDK 21
- **初始化工程**
  ```sh
  ./init.ps1
  ```
