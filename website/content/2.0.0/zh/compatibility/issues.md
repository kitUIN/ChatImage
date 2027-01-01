## Fabric 1.20.2 独立构建 {#fabric}

Minecraft 1.20.2 请使用专属的 `ChatImage-2.0.1+1.20.2+fabric.jar`。1.20 与 1.20.1 共用 `ChatImage-2.0.1+1.20+fabric.jar`，混用会导致 1.20.2 最小安装启动失败。

## Fabric 1.21.9 和 1.21.10 翻译显示 {#translations}

Minecraft 1.21.9 与 1.21.10 共用 `ChatImage-2.0.1+1.21.9+fabric.jar`。若遇到 `/chatimage reload` 提示或设置界面显示原始翻译键（如 `padding.chatimage.gui`），请在[2.0.1 测试结果](doc:compatibility.reports.v201)中核对最新构建的 SHA-256 并更新文件。

![重载成功提示恢复为正常翻译文本](/media/fabric-201-view.webp)

![设置页按钮恢复为正常翻译文本](/media/fabric-201-settings.webp)

## Leaves 1.20.6 与 NeoForge 登录提示 {#leaves}

Leaves #215 搭配 NeoForge 20.6.144 时，偶发登录阶段 `neoforge:vanilla_filter` 重复注册冲突；正常连接后双向传图与重连均通过。如遇该提示，建议尝试重新连接或对照同版本 Paper 端。

## Forge 与 NeoForge 安装包 {#blocked}

Forge 1.18 至 1.18.2 共用 1.18.2 包，Forge 1.20 和 1.20.1 共用 1.20.1 包。NeoForge 1.21.6 的设置保存与重进世界均通过。请按[实测文件摘要](doc:compatibility.reports.v201#loader-results)核对同名 JAR。

## 插件服构建与白名单 {#plugin-builds}

Forge 46.0.14 与 Paper 1.20 #17 的双向传图和断线重连均通过。另有 24 项使用 [Paper 预发布版或 Leaves 实验版](doc:compatibility.reports.v201#plugin-builds)，请核对构建号。Paper 26.4 #71 和 26.4.1 #94 的实测环境开启了白名单。若客户端提示未列入白名单，请确认两名玩家都已获准入服。

## 共装排查与反馈 {#help}

遇到问题时，建议先在干净实例单装 ChatImage 确认正常，再加入[聊天模组](doc:compatibility.mods)或[插件](doc:compatibility.plugins)定位冲突。常见共装现象见[共装注意项](doc:compatibility#chat-addons)，提交反馈请附查询链接与[脱敏日志](doc:faq#report)。
