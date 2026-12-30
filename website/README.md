# ChatImage 文档站

站点使用 VitePress 和 Vue，依赖独立于模组构建。需要 Node.js 20 或更新版本。以下命令在 `website/` 运行。

```sh
npm ci
npm run dev
```

开发站包含标为“演示”的 2.0.1。首次打开从终端打印的本机地址进入，点击“发送第一张图片”。修改 Vue 或样式支持热更新。修改清单、快照、场景或 Markdown 后重新运行开发命令，生成新路由。

| 命令 | 用途 |
| --- | --- |
| `npm test` | 用 Node 检查版本图、链接、翻译、搜索、聊天解析与快照 |
| `npm run build` | 生成公开站并校验静态 HTML、资源、站内链接和搜索锚点，输出至 `.vitepress/dist/` |
| `npm run build:preview` | 生成含演示版本的独立产物 `.vitepress/dist-preview/`，执行同样检查 |
| `npm run preview` | 本机预览最近一次构建。开发和预览服务器对旧地址及 latest 返回临时跳转 |
| `npm run test:e2e` | 重建预览站，自动启动本机服务，运行 Playwright 桌面、触屏和禁用脚本用例 |

端到端测试会优先使用 Windows 标准位置的 Chrome，也可以设置 `PW_CHANNEL=chrome`。其他环境可先执行 `npx playwright install chromium`。测试只使用站内样图和拦截的模拟响应。

## 维护正文和演示

- [页面目录](catalog/pages.mjs)维护永久 ID、分组、默认路径、双语标题、标签和搜索别名。[发布清单](catalog/releases.mjs)中只有 `state: 'public'` 的版本进入公开站。默认值单独指定，补发旧版时保持不变。
- [中文](content/2.0.0/zh)和[英文](content/2.0.0/en)的文件路径由页面 ID 中的点换成斜线得到。正文从段落或二级标题开始。标题写作 `## 参数 {#url}`，文内使用 `[URL](doc:reference.cicode#url)`。所有链接在阅读版解析，插图相对于原稿解析。跨版本使用的样图放在 [shared/media](shared/media)。
- [场景](scenarios/index.mjs)提供双语输入、初始消息、控件和演示步骤。新版本的 `scenarios` 只需列出有变化的场景和顶层字段。页面和演示互相独立。聊天记录、外链许可与选取的文件只保留在内存，刷新清空。
- [数据快照](data/index.mjs)包含配置定义、构建声明和逐环境证据。变动时增加快照并指定 `data`。不要用新主分支默认值回填历史页。保留原始模组版本、构建摘要、运行环境和日期。未提供字段定义时停用导出。
- `.generated/` 是可删除的中间目录。包含有效目录、每版入口、跳转映射、按语言和版本拆分的搜索数据和 `report.json`。只编辑来源文件。

## 兼容性实测记录

[页面目录](catalog/pages.mjs)中用 `parent` 指定子菜单所属的分类。新服务端按 `compatibility.servers.<名称>` 登记，在两种语言的 `compatibility/servers/` 下分别写明服务端构建、加载器、测试日期和分项结果。混合服区分单装、双装和真实联机。预检阻塞的组合保留原因和预检日期。

客户端、Paper、Leaves 共用 [K16 快照](data/2.0.0/k16.mjs)。2.0.0 的数据来自 2026-12-30 最终报告 `final-546d554b` 的 73 个组合。日期取实际会话，未执行的组合不填日期和成品摘要。更新时按实际通过的客户端 JAR 核对 SHA-256，保留原包和修复包的区别。同步检查总览和分类页统计。站点构建不读取本地测试目录，也不发布会话、原始日志或节点信息。

## 聊天画面对照

模拟器以 Forge 1.20.1、GUI 缩放 2 的实测聊天帧为排版基准。854 × 480 的对照帧中，聊天行高 18 像素，最后一行底部距画面底边 80 像素，输入栏左右和底部各留 4 像素。图片与文字提示分别按 [定位规则](.vitepress/theme/simulator/tooltip.mjs) 避让。窄屏按可用宽度换行，网页选图、发送和重开聊天按钮留在画面外。

[白桦林背景](shared/media/birch-grove.webp)来自项目已有的 Minecraft 26.3 单人测试世界截图，920 × 540，无聊天文字、坐标和账号信息，保留准星和快捷栏。它只用于说明模组的游戏内效果。英文像素字由[原创字形脚本](scripts/chat-latin.py)生成，中文字采用随站点加载的 Unifont。浏览器的字形栅格化、界面缩放和触摸输入与游戏客户端可能有细微差异。

修改界面后运行 `npm test` 和 `npm run test:e2e`，核对 [聊天布局与交互](e2e/chat-screen.spec.mjs) 及 [悬浮框坐标](tests/tooltip.test.mjs)。使用游戏帧作对照时，保留未脱敏画面在本地测试目录。

## 成书模拟器

[成书场景](scenarios/index.mjs)的每页单独保存正文、可见文字和 `show_text` 提示。[书页](.vitepress/theme/simulator/BookView.vue)沿用 Forge 1.20.1 的界面缩放和 114 像素正文宽度，用 CSS 绘制书本。图片预览、确认和设置与聊天场景共用。编辑面板导出 Java 版 1.20.1 的文本组件 JSON。

## 准备一次发布

1. 核对仓库根目录的 [模组版本](../version.txt) 和 [核心库版本](../code_version.txt)。登记阅读版本、`base`、状态和固定代码标签或提交 `codeRef`。当前本地基线尚无发布标签，保留 `null`。技术文档链接应固定在对应提交。
2. 在 [releases](releases) 下为新版本分别写 `zh.md`、`en.md`。没有正文变化时只增加清单项和这两份说明，例如下面的维护分支演示。要沿用预览版基线，本版也必须为预览版。
3. 在 `changes` 里按 ID 列出差异。元数据覆盖可指定 `title`、`order`、`group`、`tags` 或 `path`。旧路径会自动跳转。用 `body: true` 新建中文修订，`en: '2.0.1'` 表示当前版本新写的译文对应 2.0.1 的中文正文。缺少新译文时显示待更新提示和原文链接。用 `remove: 'start.quick'` 下线页面并指定替代主题，后续只有 `restore: true` 能恢复。
4. 运行测试及两种构建。检查报告的 `releases`、`sources`、`impacted` 和 `unchanged`。默认和上次本地生成的指纹比较。要对比上次发布，先将其报告保存在生成目录之外，并将 `DOCS_PREVIOUS_REPORT` 指向它。修正共享正文会影响所有引用它的版本，只有特定版本需要的变化应单独建修订。
5. 确认安装、升级、警告和翻译，再调整公开状态及推荐版本。根目录 [Vercel 配置](../vercel.json)仅构建公开目录。其他静态主机可按 `.generated/redirects.json` 设置 302，开启目录索引并保留锚点。站点也生成兼容静态主机的跳转文件。发布时保留上次产物和清单，回滚时一起恢复。

```js
{ version: '2.0.2', base: '2.0.1', state: 'preview', codeRef: null }
```

## Local checks

Use Node.js 20+ and run `npm ci`, then `npm run dev` in this directory. Run `npm test`, `npm run build` and `npm run test:e2e` before publishing. Only `.vitepress/dist/` is public. The separate preview build includes a fictional 2.0.1 revision for testing inheritance, missing pages, independent GIF settings and pending translations. The browser tests cover chat and written book scenes, file privacy, search, redirects, touch controls and static HTML.
