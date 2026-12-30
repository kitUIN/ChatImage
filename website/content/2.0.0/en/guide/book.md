Hover over **View cabin** on the first page to see the photo. Move away and the page still reads like an ordinary book.

## Turn the page and allow a preview {#read}

1. Click the arrow in the lower right. With focus inside the book, you can also turn pages with `←` and `→` and use `Tab` to focus text and see its tooltip.
2. **View pines** uses a landscape photo to demonstrate [view confirmation](doc:guide.confirmation#allow). With warnings enabled, click the text and choose **No** to return to the same page. Choose **Yes** and hover again to load the photo. Use **Reset permissions** to try again.
3. Hover over the blue **Back to page 1** link for a plain text hint. Click it to go back using the original `change_page` action.

## Add an image to a line of text {#hover}

Click **Edit page**. Set **Visible text** to “My home” and paste this entire line into **Hover text**. Hover over “My home” to see the same cabin photo.

```text
[[CICode,url=https://chatimage.kituin.fun/media/cabin.png,name=Cabin]]
```

Try adding “Photo” before the code or a space at the end. The tooltip now shows the text as written. Remove the extra characters to leave exactly one [CICode](doc:reference.cicode) and the image returns.

## Use it in a written book {#component}

When creating the book, put the image code in the page component’s `show_text` hover event. Typing a code directly into a Book and Quill produces plain text. Here is a Java Edition 1.20.1 text component. **Copy component JSON** in the editor generates a snippet in this format from your current input.

```json
{
  "text": "View cabin",
  "color": "dark_green",
  "underlined": true,
  "hoverEvent": {
    "action": "show_text",
    "contents": "[[CICode,url=https://chatimage.kituin.fun/media/cabin.png,name=Cabin]]"
  }
}
```

Readers need ChatImage to see the image. Component formats vary between Minecraft versions. See [Text and hover events](doc:developer.style#hover) for integration details.
