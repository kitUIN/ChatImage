## Two-client tests {#choose}

On December 29–30, 2026, ChatImage 2.0.0 passed **all 69 two-client combinations run on Windows x64**. Four more combinations were blocked before launch. Select a server to see the test dates, loaders and results by Minecraft version.

| Server | Fabric passes | Forge passes | NeoForge passes | Blocked |
| --- | ---: | ---: | ---: | ---: |
| [Paper](doc:compatibility.servers.paper) | 23 | 9 | 10 | 3 |
| [Leaves](doc:compatibility.servers.leaves) | 14 | 6 | 7 | 1 |

Filter the [client test table](doc:compatibility.clients#results) by game version and loader. For hybrid servers, see [CatServer](doc:compatibility.servers.catserver), [Arclight](doc:compatibility.servers.arclight) or [Mohist](doc:compatibility.servers.mohist). Chat mods and plugins have separate test records.

The [build and baseline lookup](#matrix) retains earlier package and feature checks. Identically named files can have different SHA-256 hashes. Each result applies only to the tested build. See [installation](doc:start.install#download) for downloads.

## OS differences and test scope {#limits}

- **Operating systems**: On macOS, [drag and drop files](doc:guide.paste#drop) instead of pasting from the clipboard. Windows and Linux clipboard pasting relies on AWT. Regardless of OS, web images and local attachments follow the same [server requirements](doc:server.setup).
- **Mods, plugins, and third-party tools**: The build table covers Fabric, Forge, and NeoForge [mods](#mods). Bukkit server owners can check [Plugins](#plugins) and follow the [server setup guide](doc:server.setup#check). The [third-party integrations](#third-party) list is for reference only.

## Troubleshooting chat mods and plugins {#chat-addons}

For altered image links, check the [EssentialsX Chat, SweetChat and TrChat settings](doc:server.setup#chat-plugins). If you develop a chat bridge, use the [integration checklist](doc:developer.integration#check).

For startup failures, keep Minecraft, the loader and Java versions fixed in an isolated instance. Test ChatImage alone, the other mod alone, then both together. Include each mod’s required dependencies. These observations apply to specific combinations tested with ChatImage 2.0.0.

| Setup | What to check |
| --- | --- |
| Fabric 1.19 with Chat Patches 1.19-1.5.1 | If `wmch` reports missing Cloth Config classes, the single-player test passed with Cloth Config 8.3.164 installed |
| Fabric 1.20.5, 1.21 and 1.21.2 with Chat Patches | Match YACL to Minecraft and Fabric API. The single-player checks passed with `3.4.2+1.20.5-fabric`, `3.6.2+1.21-fabric` and `3.6.2+1.21.2-fabric`, respectively |
| Fabric 1.21.2 with Styled Chat 2.6.1+1.21 | The `TameableEntityMixin` injection failed with Styled Chat alone. The [2.7.0+1.21.2 retest](doc:compatibility.mods.styled-chat) passed |

### Chat history and avatars {#history}

In an offline Fabric 1.20.1 test with Chat Patches 8.0.1 and Chat Heads 0.15.9, old messages lost avatars on restart even after removing ChatImage from the receiving client. New avatars and historical image previews worked with ChatImage installed.

On Fabric 1.20.6, Chat Patches 206.6.7-secure reported a history save error when leaving the world before closing the game. Closing the game normally from inside the world saved the messages.

### Server status and shutdown warnings {#server-checks}

- On Minecraft 1.20.2 with Forge 48.1.0, the server status lacked `preventsChatReports` with No Chat Reports 2.3.1 alone and alongside ChatImage. In both cases the receiver got ordinary chat and CICode as system messages with the full text intact. With ChatImage alone the receiver got player chat. The test used offline players and did not cover online signatures or reporting.
- Arclight 1.21.1 can retain a channel name in the global list after unregistration. Check the plugin’s actual registrations and listeners. An independent test plugin also left a name behind.
- On Arclight 1.20.1 with TrChat 2.5.2 and PlaceholderAPI 2.12.3, thread shutdown warnings persisted after removing ChatImage. Include [redacted logs and isolated test results](doc:faq#report) when reporting an issue.
