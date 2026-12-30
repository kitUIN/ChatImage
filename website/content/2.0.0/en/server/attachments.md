## File size and chat length limits {#size}

- **Separate upload and download caps**: In multiplayer, your upload size limit comes from the server's `MaxFileSize` (default **10 MiB**). Switching servers renegotiates this limit without touching your local client setting, which continues to control downloads and single-player uploads. With older V2 peers that don't negotiate directional limits separately, both directions fall back to the smaller limit.
- **How they interact**: If a server allows 10 MiB uploads while your client is set to 5 MiB, you can still upload an 8 MiB picture, though your own 5 MiB receive limit will block you from previewing it. If the server is set to 5 MiB, exactly 5 MiB passes and a single extra byte is rejected. V2 enforces a hard cap of 16 MiB per file.
- **Applying changes**: After raising your client's [file limit](doc:reference.config#MaxFileSize), reconnect to negotiate the new receive limit. In single-player, save settings and reopen your world so the integrated server picks up the new upload limit.
- **256-character chat limit**: Once placeholders are replaced by final `ci://` references (or commands expand into CICode), the full chat message still has to fit within 256 characters. Send fewer images per message or split across multiple lines if needed.
- **All-or-nothing delivery**: The server verifies each file's size and checksum before sending back `STORED`, and the client only submits the chat line once every attachment is ready. Keep in mind `STORED` only confirms the file was saved—other chat plugins can still filter or block the message itself.

## Server configuration {#config}

Modded servers read `config/chatimageconfig.json`, while the Bukkit plugin reads `plugins/ChatImage/chatimageconfig.json` (on hybrid servers, check [which one is active](doc:server.setup#backend)). If the file doesn't exist at startup, the server creates it with these defaults. Restart the server after editing—`/chatimage reload` only reloads client settings.

```json
{
  "MaxFileSize": 10240,
  "serverCache": {
    "directory": "ChatImageCache/server",
    "maxFiles": 1000
  }
}
```

| Field | What it controls |
| --- | --- |
| `MaxFileSize` | Maximum upload size per file in KiB (positive integer, e.g. `5120` for 5 MiB) |
| `serverCache.directory` | Writable folder for stored attachments—absolute path or relative to the server's working directory |
| `serverCache.maxFiles` | Maximum number of committed attachment files (`1`–`32768`). Each reference counts as one slot, even if two uploads contain the same image |

If the JSON is malformed or any value is out of range, the server disables attachment transfers. Fix the syntax, directory path, or ranges and restart.

> Changing `serverCache.directory` does not move existing attachments automatically. To keep older references working, stop the server and move both the image files and the `.chatimage` index folder together while preserving file names and timestamps.

## Who can view an attachment {#access}

**Any player on the same server who obtains a `ci://` reference can download that image.** Private messages restrict who receives the chat line initially, not who can forward the reference afterward—and `nsfw=true` only adds a client-side warning, not access control. Always redact full `ci://` references before posting logs or bug reports.

External tools running alongside the server can [read originals directly from disk by reference](doc:developer.integration#cache). Only verified files are published—under the default config, `ci://8c7db0745f2b44278de8bb35c5563862.png` lives at `ChatImageCache/server/8c7db0745f2b44278de8bb35c5563862.png`. ChatImage does not expose a separate HTTP server or retrieval API.

## How long attachments are kept {#retention}

The server keeps attachments for up to **24 hours** after upload. Viewing an attachment doesn't extend its lifetime. Players can download the original using a valid `ci://` reference even after the sender disconnects.

On restart, the server restores unexpired references from the `.chatimage` index in the cache directory. If you move only the images and leave the index behind, the server can't match old references to those files. Follow the [server configuration instructions](doc:server.attachments#config) to move both together.

Storage budgets are 128 MiB for in-flight temporary uploads and 512 MiB for committed files. When file count or disk space runs low, the server evicts the least recently accessed attachments first (unrelated files in the folder aren't counted). Keep your own copy of any image you want to preserve permanently.

Ask a player [without a cached copy](doc:reference.cache#session) to open both the old image and a freshly uploaded small PNG. If only the old image shows “Image expired or unavailable,” check whether it expired, the server removed it, or the index was lost during a move. If the new image also fails, see [Proxy diagnostics](doc:server.proxy).
