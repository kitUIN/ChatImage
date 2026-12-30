## Send a screenshot from your computer {#send}

1. Open chat and [drop or paste](doc:guide.paste) a small PNG (on macOS, drag and drop the file; Windows and Linux clipboard pasting requires AWT). A temporary placeholder appears in the input box—nothing is uploaded yet.
2. By default, the draft looks like `[[CICode,url=ci-draft://00000000000000000000000001.png]]`. Feel free to add text around it, rename the label, or drop more images, just leave the `ci-draft://` address alone so ChatImage knows which file you picked for this draft.
3. Press Enter to upload. If you change your mind mid-upload, press `Esc` to cancel without losing your draft. Once the server confirms every image, ChatImage swaps the placeholders for `ci://` references and sends your message once in the original order so friends can hover and view it.

> **Privacy note:** **Anyone on the same server with a `ci://` reference can download that attachment**, even if it started in a private message and got forwarded. Crop out coordinates, private chat, or anything else you'd rather not share first.

## Try file names and size limits {#limits}

- **Automatic file names**: Press `End`, enable [Use file names](doc:guide.paste#name), go back, and click **Choose image**. Picking `beach.sunset.webp` fills in `name=beach.sunset`, which you can still edit—try changing it to `name=Dusk` and sending to see `[Dusk]`. The toggle only applies to files you insert afterward.
- **Upload vs. receive limits**: Set **File limit (MiB)** to `1` and pick an image between 1 MiB and 10 MiB. In **Local world**, sending is blocked for exceeding your limit and your draft stays put. Switch back to **V2 enabled** and send again: the simulated server accepts uploads up to 10 MiB, so it sends fine, but hovering still warns that it's above your 1 MiB receive limit.

After sending, click **View source** to see the final `ci://` reference, then click **Edit** to bring back the `ci-draft://` draft. Everything in the simulator stays inside your browser, so simulated references won't work in Minecraft.

Size changes take effect immediately in the web demo. In game, reconnect after changing your receive limit, or leave and reopen your local world after changing its upload limit. See [Attachment limits](doc:server.attachments#size) for details.

## When the server doesn't support V2 {#without-v2}

Switch the simulated server to **V2 disabled** and try sending an image: the upload is blocked and your draft stays intact. Turn V2 back on to submit it—or remove the placeholder and share a [web image URL](doc:guide.network-images) instead.

In multiplayer, the sender, server, and viewer all need protocol V2. If local images won't send, ask your server owner to [check server settings](doc:server.setup#check) and review [attachment retention](doc:server.attachments#retention).
