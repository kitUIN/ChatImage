If your server is bridged to a QQ group, incoming images often arrive wrapped in CQCode tags. ChatImage recognizes them automatically so players can hover right in chat.

## Previewing bridged messages {#bridge}

```text
[CQ:image,file=cabin.png,url=https://chatimage.kituin.fun/media/cabin.png]
```

With **Recognize CQCode** enabled, the tag turns into the default image label and previews on hover. Turn the setting off and the full CQCode reappears immediately—even if web link detection is still on, ChatImage won't pull the URL out of a disabled CQ tag.

## When a tag only has a file name {#file}

Try removing `,url=` and the address so only `[CQ:image,file=cabin.png]` remains. Without a reachable `url`, the client has nowhere to fetch the image from, so the tag stays as plain text.

If your bridge only sends file names, configure it to include a reachable `url` or send a [named CICode](doc:guide.cicode) instead. See [CQCode syntax](doc:reference.cqcode) for field and escaping details.
