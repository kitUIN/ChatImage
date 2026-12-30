**ChatImage 2.0.0 · Windows x64 · 2026-12-29 to 2026-12-30**

Check the mod version and the specific feature tested. Dependencies can differ between Minecraft patch releases.

## Client combinations {#client}

| Mod versions | Minecraft / loader | Test date | Result |
| --- | --- | --- | --- |
| Chat Patches 8.0.1 and Chat Heads 0.15.9 | 1.20.1 / Fabric 0.20.1 | 2026-12-29 | Message merging, search and history previews passed. Old avatars disappeared after restart even without ChatImage |
| Embeddium 0.3.31 and Oculus 1.8.0 | 1.20.1 / Forge 47.4.32 | 2026-12-29 | Transfers and reconnects passed with Embeddium alone and with Oculus both without shaders and with NeutralV41 |
| Iris 1.9.7 and Sodium 0.7.3 | 1.21.10 / Fabric 0.20.1 | 2026-12-29 | Both loaded and single-player previews passed. Shaders were off |
| Chat Patches 8.0.1 and YACL 3.9.12 | 26.1.2, 26.2, 26.3, 26.4 and 26.4.1 / Fabric 0.20.1 | 2026-12-30 | Single-player image and GIF previews passed on all five versions. History coverage was limited |

## Dedicated server combinations {#server}

Of 44 combinations tested on 2026-12-30, 42 passed after retesting and two were partially verified. Select a mod for the version list.

| Mod | Passed | Partial | Scope |
| --- | ---: | ---: | --- |
| [Styled Chat](doc:compatibility.mods.styled-chat) | 26 | 0 | Loading, restart and reload response |
| [No Chat Reports](doc:compatibility.mods.no-chat-reports) | 14 | 2 | Loading and server status field |
| [Fuji](doc:compatibility.mods.fuji) | 2 | 0 | Activation of `chat.style` |

See [dependency and history troubleshooting](doc:compatibility#chat-addons) for startup and save issues.
