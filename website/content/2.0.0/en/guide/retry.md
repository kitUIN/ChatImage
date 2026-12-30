If a hiccup on the network stops an image from loading, you don't need to reconnect—you can retry right from chat.

## Retry a failed preview {#retry}

```text
https://chatimage.kituin.fun/media/cabin.png
```

The first hover here simulates a "Time Out" error. Once the retry hint appears, hold `Ctrl` and click the label (`⌘` + click on macOS, or tap the simulator's retry button on touch screens). Hover again and the cabin loads normally.

## When retrying won't help {#replace}

- **Time Out or image transfer busy**: Usually temporary—give it a moment and retry. If only one specific URL keeps timing out, check whether it redirects to a sign-in page, expired, or returns HTML instead of an image.
- **Image expired or unavailable**: The server has likely evicted that local attachment. Ask the sender to upload it again.
- **File Size Too Large or Image Type Not Support**: Retrying won't change the file—compress it or re-export as PNG before sending again.

In Minecraft, `Ctrl` / `⌘`-clicking only retries when the tooltip explicitly offers a retry. If several images are failing at once, check [Troubleshooting](doc:faq#load) to separate web-host issues from local attachment issues.
