Preview taking up too much of your chat window, or looking cramped against its border? You can adjust both maximum dimensions and padding right from settings.

## Compare landscape and portrait scaling {#size}

```text
[[CICode,url=https://chatimage.kituin.fun/media/cabin.png,name=Wide]] [[CICode,url=https://chatimage.kituin.fun/media/pines.png,name=Tall]]
```

Hover over `[Wide]` and `[Tall]`, then lower the width limit first and the height limit second to see which constraint kicks in on each image. ChatImage always scales proportionally and never stretches small images bigger than they are, and moving the cursor away closes the tooltip. Try typing some text ahead of the code to push the label toward the right edge and watch how the tooltip shifts to stay on screen.

## Size limits vs. padding {#padding}

Press `End` and open **Image size setting**. `limitWidth` and `limitHeight` both default to `125` scaled GUI pixels and cap how large the image itself renders. The four padding values default to `1` pixel each and control the breathing room between the image and the tooltip frame.

For example, a `100 × 50` preview with `4` px padding on the left/right and `2` px on the top/bottom produces a `108 × 54` content box—padding adds margin without cropping your image. On smaller windows, dial down the size limits first and tweak padding afterward. See [Configuration](doc:reference.config) for all options.
