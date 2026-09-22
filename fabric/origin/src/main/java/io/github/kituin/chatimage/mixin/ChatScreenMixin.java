// ONLY >= fabric-26.1
package io.github.kituin.chatimage.mixin;

import io.github.kituin.ChatImageCode.ChatImageCode;
import io.github.kituin.ChatImageCode.ClientStorage;
import io.github.kituin.chatimage.gui.ConfirmNsfwScreen;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.screens.ChatScreen;
import net.minecraft.network.chat.Style;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

import static io.github.kituin.chatimage.client.ChatImageClient.CONFIG;
import static io.github.kituin.chatimage.tool.ChatImageStyle.ShowImage;

/**
 * 26.1+ (Mojmap) 中 {@code Screen#handleTextClick} 已被移除, 聊天文本的点击处理
 * 改为 {@link ChatScreen#handleComponentClicked(Style, boolean)} (private),
 * 本 mixin 在该方法入口拦截 NSFW 悬浮图片的点击并改为弹出确认界面.
 *
 * @author kitUIN
 */
@Mixin(ChatScreen.class)
public abstract class ChatScreenMixin {

    @Unique
    private String nsfwUrl;

    @Unique
    private void confirmNsfw(boolean open) {
        if (open) {
            ClientStorage.AddNsfw(nsfwUrl, 1);
        }
        this.nsfwUrl = null;
        Minecraft.getInstance().gui.setScreen((ChatScreen) (Object) this);
    }

    @Inject(at = @At("HEAD"), method = "handleComponentClicked", cancellable = true)
    private void handleComponentClicked(Style style, boolean insertionMode, CallbackInfoReturnable<Boolean> cir) {
        if (style != null && style.getHoverEvent() != null) {
            if (!(style.getHoverEvent() instanceof ShowImage(ChatImageCode code))) return;
            if (code != null && code.isNsfw() && !ClientStorage.ContainNsfw(code.getUrl()) && !CONFIG.nsfw) {
                this.nsfwUrl = code.getUrl();
                Minecraft.getInstance().gui.setScreen(new ConfirmNsfwScreen(this::confirmNsfw, nsfwUrl));
                cir.setReturnValue(true);
            }
        }
    }
}
