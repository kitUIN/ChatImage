## Why can I still see an old image when someone else can't? {#session}

**As long as the attachment is still available, anyone on the same server with its `ci://` reference can download it.** This includes players who just joined and have never seen the image. Hover over the image name and ChatImage will fetch the original from the server if there's no local copy. The sender can be offline.

If you've seen the image before, ChatImage reuses the loaded texture or restores the original from memory or disk. Even after the [attachment expires or the server removes it](doc:server.attachments#retention), you can still see your cached copy. Players without a copy will see “Image expired or unavailable.” Someone with the original will need to [upload it again](doc:guide.local-images) and send a new message.

Disconnecting clears the session cache and viewing approvals. When you hover over an old image after reconnecting, ChatImage requests the attachment from the server again. Web images reload from their original URLs.

## Why a small file can still say it's too large {#decode}

Even when a compressed file fits comfortably under your [receive limit](doc:reference.config#file-limit), ChatImage also caps decoded image dimensions and animation frame counts so a tiny file can't expand into gigabytes of memory:

- Both width and height must be at most 16,384 pixels, with width × height at most 16,777,216 pixels.
- GIFs and animated WebP can have at most 256 frames, with canvas width × height × frame count at most 33,554,432 pixels.

For example, a `1024 × 1024` animation fits up to 32 frames—frame 33 crosses the total pixel cap. Resize the source image or trim frames; shrinking the chat tooltip or slowing playback won't lower the decoded pixel count.

## Tuning cache budgets {#budgets}

| What you're noticing | Setting to adjust first |
| --- | --- |
| High texture/VRAM usage after viewing large images | `maxTextureMemoryMB` (default 128 MiB). Note that a texture stays in memory if it's the last remaining copy, so usage can briefly exceed the budget |
| Encoded originals taking up RAM | `maxMemoryMB` (default 64 MiB), which caches compressed image bytes in memory |
| Tight disk space | `maxDiskCacheMB` (default 1024 MiB), or set `diskCacheEnabled=false` to skip disk caching |

Shrinking preview dimensions only changes how big the tooltip draws on screen. If multi-frame animations cause lag, reducing the source resolution or frame count helps most. After changing cache budgets, reconnect and compare with the same images—see [Manual editing](doc:reference.config#manual).
