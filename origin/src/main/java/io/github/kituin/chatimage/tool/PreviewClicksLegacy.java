// ONLY < *-26.1
// RENAME PreviewClicks.java
package io.github.kituin.chatimage.tool;

import io.github.kituin.ChatImageCode.ChatImageCode;
import io.github.kituin.chatimage.gui.ConfirmNsfwScreen;
import io.github.kituin.chatimage.preview.ImagePreview;
import #Screen#;
import #Style#;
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
        if (code == null) return false;
// IF >= fabric-1.21.9
//        boolean retry = MinecraftClient.getInstance().isCtrlPressed();
// ELSE
//        boolean retry = Screen.hasControlDown();
// END IF
        return ImagePreview.handleClick(code, CONFIG.nsfw, retry, (url, accept) ->
                open(new ConfirmNsfwScreen(accepted -> {
                    if (accepted) accept.run();
                    open(parent);
                }, url)));
    }

    private static void open(Screen screen) {
// IF >= fabric-1.16.5
//        SimpleUtil.setScreen(MinecraftClient.getInstance(), screen);
// ELSE
//        Minecraft.getInstance().setScreen(screen);
// END IF
    }
}
