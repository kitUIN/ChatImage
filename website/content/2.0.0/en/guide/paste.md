The fastest way to share screenshots or memes from your computer is to drag them straight into chat or paste from your clipboard.

## Drag and drop files {#drop}

Press `T` to open chat, place your cursor where you want the image, and drop the file onto the Minecraft window. If you highlight text first, the inserted placeholder replaces your selection. If nothing shows up, make sure `dragImage` is enabled and test with a plain PNG.

ChatImage filters dropped files by extension (case-insensitive): `.png`, `.jpg`, `.jpeg`, `.jfif`, `.bmp`, `.gif`, `.ico`, and `.webp`. You can drop multiple files at once to insert them in order. Note that simply renaming a file extension won't convert its actual format.

## Paste from your clipboard {#paste}

- **Windows and Linux**: Requires Java AWT clipboard access. Copy an image file or a screenshot bitmap and press `Ctrl + V` in chat—raw bitmaps are encoded to PNG in the background. To keep GIF or WebP animation intact, drag or copy the original file rather than pasting a still screenshot.
- **macOS**: The Minecraft client doesn't support pasting clipboard images on macOS yet. Save your screenshot as a file and drag it in, or paste a web image URL instead. Even if your web browser can paste images, the game client behaves differently.

## Automatic file names {#name}

Press `End` in game and turn on **Use file names** (`autoUseFileName`). Because **other players can see the file name**, this option is off by default. When enabled, dropping or pasting files in CICode mode strips only the final extension and writes the rest into `name`—for example, dropping `beach.sunset.png` and `xyz.gif` together displays `[beach.sunset][xyz]`.

You can always edit the name before hitting Enter, and your edits take priority. Pasted clipboard screenshots keep the default label. If adding automatic names would push a message past 256 characters, that whole batch falls back to default labels so your text and images still fit. Local folder paths and temporary screenshot names are never sent to chat.

> Web browsers often name pasted screenshots `image.png`, so the browser demo treats pasted files with that name as screenshots too. To test automatic naming with that file, drag it in or click **Choose image**.

## Before you hit Enter {#check}

`dragUseCicode` and `pasteImageUseCicode` control whether dropped and pasted images are wrapped in CICode (both default to on). Turning either one off inserts a bare `ci-draft://` placeholder and sends a bare `ci://` reference after upload—viewers will need [URL detection](doc:reference.links#attachments) enabled to preview bare references.

Either way, nothing uploads until you press Enter. If you switch servers or reconnect, re-select your files. [Try file names and limits in the simulator](doc:guide.local-images#limits).
