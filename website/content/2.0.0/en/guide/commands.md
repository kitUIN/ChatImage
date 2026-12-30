Don't feel like typing `[[CICode,...]]` by hand? Use `/chatimage` commands and let the client expand them into CICode for you.

## Custom label vs. default label {#send}

Try sending these two commands one after another:

```text
/chatimage send "Cabin" https://chatimage.kituin.fun/media/cabin.png
/chatimage url https://chatimage.kituin.fun/media/cabin.png
```

The first displays `[Cabin]`, while the second uses each viewer's localized default label (such as `[Image]` in English or `[图片]` in Chinese). Hovering over either one previews the same picture.

## Send a local image with a command {#local}

To name a local screenshot via command, type `/chatimage send "Cabin"`, add a space, and drag your image into chat. Once the `ci-draft://` placeholder appears in the URL slot, press Enter to upload—when the server confirms it, chat displays `[Cabin]`.

You can do the same after `/chatimage url ` if you prefer the default label. Each command only takes a single image; to send several at once, [drop them directly into chat](doc:guide.local-images). Both methods require V2 support on the server.

## Tab completion {#completion}

Click **Try / completion** above the simulator, or type `/` in an empty chat bar. Press `Tab` to complete `/chatimage`, then press Space to see its subcommands. Pick an entry with the arrow keys and `Tab` (or click it directly). Press `Tab` repeatedly to cycle forward, `Shift + Tab` to cycle backward, `Esc` to close the popup, and `Enter` to send whatever is currently in the input box.

For example, typing `/chatimage s`, pressing `Tab`, and pressing Space shows the gray `<name> <url>` hint—just type your name and address without the angle brackets.

## Names with spaces and length limits {#edit}

Change `"Cabin"` to `"Mountain cabin"` (keeping the straight double quotes), followed by a space and the URL at the end. Since the client expands the command into CICode before sending, shorten the label or URL if the expanded message exceeds Minecraft's 256-character chat limit.

> The browser simulator only includes ChatImage commands. Try `/chatimage help` and click an entry to paste it into chat; simulated `/chatimage reload` only refreshes the current scene and never touches your game files. See [Commands and shortcuts](doc:reference.commands) for the full list.
