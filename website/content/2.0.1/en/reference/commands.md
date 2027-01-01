## Send an image with a default or custom label {#send}

Try the first command for the default label in each viewer’s language. The second gives everyone the same label, `[My cabin]`.

```text
/chatimage url https://chatimage.kituin.fun/media/cabin.png
/chatimage send "My cabin" https://chatimage.kituin.fun/media/cabin.png
```

Use straight double quotes around a name containing spaces, non-ASCII characters, or punctuation. Put the URL last. The expanded message must fit within 256 characters. Use [CICode](doc:guide.cicode) to mix text and multiple images.

## Help and configuration {#help}

Run `/chatimage help` and click a command to put it in your chat bar. After editing the configuration file, run `/chatimage reload` to apply your changes and check earlier messages.

> Forge 1.16.5 handles image commands through chat events. It has no client-side `help` or `reload` commands. Use the in-game settings screen or restart the client after editing the file.

## Keyboard shortcuts {#keys}

1. Press `End` to open settings. You can change this binding in Controls.
2. [Paste an image](doc:guide.paste#paste) with `Ctrl + V` on Windows or Linux with AWT support. On macOS, drag the file into chat.
3. Press `Enter` to send. The action bar above the hotbar shows the upload notice until the upload ends. Press `Esc` to cancel and keep your draft. If the upload fails, the reason stays in chat history.
4. When a label offers a retry, hold `Ctrl` (`⌘` on macOS) and click the label.

## If an upload stalls {#timeout}

Press `Esc`, check that your draft is still there, and try a small image. If it still fails, see [Attachment timeouts](doc:faq.timeout).
