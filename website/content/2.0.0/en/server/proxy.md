## Works on direct connect, fails through a proxy {#channels}

When troubleshooting a proxy, compare direct and proxied connections in a test setup using the same backend, clients, and a small PNG. Remember that working web previews only prove the client can reach the image host—they don't test the V2 channel.

1. **Check plugin messaging channels**: Make sure the proxy passes Play-phase channel registrations and custom payloads intact—`chatimage:v2_c2s` upstream and `chatimage:v2_s2c` downstream. Bukkit backends only respond once they see the player listening on the downstream channel. V2 rides over the regular Minecraft connection, so no extra file-transfer port is needed.
2. **Backend switches need a fresh handshake**: Confirm the destination backend also supports V2. If uploads break only after switching servers, disconnect completely, reconnect, and pick the file again. Clients run one [handshake](doc:developer.protocol#handshake) per Play connection, and forwarding chat across backends doesn't copy stored attachments.
3. **Isolate where it breaks**: Check three stages separately—whether the sender's upload finishes, whether the second client receives the chat line, and whether the first hover downloads the image. If uploads succeed but chat disappears, look at chat filters; if only the download fails, check the viewer's [receive limit](doc:server.attachments#size) first.

## Direct connections fail too {#storage}

Match the in-game message to what to check next:

- **"This server does not support ChatImage V2. Images were not sent."**: Verify [which server implementation and config file](doc:server.setup#backend) are actually active. An invalid config disables V2 attachments—fix it, restart the backend, and reconnect.
- **"Cannot save the image. Check available space."**: Check free disk space and folder write permissions on the affected side, then retry with a tiny PNG.
- **"Image transfer busy. Try again later."**: Let active transfers wrap up, try sending a single image, and check your [server limits](doc:server.attachments#size).
- **"Image verification failed. Try again."**: Test with a fresh small PNG to rule out a broken file. If you suspect compression negotiation, launch either test peer with `-Dchatimage.raw=true`, reconnect, and compare.

Still stuck? Follow the [issue report checklist](doc:faq#report) and note the exact step where direct and proxied behavior first diverge.
