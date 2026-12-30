## Sending images {#send}

| Command | What it does |
| --- | --- |
| `/chatimage send <name> <url>` | Sends a CICode using your custom label and image URL |
| `/chatimage url <url>` | Sends an image using each viewer's default localized label |

```text
/chatimage send "My cabin" https://chatimage.kituin.fun/media/cabin.png
/chatimage url https://chatimage.kituin.fun/media/cabin.png
```

Wrap the name in straight double quotes whenever it contains spaces, non-ASCII text, or punctuation, and keep the URL at the end. Once expanded to CICode, the message still has to fit within 256 characters. To mix text and multiple images in one line, write [CICode](doc:reference.cicode) directly.

To send a local file with either command, [drop or paste one image](doc:guide.commands#local) in place of the URL. Even when **Use file names** is turned on, `send` keeps the name you typed and `url` keeps the default label.

## Help and config reload {#help}

Run `/chatimage help` to list available commands—clicking any line puts it straight into your chat bar. After editing the client config file by hand, run `/chatimage reload` to apply changes right away and check how existing messages update.

> **Forge 1.16.5 note**: This version handles the two image commands through a chat event and does not register client-side `help` or `reload` commands. Use the in-game settings screen, or restart the client after manual edits.

## Keyboard shortcuts {#keys}

| Action | Shortcut |
| --- | --- |
| Open ChatImage settings | `End` by default (rebindable in Controls) |
| [Paste clipboard image](doc:guide.paste#paste) | `Ctrl + V` on Windows and Linux with AWT support |
| Send draft / cancel upload | `Enter` to send, `Esc` while uploading to cancel and keep your draft |
| [Retry a failed preview](doc:guide.retry) | `Ctrl` + click the label when prompted (`⌘` + click on macOS) |
