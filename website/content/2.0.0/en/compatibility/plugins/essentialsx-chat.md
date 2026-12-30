**ChatImage 2.0.0 · Windows x64 · Retested 2026-12-30**

Without `essentials.chat.url`, the plugin replaces the dot before a file extension with a space. Check the sender's permissions against your server rules. This permission also permits ordinary links.

## Test results {#results}

| Paper | EssentialsX Chat | Sender | Result |
| --- | --- | --- | --- |
| 1.20.1 #196 | 2.20.1 | No URL permission | The fixed Forge 47.4.32 client recovered V2 attachment previews. Web links remained altered |
| 1.20.1 #196 | 2.20.1 | URL permission | Both previews worked. The first hover made one web request |
| 1.21.8 #60 | 2.21.2 | Both settings | Both references changed without permission and arrived intact with permission. Hovering in this setup remains untested |

[Reference recovery](doc:reference.links#attachments) applies only to specific local attachment formats.
