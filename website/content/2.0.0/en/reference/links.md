## Which bare URLs are recognized {#extensions}

`checkImageUri` is on by default. Bare HTTP(S) URLs are automatically turned into preview labels when their path ends with one of these extensions (case-insensitive):

```text
.png  .png!thumbnail  .jpg  .jpeg  .gif  .webp  .bmp  .ico
```

Common query parameters and fragments after the extension are supported (such as `https://chatimage.kituin.fun/media/cabin.png?size=small`), and bare domains without a scheme default to HTTPS. Leave spaces around URLs so neighboring words or punctuation don't get glued onto the link.

WebP previews support lossy and lossless stills, animation, and transparency. Hovering works the same for bare links, CICode, and local attachments, and animated WebP shares the [Playback rate setting](doc:guide.gif#settings) with GIFs.

## Chat only shows a bare `ci://` reference {#attachments}

**Recognize Image Uri** also controls bare `ci://` attachment references. Press `End` to turn it on and check the same message again—with it off, bare references stay as plain text, while attachments wrapped in [CICode](doc:reference.cicode#url) continue to preview normally. Local attachments come straight from your game server, so you don't open them in a browser.

## Why a working URL might stay plain text {#limits}

- **Unusual URL format**: If the image extension is tucked inside a query parameter, missing altogether, or surrounded by complex parameters, wrap the URL in [explicit CICode](doc:reference.cicode#url). Note that drag-and-drop file extensions and bare URL extensions aren't identical sets.
- **Inside an invalid or disabled tag**: A malformed CICode or a disabled CQCode won't have its inner URL extracted separately.
- **Split across chat colors**: If a server plugin breaks one URL across styled text segments, check whether `experimentalTextComponentCompatibility` is enabled—see [Text component boundaries](doc:developer.style#components).

If you only see raw text, [test the toggle in the simulator](doc:guide.network-images). If the green label appears but won't load, head to [Retry a preview](doc:guide.retry).
