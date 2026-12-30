**ChatImage 2.0.0 · Windows x64 · 2026-12-29 to 2026-12-30**

Select your exact Minecraft version and loader in the [two-client test results](#results). Expand a passing row for the filename and SHA-256. You can also browse by [Paper](doc:compatibility.servers.paper) or [Leaves](doc:compatibility.servers.leaves) build.

| Loader | Passed | Blocked |
| --- | ---: | ---: |
| Fabric | 37 | 0 |
| Forge | 15 | 3 |
| NeoForge | 17 | 1 |

## What a pass covers {#scope}

Each combination used two separate graphical clients and a local dedicated server on loopback. Both players sent a PNG, a small GIF and a large chunked GIF. Checks covered channel handshakes, the first download on hover, cache integrity, in-game previews and continuous GIF playback. A separate world covered disconnecting during upload and on receipt of the storage acknowledgement, then checking drafts, reconnects and new transfers. Chat and command suggestions were checked for leaks of local paths and draft placeholders.

The 69 combinations completed 552 transfers. Of these combinations, 58 used the original builds, four used NeoForge hotfixes and seven used Forge workspace fixes. Check the hash before relying on an older file with the same name. Blocked rows have no game result.
