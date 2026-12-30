下载之前，先在启动器里确认一下你要装的 **Minecraft Java 版完整版本号** 和 **加载器**。选文件时这两项要同时对得上（比如 Forge 1.20.1 就要找同时标着 Forge 和 1.20.1 的包），不能只看 ChatImage 的版本号。

## 下载与安装 {#download}

1. 先去[兼容性查询](doc:compatibility)查一下你的版本组合，再到 [Modrinth](https://modrinth.com/mod/chatimage/versions) 或 [CurseForge](https://www.curseforge.com/minecraft/mc-mods/chatimage/files) 按同样的游戏版本和加载器筛选。
2. 点开文件详情确认一下游戏版本、加载器和依赖说明。如果某些构建目标暂时还没有公开下载包，可以先换一个有正式发布的版本组合。
3. 退出游戏，把下载好的 JAR 放进该实例的 `mods/` 目录，注意只保留一份对应版本的 ChatImage（例如 Forge 1.20.1 放 `ChatImage-2.0.0+1.20.1+forge.jar`）。如果是从 1.x 升级，建议先看一眼[升级说明](doc:start.upgrade)。

## 加载器与运行环境 {#dependencies}

- **Fabric**：所需的 Fabric API 模块已经打包在模组里了；如果想从模组列表进设置，可以顺便装个 Mod Menu。另外 1.19 到 1.19.4 每个小版本都有独立的 Fabric 文件，别下错小版本。
- **Forge 与 NeoForge**：两者的文件不通用。Forge 构建最高对应 Minecraft 1.20.3，更新的版本请选 Fabric 或 NeoForge。
- **Minecraft 26.x**：Fabric 和 NeoForge 构建都需要 Java 25；使用 Fabric 时还需要 Fabric Loader 0.20.1 及以上。
- **核心库**：正常下载的模组文件已经自带核心库，一般不用单独装，更新时留意一下发布页的依赖说明即可。

## 客户端和服务端分别怎么装 {#side}

想在聊天里看图，**每个玩家的客户端都要装 ChatImage**。网络图片是由看图的客户端直接向图站拉取的，所以只发网络图时服务端可以不装；但如果你想把电脑里的本地图片发给队友，玩家所连的后端服务器也得[装上支持 V2 的服务端](doc:server.setup)。

服主按自己的服务端类型二选一即可：模组服把对应版本的模组放进 `mods/`，Bukkit 系插件服把 `ChatImage-2.0.0+1.16.5+bukkit.jar` 放进 `plugins/`，混合端只装其中一份就行。Bukkit 插件只负责服务端转发附件，玩家客户端依然按自己的加载器来选模组。

装好进游戏后，按默认快捷键 `End` 打开设置界面，然后就可以去[快速开始](doc:start.quick)发第一张图了。如果按 `End` 没反应，进游戏的按键设置搜一下 ChatImage，看看是不是改过键或者撞键了。
