// ONLY >= fabric-26.1 || >= neoforge-26.1
// RENAME ScreenMixin.java
package io.github.kituin.chatimage.mixin;

import io.github.kituin.chatimage.tool.PreviewClicks;
import io.github.kituin.chatimage.paste.ChatDraft;
import io.github.kituin.chatimage.paste.DraftController;
import io.github.kituin.chatimage.tool.SimpleUtil;
import net.minecraft.client.gui.components.EditBox;
// IF >= fabric-26.1
//import net.fabricmc.api.EnvType;
//import net.fabricmc.api.Environment;
// END IF
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.screens.ChatScreen;
import net.minecraft.network.chat.Style;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;


import static io.github.kituin.chatimage.client.ChatImageClient.CONFIG;

/**
 * 注入修改悬浮显示图片
 *
 * @author kitUIN
 */
// IF >= fabric-26.1
//@Environment(EnvType.CLIENT)
// END IF
@Mixin(ChatScreen.class)
public abstract class ScreenMixin implements ChatDraft {
    @Shadow protected EditBox input;
    @Shadow @Final private boolean closeOnSubmit;

    @Unique
    private final DraftController chatimage$draft = new DraftController(() -> Minecraft.getInstance().getConnection());

    @Override
    public DraftController chatimage$controller() {
        return chatimage$draft;
    }

    @Override
    public String chatimage$selection(String formatted, boolean autoUseFileName) {
        return chatimage$draft.select(formatted, input.getValue(), input.getHighlighted(),
                Math.min(input.getCursorPosition(), ((EditBoxAccessor) input).chatimage$anchor()), autoUseFileName);
    }

    @Override
    public void chatimage$insert(String text) {
        input.insertText(chatimage$selection(text, CONFIG.autoUseFileName));
    }

    @Inject(method = "keyPressed", at = @At("HEAD"), cancellable = true)
    private void chatimage$escape(net.minecraft.client.input.KeyEvent key, CallbackInfoReturnable<Boolean> ci) {
        if (key.isEscape() && chatimage$draft.cancelPending()) ci.setReturnValue(true);
    }

    @Inject(method = "keyPressed", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/client/gui/components/EditBox;getValue()Ljava/lang/String;"), cancellable = true)
    private void chatimage$submitKey(CallbackInfoReturnable<Boolean> ci) {
        if (chatimage$intercept(input.getValue(), true, true)) ci.setReturnValue(true);
    }

    @Inject(method = "handleChatInput(Ljava/lang/String;Z)V", at = @At("HEAD"), cancellable = true)
    private void chatimage$direct(String text, boolean explicit, CallbackInfo ci) {
        if (chatimage$intercept(text, explicit, false)) ci.cancel();
    }

    @Override
    public boolean chatimage$intercept(String text, boolean explicit, boolean fromKey) {
        ChatScreen screen = (ChatScreen) (Object) this;
        Minecraft client = Minecraft.getInstance();
        return chatimage$draft.intercept(text, explicit, fromKey, client::execute,
                () -> SimpleUtil.getScreen(client) == screen && client.player != null,
                ready -> { screen.handleChatInput(ready, true); return true; },
                () -> input.getValue(), value -> input.setValue(value),
                () -> { if (closeOnSubmit) SimpleUtil.setScreen(client, null); });
    }

    @Inject(method = "removed", at = @At("HEAD"))
    private void chatimage$cancel(CallbackInfo ci) {
        chatimage$draft.discard();
    }

    @Inject(method = "handleComponentClicked(Lnet/minecraft/network/chat/Style;Z)Z", at = @At("HEAD"), cancellable = true)
    private void chatimage$handleComponentClicked(Style style, boolean insertion, CallbackInfoReturnable<Boolean> cir) {
        if (!insertion && PreviewClicks.handle(style, (ChatScreen) (Object) this)) cir.setReturnValue(true);
    }
}
