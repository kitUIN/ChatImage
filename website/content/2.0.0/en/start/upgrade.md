Before moving from 1.x to 2.0.0, keep one key change in mind: **2.0.0 uses protocol V2 exclusively for local attachments.** An older 1.x server can still relay chat and pass old `ci://` text along, but it cannot upload or serve 2.0.0 attachments. If players share local screenshots, plan to update clients and the server together. If your server has to wait, updated clients can still send regular chat and [HTTP(S) images](doc:guide.network-images) without issue.

## Before you upgrade {#before}

- Jot down your current client, server, and proxy versions, and back up the old mod files along with `config/chatimageconfig.json`. If you have server-side originals you want to keep long term, copy them somewhere safe—attachments now follow [retention and cache limits](doc:server.attachments#retention).
- Pick matching 2.0.0 builds using the [installation guide](doc:start.install), and coordinate with the server owner and players so everyone switches over together.

## What happens to old settings {#settings}

- **Animation speed migrates automatically**: Leave `gifSpeed` as-is in your existing config. ChatImage preserves the same playback speed on load and rewrites it as `gifRate` the next time settings are saved (for example, old `3` becomes `1.00×` original speed and `7` becomes `0.50×` half speed). The new slider controls both GIF and animated WebP. See the exact formula in [Manual editing](doc:reference.config#manual).
- **Default labels stay the same**: [Use file names](doc:guide.paste#name) is off by default, so you'll keep seeing `[Image]` unless you opt in.
- **Upload and download limits are now separate**: Your client's `MaxFileSize` still caps downloads and single-player uploads, while multiplayer upload size is decided by the server. Before starting the server, review [upload and cache settings](doc:server.attachments#config) and make sure any proxy forwards the [V2 channels](doc:server.proxy#channels).

## Upgrading and verifying {#after}

1. Stop the server and quit Minecraft. Remove the old 1.x JARs, put the matching 2.0.0 files in place (never leave both generations in the same instance), then restart and glance over your [configuration](doc:reference.config).
2. Test a web image first, then drop a small PNG into chat and have another player hover over it to verify a fresh download.
3. If web images work but local uploads fail, check [Proxy diagnostics](doc:server.proxy). Any expired attachments will need to be re-uploaded, and incoming legacy `file:///` links will never read files off a viewer's disk.

If you ever need to roll back, restore the backed-up mod JARs and config files together, reconnect, and retest. Temporary draft placeholders from an earlier connection won't carry over—just re-select your images.
