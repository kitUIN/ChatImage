> **Breaking change:** ChatImage 2.0.0 uses protocol V2 exclusively for local attachments. When upgrading from 1.x, senders, servers and viewers should update together. If your server cannot upgrade right away, regular chat and HTTP(S) image links continue to work as usual. See [Upgrading from 1.x](doc:start.upgrade).

**Sharing and previews**

- **Draft first, upload on Enter**: [Dropping or pasting](doc:guide.local-images) a local image inserts a placeholder first and only uploads once you press Enter, sending the message after every attachment is ready. If an upload fails or you cancel with `Esc`, your draft stays intact. On macOS, drag and drop files directly.
- **Optional file-name labels**: Turn on [Use file names](doc:guide.paste#name) to automatically display `beach.sunset.png` as `[beach.sunset]` (editable before sending). Since other players can see the name, it is off by default.
- **WebP support and playback rate**: Previews now support both still and animated WebP. GIFs and animated WebP share the [Playback rate](doc:guide.gif) slider (`1.00×` original speed by default), and legacy `gifSpeed` settings automatically convert to `gifRate`.
- **Cleaner recognition and caching**: Images are recognized before chat wraps lines, and toggling [link detection](doc:reference.links) or CQCode updates existing history right away. Hover previews load on demand from the [session cache](doc:reference.cache), and temporary failures can be [retried](doc:guide.retry) directly from chat.

**Servers and attachments**

- **Modded and Bukkit support**: Both modded servers and [Bukkit backends](doc:server.setup) can serve V2 attachments, and hybrid servers only need one of them. If you run a proxy, make sure [both plugin messaging channels](doc:server.proxy#channels) are forwarded.
- **Separate upload and receive limits**: In multiplayer, the server controls the upload limit while each client sets its own download limit. Both default to 10 MiB via `MaxFileSize`, up to V2's 16 MiB cap. See [Attachment limits](doc:server.attachments#size).
- **Configurable storage and persistence**: Server owners can configure the [attachment folder and file cap](doc:server.attachments#config). Attachments remain viewable after the sender disconnects or the server restarts until they expire or get evicted. Keep in mind that **anyone on the same server with a `ci://` reference can download the original image**, even if it was forwarded from a private message.

Before downloading, check the [compatibility matrix](doc:compatibility) for your Minecraft version and loader.
