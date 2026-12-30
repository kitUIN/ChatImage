**ChatImage 2.0.0 · Windows x64 · 2026-12-29 to 2026-12-30**

A restart check verifies that the Bukkit plugin disables itself when installed alongside the mod and that the server reopens the same world. Transfers require two graphical clients and are recorded separately.

## Test results {#results}

| Minecraft | Arclight build | Loader | Test date | Result |
| --- | --- | --- | --- | --- |
| 1.16.5 | 1.16/1.0.25 | Forge 36.2.39 | 2026-12-29 | Plugin disabled itself. Dual install partially verified |
| 1.18.1 | 1.18/1.0.1 | Forge 39.1.2 | 2026-12-30 | Restart passed with the packaging fix |
| 1.18.2 | 1.18/1.0.12 | Forge 40.2.14 | 2026-12-30 | Restart passed |
| 1.19.2 | Horn/1.0.5 | Forge 43.3.8 | 2026-12-30 | Restart passed |
| 1.19.3 | GreatHorn/1.0.3 | Forge 44.1.23 | 2026-12-30 | Restart passed |
| 1.19.4 | Executions/1.0.8 | Forge 45.2.6 | 2026-12-30 | Restart passed |
| 1.20.1 | Trials/1.0.6 | Forge 47.3.22 | 2026-12-29 to 12-30 | Restart and transfers passed |
| 1.20.2 | Net/1.0.3 | Forge 48.1.0 | 2026-12-30 | Restart passed |
| 1.20.4 | Whisper/1.0.4 | Fabric 0.15.11 and NeoForge 20.4.237 | 2026-12-29 | Plugin disabled itself on both loaders. Dual install partially verified |
| 1.21.1 | FeudalKings/1.0.1 | Fabric 0.16.14 and NeoForge 21.1.192 | 2026-12-29 | Transfers passed on both loaders |

### Deployment notes {#notes}

On 1.21.1 a name may remain in the global channel list after shutdown. Check the plugin's own registrations and listeners. See the [TrChat tests](doc:compatibility.plugins.trchat) for buttons and rewritten links on 1.20.1. The 26.1.2 Dipper 1.1.0-SNAPSHOT build was blocked by the stable-release preflight.
