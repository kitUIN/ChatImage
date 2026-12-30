## An image code shows up as raw text {#raw}

Start by sending the exact example from [Quick start](doc:start.quick). If `[Cabin]` works fine, the mod itself is running—check your original message for a missing pair of brackets, a duplicate `url`, or an unescaped comma in the name (see [Escaping](doc:reference.cicode#escape)).

If only bare links or CQCode tags stop working, press `End` and check `checkImageUri` and `cqCode`. Scroll back to the same message in chat history to confirm the toggle took effect. If styles split up the text or a `[Link]` button replaces the URL, check [text component compatibility](doc:developer.style#components). If a space replaces the dot before the extension, see [which attachments the client can recover and how to preserve web links](doc:server.setup#chat-plugins).

## The label is green, but hovering says “Image Loading Error” {#load}

Each message points to a different cause:

- **Time Out / Invalid Image Url**: Test a known-good direct image link on the same client first to rule out general network issues. If only that one link fails, check whether the host redirects to a login page, expired, or returns HTML. When the tooltip offers a retry, hold `Ctrl` and click the label (`⌘` + click on macOS).
- **File Size Too Large**: Check your [receive limit](doc:reference.config#file-limit). Note that even a tiny file can still hit the [resolution or animation frame limits](doc:reference.cache#decode).
- **Image Type Not Support**: Test with a small PNG. The original file may be corrupted, or the URL may be serving a web page instead of an image—re-export and try again if needed.
- **Image expired or unavailable**: The server has likely evicted that attachment. Ask the sender to re-upload it and test with a client that hasn't cached it yet.

You can practice retrying a failed load in [Retry a preview](doc:guide.retry).

## I sent a local image, so why can't I open it myself? {#receive}

Usually your server allows bigger uploads than your client accepts as downloads—for example, an 8 MiB upload on a 10 MiB server when your client's receive limit is 5 MiB. Press `End`, raise **File limit (MiB)**, and **reconnect to the server**. If only other players can't open it, have them raise their own receive limits. If chat shows raw `ci://` text instead of a label, [enable URL detection](doc:reference.links#attachments).

## Why does my dropped image still say `[Image]` instead of the file name? {#filename}

Make sure [Use file names](doc:guide.paste#name) was turned on before you dropped the file. ChatImage intentionally skips automatic naming for pasted clipboard screenshots, bare references, `/chatimage` commands, and multi-file drops where adding file names would exceed 256 characters (in that case the whole batch uses default labels—send them in smaller messages instead).

## Web images work fine, but local images won't send {#local}

- **File too large to upload**: Multiplayer upload caps come from the [server's `MaxFileSize`](doc:server.attachments#size); your client's `MaxFileSize` only limits downloads and single-player uploads.
- **"This server does not support ChatImage V2. Images were not sent."**: Your draft is safe—ask the server owner to [check the backend and proxy](doc:server.setup#check).
- **"The message with images exceeds 256 characters. Shorten it or send fewer images."**: Try one small image with a few words first, or split across two messages.
- **Stuck on "Uploading images. Press Esc to cancel."**: Press `Esc` to cancel, make sure your draft is still there, and submit again. Once it goes through, ask another player to hover over it from chat history to confirm it arrived once and downloads cleanly.

## Pressing `Ctrl + V` to paste an image does nothing {#paste}

Try dragging and dropping the same file first. If drag-and-drop works: on Windows and Linux, check whether Java can access the AWT clipboard or try copying the image file itself; on macOS, clipboard image pasting isn't supported in the game client yet, so drag and drop files directly. Once a placeholder appears in the chat bar, insertion worked—pressing Enter starts the upload. See [Drop and paste](doc:guide.paste#paste).

## "Chat disabled because a profile public key is missing" {#profile-key}

This is an older chat error recorded on Fabric 1.19.3. Reconnect and try sending a plain text message first; if regular chat fails too, ask the server owner to check authentication and secure chat settings. Retest images once normal chat works—this legacy chat error is unrelated to current attachment support.

## Still stuck? How to report an issue {#report}

When opening a ticket on [GitHub Issues](https://github.com/kitUIN/ChatImage/issues/new/choose), including these details speeds up debugging dramatically:
- ChatImage version, exact Minecraft version, mod loader and version, OS, whether it happened on client or server, and any relevant chat mods or proxy versions;
- The shortest steps to reproduce, what you expected, the exact error text, and whether plain text, a web image, and a small local PNG each worked.

Include only the relevant log snippet and cropped screenshots. **Before uploading, always redact private chat, tokens, URL query strings with secrets, full `ci://` references, and local file paths.**
