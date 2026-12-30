**ChatImage 2.0.0 · TrChat 2.5.2 · PlaceholderAPI 2.12.3 · Retested 2026-12-30**

Tests used [Arclight](doc:compatibility.servers.arclight) Trials 1.0.6, Minecraft 1.20.1 and Forge 47.3.22. Both ChatImage implementations were installed. The Bukkit plugin detected the mod and disabled itself.

## Two-client results {#results}

| Rules | Chat rendering | Fixed client |
| --- | --- | --- |
| `shareUrl` off, `glowIP` on | IP in its own segment | Passed. The complete image URL was recognized and previewed |
| Both rules enabled | Website button | Passed. The button remained clickable with a preview beside it |

In both configurations, blocked messages never reached the receiver or triggered downloads. The next allowed message arrived once. The tests used loopback IPs. Domain names and player name expansions were outside scope. See [experimental component recognition](doc:server.setup#chat-plugins).
