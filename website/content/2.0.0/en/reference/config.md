## Opening settings in game {#settings}

Press `End` in game to open ChatImage settings (if rebound, search for ChatImage in Controls; on Fabric with Mod Menu, you can also open it from the mod list).

The simulator above reproduces both levels of the in-game settings UI, and you can also press `End` or click **Settings** in any guide scene. Changes sync live with the JSON generator below and across scenes in this docs version—click **Back** or press `Esc` to verify them in chat. Nothing touches your Minecraft files, and refreshing resets the demo.

| What you want to change | In-game option | JSON key |
| --- | --- | --- |
| Show raw URLs instead of green labels | Turn off **Recognize Image Uri** | [`checkImageUri`](#checkImageUri) |
| Adjust preview size and border spacing | Open [Image size setting](doc:guide.preview) | [`limitWidth`](#limitWidth) / [`padding*`](#paddingLeft) |
| Speed up or slow down GIF / WebP | Adjust [Playback rate](doc:guide.gif) (higher is faster) | [`gifRate`](#gifRate) |
| Use dropped file names as labels | Enable [Use file names](doc:guide.paste#name) (extension stripped, visible to others) | [`autoUseFileName`](#autoUseFileName) |
| Skip confirmation for `nsfw=true` | Turn off **NSFW Warning** | [`nsfw`](#nsfw) (set to `true`) |

## Where to change file size limits {#file-limit}

The in-game **File limit (MiB)** slider runs from `1` to `16 MiB` (default `10 MiB`). In JSON, [`MaxFileSize`](#MaxFileSize) is measured in **KiB**—for example, `5 MiB` is `5120`.

| What you want to change | Where to change it | When it takes effect |
| --- | --- | --- |
| Downloading web images | Your client | Next new image request |
| Receiving V2 attachments | Your client | After reconnecting to renegotiate |
| Uploading in a single-player world | Your client | After leaving and reopening the world |
| Uploading on a multiplayer server | [Server config](doc:server.attachments#config) | After restarting the server |

Switching servers never overwrites your local client setting. When talking to an older V2 peer that doesn't negotiate upload and download limits separately, both directions use the smaller limit. You can [compare upload and receive limits in the simulator](doc:guide.local-images#limits).

## Editing the JSON file manually {#manual}

1. **Generate and back up**: Launch Minecraft once to generate the file, then back up `config/chatimageconfig.json` in your instance. Keep all other keys intact and preserve exact key casing.
2. **Save valid JSON**: Use UTF-8 encoding—for example `"gifRate": 1.0` and `"checkImageUri": true`. Don't put quotes around numbers or booleans, and omit trailing commas.
3. **Reload in game**: Run `/chatimage reload` to apply immediately (on Forge 1.16.5, restart the client). Check an older URL message and hover over a GIF to confirm.

> **Legacy `gifSpeed` migration**: If an older config only has `gifSpeed` (an integer from `0` to `20`), ChatImage converts it via `4 / (gifSpeed + 1)` (so `7` becomes `0.5×` half speed). When both keys exist, `gifRate` wins and `gifSpeed` is removed on the next save.

> **Parse errors and troubleshooting**: If JSON parsing fails, ChatImage keeps the last valid settings (or defaults on first startup). If a reload appears to succeed with no effect, search your client log for `ChatImage configuration not loaded` and verify the instance directory, value types, and allowed ranges.
