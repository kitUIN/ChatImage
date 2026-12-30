When you want to share an image that shouldn't pop up unexpectedly, add `nsfw=true` so viewers have to confirm before anything loads.

## Cancel first, then confirm {#allow}

```text
[[CICode,url=https://chatimage.kituin.fun/media/cabin.png,name=Cabin,nsfw=true]]
```

This is just a normal landscape photo—`nsfw=true` is only there to walk through the prompt:

1. Hover over `[Cabin]` to see the warning (nothing has been downloaded yet). Click the label to inspect the URL, then pick **No** or press `Esc`—hovering again still keeps the warning up.
2. Click once more and pick **Yes** to return to chat, then hover or tap the label again to actually load the preview. Confirming never opens your browser or triggers a chat command.
3. Permission applies to the image URL, so renaming the label won't ask again during the same connection. Disconnecting clears all approvals. In the simulator, click **Reset permissions** to test the prompt again.

## Don't mix up the two `nsfw` flags {#setting}

In CICode, `nsfw=true` is set by the **sender** to ask for a warning before previewing. In your client config, `nsfw=true` tells the **viewer** to skip warnings altogether (it defaults to `false`). Leave **NSFW Warning** enabled in settings if you want to keep confirmation prompts—see [CICode parameters](doc:reference.cicode#nsfw).

Try pressing `End`, turning **NSFW Warning** off, and hovering over the sample again: it opens right away. Turning warnings off does not permanently approve the URL, though—switch it back on and unapproved links will prompt again. External web URLs in the browser demo still ask for permission before contacting their host.
