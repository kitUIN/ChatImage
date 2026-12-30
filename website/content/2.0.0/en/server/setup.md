## Does your server need ChatImage installed? {#side}

It depends on how players share pictures on your server:

| What players want to do | What's required |
| --- | --- |
| Share and view HTTP(S) web images | Each viewer needs the client mod and access to the image host. The server just needs to pass the original chat text through |
| Send local screenshots from their computer | The sender and the backend server both need V2 support so the server can store attachments |
| View someone else's local screenshot for the first time | The viewer also needs a V2 client mod connected to the same server holding that attachment |

Vanilla clients can't display previews, and a chat-forwarding plugin on its own won't provide V2 attachment storage.

## Choosing a server installation {#backend}

Stop your backend server and pick the matching option below. **Install only one ChatImage server implementation per backend:**

| Server type | File and folder | Config file |
| --- | --- | --- |
| Fabric, Forge, or NeoForge modded server | Put the [matching mod](doc:start.install) in `mods/` | `config/chatimageconfig.json` |
| Bukkit plugin server | Put `ChatImage-2.0.0+1.16.5+bukkit.jar` in `plugins/` | `plugins/ChatImage/chatimageconfig.json` |

The Bukkit plugin targets the 1.16.5 API, handles V2 attachments only, and leaves chat formatting untouched. Check the [plugin compatibility notes](doc:compatibility#plugins) before deploying.

On a hybrid server, the Bukkit plugin logs a warning and disables itself if it detects the ChatImage mod at startup. Use the mod configuration in that case. Before deploying, check the tested configurations for [CatServer](doc:compatibility.servers.catserver), [Arclight](doc:compatibility.servers.arclight) or [Mohist](doc:compatibility.servers.mohist).

## Verifying your server setup {#check}

1. Start the server and make sure the config file listed above is generated. If you change the [file size limit or cache folder](doc:server.attachments#config), restart the server to apply it. Have two players running V2 client mods join the same backend.
2. Send a [web image](doc:guide.network-images) first to confirm chat passes through cleanly. Then drop a small PNG and have the **second player** hover over it for the first time—the sender may already have a local copy cached.
3. If chat reports "This server does not support ChatImage V2. Images were not sent.", verify which backend the player is connected to and check [Proxy diagnostics](doc:server.proxy) if you run a proxy. Regular chat and web images keep working either way.

> **Worth noting in your server rules:** The server serves attachments to anyone on that server who holds the `ci://` reference. Let players know about [visibility, size limits, and retention](doc:server.attachments) ahead of time.

## A chat plugin changes image links {#chat-plugins}

After an upload succeeds, chat plugins still process the message containing the `ci://` reference. With regular player permissions, send a CICode with a direct web image URL, then upload a fresh small PNG. Have another player on the same backend compare the received text with the original and hover for the first time. If the whole message disappears, check the channel and moderation logs. If the text is intact but split across styles, check the viewer’s [text component compatibility setting](doc:developer.style#components).

First check what the receiving client can recover for display.

- **Local attachments** can still preview if `ci://` is followed by exactly 32 lowercase hexadecimal characters, one ASCII space and a supported lowercase extension. The client treats that space as a dot for display only. Supported extensions are `png`, `jpg`, `jpeg`, `jfif`, `gif`, `bmp`, `ico` and `webp`. Chat text, history and the V2 protocol stay unchanged. [Bare references](doc:reference.links#attachments) still require `checkImageUri`.
- **Web images** may have spaces in their paths, so the client never guesses which spaces to turn into dots in HTTP(S) URLs. If EssentialsX Chat changes a web link, review the sender’s permissions under your server rules.
- **Link buttons** such as SweetChat’s `[链接]` or TrChat’s `[网站]` require `experimentalTextComponentCompatibility`. The bracketed label’s `OPEN_URL` click target must be a complete HTTP(S) image URL, and its tooltip must display the same full URL. Standalone bare links also require `checkImageUri`. See the [component requirements](doc:developer.style#components).

The table shows what happened with the original plugin settings and how to preserve the text. Back up your configuration and test only the relevant change on a staging server. Keep other filters active, restart and repeat the test with the same player and fresh images.

| Tested setup | What the viewer receives | What to check |
| --- | --- | --- |
| Paper 1.20.1 with EssentialsX Chat 2.20.1, Paper 1.21.8 with 2.21.2 | `photo.png` becomes `photo png`. The extension in a `ci://` reference can change too | Check the **sender’s** `essentials.chat.url` permission. It permits ordinary links too, so grant it only to players or groups allowed to share URLs under your server rules |
| Leaves 1.21.8 with SweetChat 1.0.8 | A link label replaces the HTTP URL inside CICode. Attachment references stay intact | In `plugins/SweetChat/replacements.yml`, remove only the `https?` regex entry that substitutes a link label, including its replacement |
| Arclight 1.20.1 with TrChat 2.5.2 | The URL becomes a button, or the loopback IP becomes a separate copyable component | To preserve the original URL text, disable both `shareUrl` and `glowIP` under `Custom` in `plugins/TrChat/function.yml`. Disabling only the first still splits out the IP |

In the Paper 1.20.1 two-client test, the updated receiver previewed V2 attachments even when the sender lacked link permission. Web links still depend on permissions. The altered path contained `%20` and returned HTTP 404. After the sender received link permission, the original path returned 200.

On TrChat 2.5.2, the receiver previewed images both with the original link button and with only IP highlighting enabled. The test used a loopback IP. Test domain names separately. Both 1.21.8 checks covered received messages and attachment bytes only. In-game hover remains unverified in those environments.
