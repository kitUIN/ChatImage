## Handshake and negotiation {#handshake}

ChatImage 2.0.0 uses attachment protocol V2 from ChatImageCode 2.0.0 strictly for local attachments—HTTP(S) images are still fetched directly by each viewer. Loader channel registration versions, mod versions, and protocol versions are managed independently.

- Once the Play connection can send on `chatimage:v2_c2s`, the client sends one `HELLO`, and the server replies with `WELCOME` on `chatimage:v2_s2c`. Every connection negotiates capabilities, file/chunk size limits, and the send window independently.
- When both sides negotiate `DIRECTIONAL_LIMITS` (`0x10`), `HELLO.maxFile` carries the client's receive limit and `WELCOME.maxFile` carries the server's upload limit. Wire values are in bytes while [config files](doc:server.attachments#config) use KiB, capped at 16 MiB in each direction. Without that flag, both directions fall back to the smaller limit.
- If the channel is missing or the handshake fails, drafts stay unsent. V2 never probes legacy channels or falls back to V1, and switching backends requires a fresh handshake.

## Upload, commit, and download flow {#transfer}

1. **Upload**: The sender validates the whole draft, snapshots the selected files, and sends `PUT` with length, extension, and digest. After `ACCEPT`, it streams `DATA` frames within the negotiated window and tracks progress via `ACK`.
2. **Commit**: On `FIN`, the server verifies length, digest, and image headers, writes the original to storage, and replies `STORED` with a fresh reference. The sender checks length, extension, and digest; once every attachment in the message is ready, it replaces placeholders in order and submits the chat line once on the main game thread. Any failure or cancellation leaves the draft intact.
3. **Download**: Only after a viewer hovers, passes confirmation (if needed), and misses local cache does the client send `GET`. The server responds with `META`; once the client accepts `META`, it receives and verifies the chunks, commits the local cache entry, and replies `RECEIVED`.

Committed references use the format `ci://<32 lowercase hex chars>.<ext>`. That ID identifies a stored attachment independently of transfer IDs or content hashes. See [Access and retention](doc:server.attachments#access).

## Frame encoding and debug flags {#encoding}

Each custom payload carries a single frame up to 30,000 bytes total, including an 18-byte header. Bukkit sends and receives complete frames directly; on Forge SimpleChannel, the discriminator shares the first byte (`0x02`), so don't prepend an extra length or version byte.

Defaults are 24 KiB chunks and an 8-chunk window. `RAW` is always required; when both peers support compression, Zstd is preferred over Gzip. Chunks under 1 KiB or chunks that don't compress well go over the wire uncompressed (the mod does not bundle a native Zstd library).

Two JVM flags are handy for debugging:
- `-Dchatimage.raw=true` on either peer disables attachment compression;
- `-Dchatimage.reuse=true` on both peers allows reusing previously committed content within the same sending connection (on a hit, the server can answer `PUT` straight with `STORED`, still minting a fresh reference). Cross-connection resume is not enabled in 2.0.0.
