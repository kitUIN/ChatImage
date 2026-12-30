## Paste and send a link {#send}

```text
https://chatimage.kituin.fun/media/cabin.png
```

Send that URL in chat, then press `T` to reopen chat. With URL recognition turned on, an English client turns it into a green `[Image]` label—hover over it to preview the cabin, and move your cursor away to close it. You can press `↑` and `↓` in the chat box anytime to recall the raw URL you sent.

In the browser demo above, you can also click **Open chat** above the game view, or tap a label on a touchscreen. The file picker and send button stay outside the Minecraft frame.

Try toggling **Recognize Image Uri** off and looking at that same message: the green label immediately reverts to the raw URL, and switching it back on restores `[Image]`. This only changes how chat renders on your screen—chat history and logs always keep the original text.

## Choosing URLs that work for everyone {#address}

Each player's client downloads web images directly from the host, so stick to direct image links that others can reach and avoid sharing URLs with login cookies or private tokens.

If a working image URL doesn't end with a typical image extension, wrap it in [CICode](doc:guide.cicode) so ChatImage knows to treat it as an image—as long as the server actually returns decodable image data, it will preview fine.

Web images work even when your server doesn't support [local attachments](doc:guide.local-images#no-v2). If a link keeps showing up as plain text, check the [URL detection rules](doc:reference.links).
