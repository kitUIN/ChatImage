// ONLY >= fabric-26.1 || >= neoforge-26.1
// RENAME PreviewClicks.java
package io.github.kituin.chatimage.tool;

import io.github.kituin.ChatImageCode.ChatImageCode;
import io.github.kituin.chatimage.gui.ConfirmNsfwScreen;
import io.github.kituin.chatimage.preview.ImagePreview;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.ActiveTextCollector;
import net.minecraft.client.gui.TextAlignment;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.network.chat.HoverEvent;
import net.minecraft.network.chat.Style;
import net.minecraft.util.FormattedCharSequence;

import static io.github.kituin.chatimage.client.ChatImageClient.CONFIG;

public final class PreviewClicks {
    private PreviewClicks() {}

    public static boolean handle(Style style, Screen parent) {
        if (style == null) return false;
        // A mod may have removed or replaced the matching hover. Never forward
        // our private chat marker to the server even when the preview is gone.
        boolean marker = ChatImageStyle.PREVIEW_CLICK.equals(style.getClickEvent());
        ChatImageCode code = ChatImageStyle.resolveHover(style.getHoverEvent());
        if (code == null) return marker;
        Minecraft client = Minecraft.getInstance();
        boolean consumed = ImagePreview.handleClick(code, CONFIG.nsfw, client.hasControlDown(), (url, accept) ->
                SimpleUtil.setScreen(client, new ConfirmNsfwScreen(accepted -> {
                    if (accepted) accept.run();
                    SimpleUtil.setScreen(client, parent);
                }, url)));
        return consumed || marker;
    }

    // The finder accepts clicks and insertions. Use a temporary insertion only
    // in this lookup so an ordinary book tooltip never gains a click action.
    public static ActiveTextCollector.ClickableStyleFinder bookHitTest(int x, int y) {
        return new ActiveTextCollector.ClickableStyleFinder(Minecraft.getInstance().font, x, y) {
            @Override
            public void accept(TextAlignment alignment, int left, int top, ActiveTextCollector.Parameters params,
                               FormattedCharSequence text) {
                super.accept(alignment, left, top, params, sink -> text.accept((index, style, glyph) -> {
                    if (style.getClickEvent() == null && style.getInsertion() == null
                            && style.getHoverEvent() instanceof HoverEvent.ShowText) {
                        style = style.withInsertion("");
                    }
                    return sink.accept(index, style, glyph);
                }));
            }
        }.includeInsertions(true);
    }
}
