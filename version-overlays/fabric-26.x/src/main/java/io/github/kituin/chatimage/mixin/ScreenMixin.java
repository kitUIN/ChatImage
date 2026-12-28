package io.github.kituin.chatimage.mixin;

import io.github.kituin.ChatImageCode.ChatImageCode;
import io.github.kituin.ChatImageCode.ClientStorage;
import io.github.kituin.chatimage.gui.ConfirmNsfwScreen;
import io.github.kituin.chatimage.tool.ChatImageStyle;
import io.github.kituin.chatimage.tool.LocalImageAccess;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.screens.ChatScreen;
import net.minecraft.network.chat.ClickEvent;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.HoverEvent;
import net.minecraft.network.chat.Style;
import net.minecraft.network.chat.contents.PlainTextContents;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;


import static io.github.kituin.ChatImageCode.ChatImageCodeInstance.createBuilder;
import static io.github.kituin.chatimage.client.ChatImageClient.CONFIG;

/**
 * 注入修改悬浮显示图片
 *
 * @author kitUIN
 */
@Environment(EnvType.CLIENT)
@Mixin(ChatScreen.class)
public abstract class ScreenMixin {

    @Inject(method = "handleChatInput(Ljava/lang/String;Z)V", at = @At("HEAD"))
    private void chatimage$handleChatInput(String text, boolean addToHistory, CallbackInfo ci) {
        if (addToHistory) {
            LocalImageAccess.authorize(text);
        }
    }

    @Inject(method = "handleComponentClicked(Lnet/minecraft/network/chat/Style;Z)Z", at = @At("HEAD"), cancellable = true)
    private void chatimage$handleComponentClicked(Style style, boolean insertion, CallbackInfoReturnable<Boolean> cir) {
        if (style == null) return;
        if (!(style.getClickEvent() instanceof ClickEvent.Custom click)) return;
        if (!ChatImageStyle.CONFIRM_NSFW.equals(click.id())) return;
        // 本地消费 NSFW 确认标记，避免向服务端发送数据包
        cir.setReturnValue(true);
        if (!(style.getHoverEvent() instanceof HoverEvent.ShowText(Component showText))) return;
        if (!(showText.getContents() instanceof PlainTextContents plainText)) return;
        ChatImageCode code;
        try {
            code = createBuilder().fromCode(plainText.text()).build();
        } catch (Exception e) {
            return;
        }
        if (!code.isNsfw()) return;
        String url = code.getUrl();
        if (url == null || url.isEmpty()) return;
        if (CONFIG.nsfw || ClientStorage.ContainNsfw(url)) return;
        ChatScreen original = (ChatScreen) (Object) this;
        io.github.kituin.chatimage.tool.SimpleUtil.setScreen(Minecraft.getInstance(), new ConfirmNsfwScreen(accepted -> {
            if (accepted) {
                ClientStorage.AddNsfw(url, 1);
            }
            io.github.kituin.chatimage.tool.SimpleUtil.setScreen(Minecraft.getInstance(), original);
        }, url));
    }
}
