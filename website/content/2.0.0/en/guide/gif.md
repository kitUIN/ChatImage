## Try changing playback speed {#speed}

```text
https://chatimage.kituin.fun/media/river.gif
```

Hover over the label to watch the fish jump. Drag **Playback rate** down to `0.50×` and hover again for half speed, or push it up to `2.00×` for double speed. Click **Original speed** to jump back to `1.00×` and follow the frame timings baked into the file.

> The web demo adjusts GIF speed only—browsers play animated WebP at its native speed. In Minecraft, both formats follow this setting.

## Adjust speed in game {#settings}

Press `End` and look for **Playback rate** (`gifRate`). **Higher numbers play faster.** Both GIFs and animated WebP share this slider, which goes from `0.10×` to `4.00×` in `0.05×` steps.

If an animated image only shows a single frozen frame, make sure the URL actually returns the original animation—and for local animations, [drop the original file](doc:guide.paste#drop) instead of pasting a static screenshot.

ChatImage automatically [converts legacy `gifSpeed` settings](doc:reference.config#manual). If a small animation still refuses to play, it may have hit the [frame count or decoded pixel limits](doc:reference.cache#decode).
