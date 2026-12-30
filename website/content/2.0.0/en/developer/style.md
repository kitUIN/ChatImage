Want any piece of chat text, a book page, or a custom command output to pop up an image on hover? You can either use Minecraft's built-in hover event or call ChatImage's client helper directly.

## Show an image when hovering over text {#hover}

Use your target Minecraft version's text component API to attach a `show_text` hover event whose entire tooltip text is a single CICode:

```text
[[CICode,url=https://chatimage.kituin.fun/media/cabin.png,name=Cabin]]
```

For example, set the visible text to "View cabin"—any client running ChatImage will display the image when hovering over it. Keep the hover text to **that one CICode only**: extra spaces, captions, or a second code will make ChatImage leave it as a plain text tooltip, so put descriptions in the visible text instead. Component serialization varies by Minecraft version, so build it with your target version's API.

Try the [written book simulator](doc:guide.book) to edit the caption and hover text separately, preview images, and test confirmation and page links.

## Text component boundaries {#components}

ChatImage builds preview components before Minecraft wraps chat lines, while chat history and logs keep the original text intact.

With `experimentalTextComponentCompatibility` enabled, the client stitches together adjacent styled or colored text segments so split codes still get recognized. Turning it off leaves any code spanning multiple components as plain text. Translation arguments are scanned independently, so keep each image code inside a single translation argument.

The same setting controls [chat plugin link buttons](doc:server.setup#chat-plugins). To replace an image URL with a button such as `[Link]`, meet all three conditions.

1. Give an empty text parent an `OPEN_URL` click action targeting the complete HTTP(S) image URL. Its `SHOW_TEXT` tooltip must show the same URL. Separate it from any surrounding text with whitespace or line breaks to prevent partial matches.
2. Build the bracketed label from child text components. Use 1–32 letters, numbers, spaces, underscores or hyphens inside the brackets. Children can have different colors but must have no separate click, hover or insertion actions.
3. The button must replace the entire `url=` value in CICode or represent one standalone bare link. The latter requires `checkImageUri` and keeps the original button beside the preview. A button replacing a URL fragment, a name or a value inside CQCode will stay unchanged.

## Building components in client code {#api}

Against a target build, you can use `io.github.kituin.ChatImageCode.ChatImageCode` and `io.github.kituin.chatimage.tool.ChatImageStyle`. Inside a method that returns a text component and handles `InvalidChatImageCodeException`:

```java
ChatImageCode code = ChatImageCode.lazy(ChatImageCode.parseExact(encoded));
return ChatImageStyle.messageFromCode(code);
```

- `parseExact` requires the entire input string to be one valid CICode;
- `lazy` defers downloading until a player actually hovers over the label;
- `messageFromCode(code, base)` preserves an existing base style.

All versions use vanilla `show_text`. Update any books, commands, or plugins that used a custom image hover action to send a single CICode as the tooltip. Compile client code against your target version. Cross-platform bridges can also send [plain text image codes](doc:developer.integration).
