**ChatImage 2.0.0 · Forge hybrid server · Windows x64**

Both CatServer builds passed startup and restart checks with the plugin alone and with the mod alone. **Two-client image transfers remain untested.** [Install one server implementation](doc:server.setup#backend).

## Versions tested {#versions}

| Minecraft | CatServer build | Forge | Test date |
| --- | --- | --- | --- |
| 1.16.5 | 23.05.26-1 · `1d8d6313` | 36.2.39 | 2026-12-29 |
| 1.18.2 | 23.05.26 · `6c3f5965` | 40.2.4 | 2026-12-29 |

## Test results {#results}

| Check | 1.16.5 | 1.18.2 | Observed behavior |
| --- | --- | --- | --- |
| Bukkit plugin alone | **Passed** | **Passed** | Each startup registered one set of V2 channels. Shutdown removed them |
| Forge mod alone | **Passed** | **Passed** | Server status and player list matched. The world marker survived restart |
| Both installed | Partial | Partial | The mod loaded. The plugin warned and disabled itself without registering V2 channels |
| Two-client transfer and reconnect | Untested | Untested | Receiver previews and recovery still need a game test |

Both single installations exited cleanly and released their ports. The dual installation still needs a live check that only the mod responds to attachment requests. The 2026-12-30 retest stopped at preflight because the dual-install driver was unavailable. The results above are from the earlier runs.
