CICode lets you give images custom names, change the brackets around them, or add a viewing prompt—much more flexible than pasting a bare link.

## Give an image a custom label {#name}

```text
My new home [[CICode,url=https://chatimage.kituin.fun/media/cabin.png,name=Cabin]]
```

1. Hover over `[Cabin]` to preview it, then change `name=Cabin` to `name=Home` in the input bar and press Enter.
2. You'll now see `[Cabin]` and `[Home]` side by side in chat history. Want different brackets too? Add `,pre=(,suf=)` right before the closing `]]` to display `(Home)`.
3. Click **View source** in the simulator anytime to inspect or edit an earlier message, or use the built-in generator form instead of writing the code by hand.

> The first example mimics a chat plugin splitting a URL across two text components. Press `End` and switch off **Compatible TextComponent**: the first message drops back to plain text while the one you sent still previews. Turn compatibility back on to restore it.

## Include multiple images in one message {#multiple}

```text
From [[CICode,url=https://chatimage.kituin.fun/media/cabin.png,name=Cabin]] to [[CICode,url=https://chatimage.kituin.fun/media/pines.png,name=Pines]]
```

Hover over both green labels to compare landscape and portrait previews. Try deleting the `url` field from one of them and sending again—the incomplete tag stays as plain text. If your label contains commas or closing brackets, see [field escaping](doc:reference.cicode#escape).
