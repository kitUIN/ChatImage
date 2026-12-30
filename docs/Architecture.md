# ChatImage 架构与修改入口

## 代码分层

| 层 | 职责 | 修改入口 |
|---|---|---|
| ChatImageCode | CICode 编解码、草稿、原图和纹理缓存、V2 传输与存储 | 同级仓库的 `ImageAccess`、`DraftMessage`、`DraftSelections`、`ImageCommand`、`ImageCache`、`ImageOriginals` 和 `protocol/` |
| 共享客户端 | 聊天输入、预览交互、聊天组件改写、配置数值和连接生命周期 | [公共 Java 模板](../origin/src/main/java/io/github/kituin/chatimage/) |
| 加载器 | 注册事件、转发游戏包、处理不同版本的控件和渲染 API | [Fabric](../fabric/origin/)、[Forge](../forge/origin/)、[NeoForge](../neoforge/origin/) |
| Bukkit 插件 | 只注册 V2 插件消息频道，以当前玩家连接标识会话，在主线程发送回复 | [ChatImagePlugin](../bukkit/origin/src/main/java/io/github/kituin/chatimage/bukkit/ChatImagePlugin.java)、[构建模板](../bukkit/origin/build.gradle) |
| 26.x | 共用 Mojang 命名的客户端实现和按次版本切换的绘制 API | [绘制模板](../origin/src/main/java/io/github/kituin/chatimage/mixin/DrawContextMixin26.java)、[NeoForge 入口](../neoforge/origin/src/main/java/io/github/kituin/chatimage/ChatImage26.java) |

ModMultiVersion 从根目录和加载器目录的 `origin/` 模板生成目标工程。Fabric 和 NeoForge 的 26.x 工程都直接编译各自的 `src/main/java`，并打包 `src/main/resources`。修改模板后在仓库根目录用 JDK 21 执行 `./init.ps1` 或 `bash init.sh`。

- 少量 API 差异用 `IF` 分支，例如 [设置界面](../origin/src/main/java/io/github/kituin/chatimage/gui/SettingsScreen.java) 在 26.4 切换绘制方法签名。重复出现的类型名放入[别名表](../.idea/ModAliasState.xml)。
- 实现差异大时，使用互斥的 `ONLY` 和相同的 `RENAME`。以[共享聊天界面](../origin/src/main/java/io/github/kituin/chatimage/mixin/ScreenMixin26.java)为例，26.x 生成 `ScreenMixin.java`，旧版从各加载器的 `ScreenMixinLegacy.java` 生成同名文件。不要让任一模板直接占用输出文件名，加载器的同路径文件会遮蔽公共模板。
- 共享代码中的 Fabric 客户端注解和导入只在 Fabric 条件内生成。加载器入口、网络注册和模组元数据留在各加载器模板中。改动后用[生成回归测试](../tests/test_templates.py)检查两个加载器的版本边界。

## 发送附件

1. 拖放和粘贴通过 [ChatDraft](../origin/src/main/java/io/github/kituin/chatimage/paste/ChatDraft.java) 操作当前输入框。`EditBoxAccessor` 提供选区另一端的位置，重复文本也能准确替换。文件路径只保留在本地，输入框用 `ci-draft://` 占位符。开启 `autoUseFileName` 后，`DraftSelections` 为 CICode 加入可编辑的名称。剪贴板位图始终禁用自动命名。
2. 粘贴位图时，[ClipboardImage](../origin/src/main/java/io/github/kituin/chatimage/paste/ClipboardImage.java) 在有限队列里编码 PNG。[DraftController](../origin/src/main/java/io/github/kituin/chatimage/paste/DraftController.java) 等待本次消息涉及的临时文件就绪。取消提交保留可编辑草稿，丢弃草稿时清理临时文件。用户拖入的原文件不归控制器管理。
3. `ImageAccess.Draft` 用 Play 连接识别选图所属的会话，再用当前 V2 连接执行上传。`DraftMessage` 校验位置和最终消息长度，`ImageCommand` 统一处理命令的转义与长度。全部附件收到 `STORED` 后，才在游戏线程调用原版发送流程。
4. [ImageCommands](../origin/src/main/java/io/github/kituin/chatimage/command/ImageCommands.java) 维护 Brigadier 命令树。Forge 1.16.5 通过客户端聊天事件调用同一核心编码逻辑。

## 服务端缓存

模组启动时调用 `V2.startServer`，读取 `config/chatimageconfig.json`。Bukkit 插件通过 `V2.tryStartServer` 读取 `plugins/ChatImage/chatimageconfig.json`。配置无效时记录错误，在注册频道前停用插件。混合端检测到已加载的 ChatImage 模组时也会跳过注册。插件卸载调用 `V2.stopServerAndWait`，以便类加载器关闭前完成清理。

`Peer` 建立连接时协商文件上限。双方支持 `DIRECTIONAL_LIMITS` 时，上传使用服务端的 `MaxFileSize`，下载使用查看者的 `MaxFileSize`。调低接收上限立即生效，提高接收上限需重连，调整单人世界上传上限需重进世界。`Transfer` 校验原图后，`AttachmentStore` 负责容量、数量和有效期，`AttachmentDirectory` 负责发布和恢复索引。索引在独立线程恢复，握手可以先完成，依赖索引的请求有界排队。新引用发布后的 120 秒内，按文件数和容量回收均跳过它。服务端停止时关闭传输，保留有效附件。

## 收件与预览

- [ComponentRewriter](../origin/src/main/java/io/github/kituin/chatimage/message/ComponentRewriter.java) 只重建需要替换的消息分支。`MinecraftMessages` 负责访问各版本的组件、样式和翻译。解析阶段不请求图片。
- [ImagePreview](../origin/src/main/java/io/github/kituin/chatimage/preview/ImagePreview.java) 先检查显示许可，再请求纹理，计算图片和背景尺寸。加载器完成绘制后调用 `drawn()` 推进 GIF 和动态 WebP。临时错误由用户按住 Ctrl 点击重试。26.x 成书和聊天界面共用点击处理器，书页只在命中检测时为没有点击事件的悬浮文本添加临时标记。
- [ClientRuntime](../origin/src/main/java/io/github/kituin/chatimage/integration/ClientRuntime.java) 初始化客户端并统一处理断线。[PlaySession](../origin/src/main/java/io/github/kituin/chatimage/network/PlaySession.java) 提供每条连接的握手入口，`ImageCache` 记录待完成的请求与错误。频道注册后，下一次获准悬停可重试尚未就绪的附件。核心 `TransferQueue` 管理排队、方向配额和下载去重。详细帧格式见 [V2 协议](ChatImage-Protocol-V2.md)。
- [SliderSetting](../origin/src/main/java/io/github/kituin/chatimage/settings/SliderSetting.java) 统一数值范围、单位换算与保存。文件上限在界面使用 MiB，在 JSON 中使用 KiB。动图倍速 `gifRate` 以 0.05× 为一档，初始化界面时不会将旧 `gifSpeed` 换算出的精确值改写成最近一档。

## 验证与打包

按[本地测试指南](../tests/README.md)准备匹配版本的核心库，用 **ChatImageTestRunner** 运行 Forge 1.20.1 游戏内回归。共享逻辑测试、其他版本构建和游戏内结果分别记录。

打包时将 `tests/mc.py build` 生成的 `report.json` 交给[产物校验器](../tests/verify_v2_jars.py)。同一目标的重试报告放在后面。`--all --assemble` 要求每个目标的源码指纹和核心库内容都匹配，生成的独立 JAR 与 ZIP 逐字节核对。
