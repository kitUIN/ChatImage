## Identify which transfer stalled {#where}

If the upload notice stays on the action bar above the hotbar, check the upload. Chat history keeps the reason for any upload failure. If the message arrived and the recipient sees a timeout on hover, check the download.

## The upload never finishes {#upload}

1. Press `Esc` to cancel the upload and keep your draft. Try sending a small PNG on its own.
2. If the server reports that ChatImage V2 is unavailable, ask the administrator to [check the connection and backend](doc:server.setup#check). If only large images fail, check the [attachment size limit](doc:server.attachments#size).
3. If a direct connection works, ask the administrator to check whether the proxy forwards the [custom payload channels](doc:server.proxy#channels).

## The recipient cannot open an image {#download}

Ask the recipient to try an ordinary web image and then a small, newly uploaded image. If the label offers a retry, hold `Ctrl` (`⌘` on macOS) and click it. If only older attachments fail, the server may have removed expired files. Send the image again.

## Verify the fix {#verify}

Send one message. Check that it appears once and that a second player can see the image on first hover. If the issue persists, [report it](doc:faq#report) with private details removed.
