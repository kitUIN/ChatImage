## Test overview {#choose}

- **ChatImage 2.0.1** passed **all 1,017 scenarios** on Windows x64, including 24 on [prerelease or experimental servers](doc:compatibility.reports.v201#plugin-builds). See [2.0.1 test results](doc:compatibility.reports.v201) or browse the [Fabric](doc:compatibility.clients.fabric), [Forge](doc:compatibility.clients.forge) and [NeoForge](doc:compatibility.clients.neoforge) matrices.
- **ChatImage 2.0.0** (Windows x64): **69 two-client plugin-server combinations passed**, with 4 blocked.

| Server (2.0.0) | Fabric | Forge | NeoForge | Blocked |
| --- | ---: | ---: | ---: | ---: |
| [Paper](doc:compatibility.servers.paper) | 23 | 9 | 10 | 3 |
| [Leaves](doc:compatibility.servers.leaves) | 14 | 6 | 7 | 1 |

For hybrid servers, check [CatServer](doc:compatibility.servers.catserver), [Arclight](doc:compatibility.servers.arclight) or [Mohist](doc:compatibility.servers.mohist). The [build and baseline lookup](#matrix) below retains 2.0.0 package declarations and baseline records; see [installation](doc:start.install#download) for downloads.

## OS differences and scope {#limits}

- **Operating systems**: On macOS, [drag and drop files](doc:guide.paste#drop) instead of pasting from the clipboard. Windows and Linux clipboard pasting relies on AWT. Web images and local attachments follow the same [server requirements](doc:server.setup) on every OS.
- **Mods, plugins, and third-party tools**: Browse [Mods](#mods), [Plugins](#plugins) and [Third-party integrations](#third-party) below. Bukkit server owners can also check the [server setup guide](doc:server.setup#check).

## Notes for chat mods and plugins {#chat-addons}

For altered image links, check the [EssentialsX Chat, SweetChat and TrChat settings](doc:server.setup#chat-plugins). For custom chat bridges, follow the [integration checklist](doc:developer.integration#check).

For startup conflicts, verify matching Minecraft, loader, Java and required dependency versions. Known 2.0.0 combinations:

| Setup | Compatibility note |
| --- | --- |
| Fabric 1.19 + Chat Patches 1.19-1.5.1 | Install Cloth Config `8.3.164` if `wmch` reports missing Cloth Config classes |
| Fabric 1.20.5 / 1.21 / 1.21.2 + Chat Patches | Match YACL to Minecraft and Fabric API: `3.4.2+1.20.5-fabric`, `3.6.2+1.21-fabric`, `3.6.2+1.21.2-fabric` |
| Fabric 1.21.2 + Styled Chat | 2.6.1+1.21 fails injection; use [2.7.0+1.21.2](doc:compatibility.mods.styled-chat) |

### Chat history and avatars {#history}

- On Fabric 1.20.1 with Chat Patches 8.0.1 and Chat Heads 0.15.9, new avatars and historical image previews work; old messages lose avatars after restart even without ChatImage.
- On Fabric 1.20.6 with Chat Patches 206.6.7-secure, exiting to the title screen before quitting can trigger a save error; closing the game directly from inside the world saves normally.

### Server status and shutdown warnings {#server-checks}

- On Forge 1.20.2 with No Chat Reports 2.3.1, chat and CICode messages arrive intact as system messages, while the status response lacks `preventsChatReports` (same with NCR alone).
- Arclight 1.21.1 may retain a channel name after unregistration; on Arclight 1.20.1, thread shutdown warnings from TrChat 2.5.2 and PlaceholderAPI 2.12.3 occur without ChatImage. Include [redacted logs](doc:faq#report) when reporting issues.
