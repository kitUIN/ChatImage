Browse the 2.0.1 feature matrix by loader: [Fabric](doc:compatibility.clients.fabric), [Forge](doc:compatibility.clients.forge) or [NeoForge](doc:compatibility.clients.neoforge).

## 2.0.0 plugin-server archive {#archive}

**ChatImage 2.0.0 · Windows x64 · 2026-12-29 to 2026-12-30**

The table below shows two-client results on [Paper](doc:compatibility.servers.paper) and [Leaves](doc:compatibility.servers.leaves). Expand any passing row to check the tested JAR and SHA-256.

| Loader | Passed | Blocked |
| --- | ---: | ---: |
| Fabric | 37 | 0 |
| Forge | 15 | 3 |
| NeoForge | 17 | 1 |

## What a pass covers {#scope}

Passing combinations verified two-way PNG and GIF (including chunked GIF) transfers, on-hover downloads, cache integrity, in-game previews, continuous GIF playback and upload-disconnect recovery. Blocked combinations lacked eligible builds to run.
