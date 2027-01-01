// ONLY < fabric-26.1 || < neoforge-1.21.11 || < forge-26.1
// RENAME PreviewClicks.java
package io.github.kituin.chatimage.tool;

import io.github.kituin.ChatImageCode.ChatImageCode;
import io.github.kituin.chatimage.gui.ConfirmNsfwScreen;
import io.github.kituin.chatimage.preview.ImagePreview;
import #Screen#;
import #Style#;
// IF fabric-1.21.11
//import net.minecraft.client.font.Alignment;
//import net.minecraft.client.font.DrawnTextConsumer;
//import net.minecraft.text.HoverEvent;
//import net.minecraft.text.OrderedText;
// END IF
// IF >= fabric-1.16.5
//import net.minecraft.client.MinecraftClient;
// ELSE
//import net.minecraft.client.Minecraft;
// END IF

import static #kituin$ChatImageConfig#;

/** Chat and book screens must check the image before vanilla executes the original action. */
public final class PreviewClicks {
    private PreviewClicks() {}

    public static boolean handle(Style style, Screen parent) {
        if (style == null) return false;
        ChatImageCode code = ChatImageStyle.resolveHover(style.getHoverEvent());
// IF fabric-1.21.11
//        // Never forward the local preview marker to the server, even if the hover was removed.
//        boolean marker = ChatImageStyle.PREVIEW_CLICK.equals(style.getClickEvent());
// ELSE
//        boolean marker = false;
// END IF
        if (code == null) return marker;
// IF >= fabric-1.21.9
//        boolean retry = MinecraftClient.getInstance().isCtrlPressed();
// ELSE IF >= neoforge-1.21.9
//        boolean retry = Minecraft.getInstance().hasControlDown();
// ELSE
//        boolean retry = Screen.hasControlDown();
// END IF
        return ImagePreview.handleClick(code, CONFIG.nsfw, retry, (url, accept) ->
                open(new ConfirmNsfwScreen(accepted -> {
                    if (accepted) accept.run();
                    open(parent);
                }, url))) || marker;
    }

// IF fabric-1.21.11
//    // Make hover-only book spans selectable during hit testing without changing the book.
//    public static DrawnTextConsumer.ClickHandler bookHitTest(int x, int y) {
//        return new DrawnTextConsumer.ClickHandler(MinecraftClient.getInstance().textRenderer, x, y) {
//            @Override
//            public void text(Alignment alignment, int left, int top, DrawnTextConsumer.Transformation transform,
//                             OrderedText text) {
//                super.text(alignment, left, top, transform, sink -> text.accept((index, style, glyph) -> {
//                    if (style.getClickEvent() == null && style.getInsertion() == null
//                            && style.getHoverEvent() instanceof HoverEvent.ShowText) {
//                        style = style.withInsertion("");
//                    }
//                    return sink.accept(index, style, glyph);
//                }));
//            }
//        }.insert(true);
//    }
//
// END IF
    private static void open(Screen screen) {
// IF >= fabric-1.16.5
//        SimpleUtil.setScreen(MinecraftClient.getInstance(), screen);
// ELSE
//        Minecraft.getInstance().setScreen(screen);
// END IF
    }
}
