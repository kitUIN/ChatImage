# ChatImage 发布

[发布工作流](../.github/workflows/build.yml) 将 Fabric、Forge 和 NeoForge 模组发布到 GitHub、Modrinth 和 CurseForge。Bukkit 插件随同一个 Release 发布到 GitHub 和 Modrinth。[Maven 工作流](../.github/workflows/maven.yml) 单独手动运行，只发布模组。

## Bukkit 插件

每次构建只生成一份服务端插件。文件名中的 `1.16.5` 是编译使用的 API 基线。更新兼容性测试后，在 [support_version.txt](../bukkit/bukkit-1.16.5/support_version.txt) 中列出已验证的 Minecraft 版本。Modrinth 使用同一 ChatImage 项目，创建标有 Bukkit、Spigot、Paper 的独立版本，运行环境为专用服务器。在插件服的 `plugins/` 目录安装即可，玩家收发本地图片仍需要 V2 客户端模组。

补发早于自动发布插件的标签时，先将已验证的插件附加到对应 GitHub Release，再从主分支选择 `resume=modrinth`。补发流程会识别额外的 Bukkit 附件，校验文件摘要、插件描述和 V2 服务端入口，并跳过已经发布的版本。

## 发版前预演

1. 确认 [version.txt](../version.txt) 是准备发布的模组版本，[code_version.txt](../code_version.txt) 对应的 ChatImageCode JAR 和 POM 均可从 [Maven releases](https://maven.kituin.fun/releases/io/github/kituin/ChatImageCode/) 下载。缺失时工作流会在启动构建矩阵前停止。
2. 在 GitHub Actions 的「发布」中选择要预演的分支，保留默认勾选的 `dry_run`，留空 `tag`。预演会完整构建模组并保存临时 Actions 产物。每个目标都成功后，在运行摘要里查看各平台的上传和跳过清单。
3. 分支预演按正式版和空日志生成计划。填写已发布的 `tag` 或直接选择标签，可以预演对应 Release 的真实类型、更新日志和附件。预演只读取公开的模组站数据，不会验证上传令牌或写入发布平台。

## 自动发布与补发

从包含新版工作流和脚本的提交创建 GitHub Release。标签须与模组版本相同，可以带小写 `v` 前缀，例如 `2.0.1` 或 `v2.0.1`。填写 Markdown 更新日志后点击发布。勾选预发布会使用 `beta`，否则使用 `release`。仅推送标签或保存草稿不会触发发布。

工作流锁定标签提交，使用 JDK 21 生成工程，再按各加载器测试工作流选择 Gradle JDK。所有目标都构建成功，且文件清单、JAR 和平台版本检查通过后，才会依次上传 GitHub Release 附件、[Modrinth](https://modrinth.com/mod/chatimage) 和 [CurseForge](https://www.curseforge.com/minecraft/mc-mods/chatimage)。两个模组站使用 Release 正文作为更新日志。需要仓库密钥 `MODRINTH_TOKEN` 和 `CURSEFORGE_TOKEN`，GitHub 附件使用工作流自带的令牌。

平台之间无法原子提交。若某个平台中途失败，可重跑失败任务，或在「发布」中指定同一 `tag` 并取消勾选 `dry_run`。补发前会重新核对标签和版本。

- GitHub 按附件文件名跳过。补发其他平台时复用已有附件的原始字节。
- Modrinth 按完整版本号或文件名跳过。
- CurseForge 通过 [CFWidget 公开索引](https://cfwidget.com/) 检查文件名，不向该索引发送令牌。上传成功后将文件 ID 记在对应的 GitHub 附件显示标签中，便于索引更新前跳过已上传的包。若上传成功但写入 ID 失败，先核对 CurseForge 文件状态，等待索引更新后再重跑。

重复运行不会覆盖已发布的包或更新其日志。要替换二进制文件，请使用新版本号。

如果 GitHub 已有全部 JAR，只需要补发一个模组站，在 Actions 的「发布」中选择包含补发功能的主分支，填写已发布的 `tag`，并在 `resume` 中选择 `curseforge` 或 `modrinth`。保留 `dry_run` 可先预览，取消勾选后才会上传。工作流按标签提交生成清单，逐一核对 GitHub 附件的 SHA-256，复用原始文件。缺少附件或摘要不符时停止。补发只使用所选平台的密钥。

## Maven

在 Actions 中选择「Maven」和要发布的提交所在标签。默认 `dry_run` 会检查各目标坐标，并将缺失的版本构建到 Runner 的临时 Maven 仓库。取消勾选后，临时发布验证成功才会使用 `KITUIN_USERNAME` 和 `KITUIN_PASSWORD` 执行远端发布。

远端 POM 和 JAR 都存在时跳过，两者都返回 404 时才允许新发布。只存在其中一项、网络错误或服务异常均会停止该目标。Maven 的运行结果不会影响模组站发布。
