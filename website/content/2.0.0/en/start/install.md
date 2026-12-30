Before downloading, check your launcher for your instance's **exact Minecraft Java Edition version** and **mod loader**. Both need to match the file you pick—for example, Forge on 1.20.1 requires a build labeled for both Forge and 1.20.1, not just the right ChatImage version.

## Download and install {#download}

1. Look up your setup in the [compatibility matrix](doc:compatibility), then filter by the same Minecraft version and loader on [Modrinth](https://modrinth.com/mod/chatimage/versions) or [CurseForge](https://www.curseforge.com/minecraft/mc-mods/chatimage/files).
2. Read the file notes for supported game versions, loader, and dependencies. Some build targets may not have a public release yet; if yours doesn't, pick a version combination that has a published build.
3. Close Minecraft and drop the matching JAR into that instance's `mods/` folder—keep only one ChatImage JAR per instance (for instance, `ChatImage-2.0.0+1.20.1+forge.jar` for Forge 1.20.1). Upgrading from 1.x? Take a quick look at [Upgrading from 1.x](doc:start.upgrade) first.

## Loaders and requirements {#dependencies}

- **Fabric**: Required Fabric API modules are already bundled in the mod. Mod Menu is optional if you'd like a settings button in the mod list. Note that 1.19 through 1.19.4 each have separate Fabric builds, so match the exact patch version.
- **Forge and NeoForge**: Each uses its own JAR. Forge builds target Minecraft versions up to 1.20.3. For newer versions, use Fabric or NeoForge.
- **Minecraft 26.x**: Both Fabric and NeoForge builds require Java 25, and Fabric also requires Fabric Loader 0.20.1 or newer.
- **Core library**: Official builds already include the core library. Just glance at the release notes when upgrading in case extra dependencies are mentioned.

## Client vs. server installation {#side}

Every player who wants to see images in chat needs the **client mod**. For web images, each client fetches the picture directly from the host, so the server doesn't need ChatImage. However, to share local files from your computer in multiplayer, the backend server players connect to also needs [V2 attachment support](doc:server.setup).

Server owners should install **one** server implementation per backend: drop the matching mod into `mods/` on a modded server, or put `ChatImage-2.0.0+1.16.5+bukkit.jar` into `plugins/` on a Bukkit backend (pick just one on hybrid servers). The Bukkit plugin only handles server-side attachments, so players still install the client mod for their own loader.

Once you're in game, press `End` (the default hotkey) to open settings, then head to [Quick start](doc:start.quick) to send your first image. If `End` doesn't open anything, search for ChatImage in Controls to check for a rebound or conflicting key.
