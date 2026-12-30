<div align="right">
🌍English / <a href="README.md">中文</a>
</div>

<p align="center">
  <img src="https://github.com/kitUIN/ChatImage/assets/68675068/97d44fa0-ce85-4f6e-9ea9-91bbf7240fea" width="350" height="220" alt="ChatImage">
</p>
<div align="center">

# ChatImage

✨ Share and preview images in Minecraft chat ✨

</div>
<p align="center">
  <a>
    <img src="https://img.shields.io/badge/license-MIT-green" alt="license">
  </a>
  <a>
    <img src="https://img.shields.io/badge/Forge-395879" alt="Forge">
  </a>
  <a>
    <img src="https://img.shields.io/badge/Fabric-527551" alt="Fabric">
  </a>
  <a>
    <img src="https://img.shields.io/badge/NeoForge-cc6938" alt="NeoForge">
  </a>
  <a>
    <img src="https://img.shields.io/github/v/release/kitUIN/ChatImage" alt="release">
  </a>
</p>
<p align="center">
  <a href="https://chatimage.kituin.fun/en/">📖Docs</a>
  ·
  <a href="https://github.com/kitUIN/ChatImage/issues/new">🐛Submit Suggestion/Bug</a>
  ·
  <a href="https://www.curseforge.com/minecraft/mc-mods/chatimage">⬇️CurseForge</a>
  ·
  <a href="https://modrinth.com/mod/chatimage">⬇️Modrinth</a>
</p>

> [!WARNING]
> Forge builds target Minecraft versions up to 1.20.3. For newer versions, use Fabric or NeoForge.

## Quick start

[2.0.0 release notes](https://chatimage.kituin.fun/en/2.0.0/releases/) · [Upgrading from 1.x](https://chatimage.kituin.fun/en/2.0.0/start/upgrade/)

With ChatImage installed on your client, paste this line into chat and hit Enter. Press `T` to reopen chat and hover over the green `[Cabin]` label to preview the image:

```text
[[CICode,url=https://blog.kituin.fun/img/bg.png,name=Cabin]]
```

- **Formats**: Supports common still images along with GIFs and both still and animated WebP.
- **Local screenshots**: Drag and drop or paste an image into chat, then press Enter to upload (on macOS, drag and drop the file). Press `Esc` during upload to cancel while keeping your draft.
- **Multiplayer requirements**: Local attachments in ChatImage 2.0.0 use [protocol V2](docs/ChatImage-Protocol-V2.md), so the sender, server and viewer all need V2 support. Regular chat and HTTP(S) image links still work without a V2 server. Keep in mind that anyone on the same server who has a `ci://` reference can fetch that image, so crop out sensitive info before sharing.
- **In-game settings**: Press `End` to open the settings screen.
  - **Playback rate (`gifRate`)**: Controls both GIF and animated WebP speed (`1.0` is original speed, `0.5` is half speed, `2.0` is double speed; the slider runs from `0.10×` to `4.00×` in `0.05×` steps). Legacy configs with `gifSpeed` keep their playback speed and convert to `gifRate` the next time you save.
  - **Use file names**: Off by default. When enabled, dropping or pasting `summer.trip.png` fills in an editable `summer.trip` label in CICode that other players can see. Pasted clipboard screenshots, bare references and messages that would exceed the chat length limit still fall back to the default label.

Explore the full documentation: [Interactive guide](https://chatimage.kituin.fun/en/latest/guide/network-images/) · [Installation](https://chatimage.kituin.fun/en/latest/start/install/) · [Configuration](https://chatimage.kituin.fun/en/latest/reference/config/) · [Compatibility](https://chatimage.kituin.fun/en/latest/compatibility/) · [Troubleshooting](https://chatimage.kituin.fun/en/latest/faq/) (or [run and edit the bilingual docs site locally](website/README.md)).

## Servers and plugins

- **Bukkit servers**: Drop `ChatImage-2.0.0+1.16.5+bukkit.jar` into your backend's `plugins/` folder and restart. The plugin targets the 1.16.5 API, handles V2 attachments only, and leaves chat untouched. Players still need a V2 client mod to send or view local images.
- **Hybrid servers (CatServer, Mohist, etc.)**: Only install one ChatImage server implementation. If the Bukkit plugin detects a loaded ChatImage mod at startup, it logs a warning and disables itself so the mod handles attachments. Running Forge without the ChatImage mod leaves the plugin enabled.

### Attachment limits and server storage

Modded servers read `config/chatimageconfig.json`, while the Bukkit plugin reads `plugins/ChatImage/chatimageconfig.json` on startup:

```json
{
  "MaxFileSize": 10240,
  "serverCache": {
    "directory": "ChatImageCache/server",
    "maxFiles": 1000
  }
}
```

- **`MaxFileSize`**: Size limit in KiB (defaults to 10 MiB, with a 16 MiB V2 hard cap). Multiplayer uploads follow the server's limit without changing your client config. Lowering **File limit** on the client immediately caps downloads; raising the receive limit requires reconnecting, and changing your local world's upload limit requires reopening the world. With older V2 peers that do not negotiate directional limits separately, both directions use the smaller limit.
- **`directory`**: Accepts an absolute path or one relative to the server's working directory. Verified uploads are saved under the exact name after `ci://`. External tools can read originals in read-only mode—just leave the `.chatimage` index folder intact.
- **`maxFiles`**: Accepts `1` through `32768`, counting each valid reference as one file. Attachments stay available for up to 24 hours within a 512 MiB committed-storage budget. When space or slots run out, the server evicts the least recently accessed files while skipping active reads and files published within the last 120 seconds. If nothing can be evicted yet, the server reports busy and the client preserves your draft. Make sure the limit is large enough for all attachments in a single message. Files that have not expired or been evicted remain accessible after the sender leaves or the server restarts.

## Contributing

See the [architecture guide](docs/Architecture.md) (Chinese) for how ModMultiVersion generates each target from shared and loader-specific templates.

The core library version is pinned in [code_version.txt](code_version.txt). When working with an unpublished core version, switch the sibling `ChatImageCode` repository to the matching `gradle` branch and run `./gradlew build publishToMavenLocal` with JDK 17 (`.\gradlew.bat build publishToMavenLocal` on Windows). All targets resolve from your local Maven repo; remote builds need access to the same version.

We use **ChatImageTestRunner** for in-game regression tests on Windows x64 with Minecraft 1.20.1, Forge 47.4.32 and Java 17. The [local testing guide](tests/README_EN.md) covers running the desktop app or CLI against your changes and checking builds for other targets.

- **Environment Requirements**
  - IntelliJ IDEA Ultimate (2023.2.7+ recommended)
  - [ModMultiVersion-0.14.0](https://plugins.jetbrains.com/plugin/24872-modmultiversion) or newer
  - JDK 21
- **Initialize the workspace**
  ```sh
  ./init.ps1
  ```
