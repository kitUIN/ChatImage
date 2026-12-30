欢迎提 Issue、修 Bug 或帮忙完善文档。

## 反馈 Bug 与定位问题 {#issue}

提新问题前先去 [GitHub Issues](https://github.com/kitUIN/ChatImage/issues) 搜一下有没有人遇到过同样的情况。提交时带上[脱敏后的复现步骤](doc:faq#report)，顺便注明问题出在输入、发送、识别、下载还是渲染哪一步；如果涉及界面改动，附一张裁好的修改前后对比图会直观很多。

## 修改模组代码与构建 {#build}

1. 在 [ChatImage 仓库](https://github.com/kitUIN/ChatImage) 里找到对应的模板源码。ModMultiVersion 会重新生成各个版本的源码。请修改共享模板或加载器模板。26.x 的客户端代码由 Fabric 和 NeoForge 共用。
2. 确认模组版本和核心库版本匹配。如果你用到的是还没公开发布的 ChatImageCode 版本，先用 JDK 17 构建对应分支并发布到本地 Maven 仓库。
3. 在仓库根目录用 JDK 21 执行 `./init.ps1`（或 `bash init.sh`）重新生成工程，再切进具体目标目录跑 Gradle `clean build`。注意 Forge 1.20 用 JDK 17，Minecraft 26.x 用 JDK 25。
4. 改到了版本条件分支时，把条件两侧的目标都编一遍；改了共享的 26.x 客户端代码，则 Fabric 和 NeoForge 两边都要验证。行为自测可以参考[接入检查清单](doc:developer.integration#check)。
5. 游戏内回归使用 **ChatImageTestRunner**。目前支持 Windows x64 上的 Minecraft 1.20.1、Forge 47.4.32 和 Java 17。按仓库的 `tests/README.md` 选择用例，测试当前改动时勾选“运行前从源码构建”。其他版本的实测结果请单独记录。

## 修改文档站 {#docs}

动手前先看一眼页面底部标明的“当前版本”和“正文来源”：如果只是某一版特有的行为改动，就在那一版新建修订；如果是所有版本都适用的勘误或润色，直接改来源文件就行。记得让中英文的稳定锚点保持一致，并确认文字步骤和上方的交互模拟器对得上。

提 PR 时请写明测过的加载器和 Minecraft 版本，把“编译通过”“游戏内实测”和“未验证”分开列出来；纯文档改动在 `website/` 里跑通测试、构建和链接检查即可。
