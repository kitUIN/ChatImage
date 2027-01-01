// ONLY < *-26.1
package io.github.kituin.chatimage.mixin;

import io.github.kituin.ChatImageCode.ImageAccess;
import io.github.kituin.chatimage.paste.ChatDraft;
import io.github.kituin.chatimage.paste.DraftController;
import #ChatScreen#;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/** Hold Enter after suggestions handled it but before vanilla can close the chat field. */
@Mixin(ChatScreen.class)
public abstract class OutgoingChatMixin implements ChatDraft {
    @Unique
    private final DraftController chatimage$draft = new DraftController(
// IF >= fabric-1.16.5
//            () -> net.minecraft.client.MinecraftClient.getInstance().getNetworkHandler());
// ELSE
//            () -> net.minecraft.client.Minecraft.getInstance().getConnection());
// END IF

// IF >= fabric-1.16.5
//    @Shadow protected net.minecraft.client.gui.widget.TextFieldWidget chatField;
// ELSE IF forge-1.16.5
//    @Shadow protected net.minecraft.client.gui.widget.TextFieldWidget input;
// ELSE
//    @Shadow protected net.minecraft.client.gui.components.EditBox input;
// END IF

    @Override
    public DraftController chatimage$controller() {
        return chatimage$draft;
    }

    @Override
    public String chatimage$selection(String formatted, boolean autoUseFileName) {
// IF >= fabric-1.16.5
//        return chatimage$draft.select(formatted, chatField.getText(), chatField.getSelectedText(),
//                Math.min(chatField.getCursor(), ((EditBoxAccessor) chatField).chatimage$anchor()), autoUseFileName);
// ELSE
//        return chatimage$draft.select(formatted, input.getValue(), input.getHighlighted(),
//                Math.min(input.getCursorPosition(), ((EditBoxAccessor) input).chatimage$anchor()), autoUseFileName);
// END IF
    }

    @Override
    public void chatimage$insert(String text) {
        String insertion = chatimage$selection(text, #kituin$ChatImageConfig#.autoUseFileName);
// IF >= fabric-1.16.5
//        chatField.write(insertion);
// ELSE
//        input.insertText(insertion);
// END IF
    }

    @Inject(method = "keyPressed", at = @At("HEAD"), cancellable = true)
// IF >= fabric-1.21.9
//    private void chatimage$escape(net.minecraft.client.input.KeyInput key, CallbackInfoReturnable<Boolean> ci) {
//        if (key.isEscape() && chatimage$draft.cancelPending()) ci.setReturnValue(true);
// ELSE IF >= neoforge-1.21.9
//    private void chatimage$escape(net.minecraft.client.input.KeyEvent key, CallbackInfoReturnable<Boolean> ci) {
//        if (key.isEscape() && chatimage$draft.cancelPending()) ci.setReturnValue(true);
// ELSE
//    private void chatimage$escape(int key, int scan, int modifiers, CallbackInfoReturnable<Boolean> ci) {
//        if (key == org.lwjgl.glfw.GLFW.GLFW_KEY_ESCAPE && chatimage$draft.cancelPending()) ci.setReturnValue(true);
// END IF
    }

// IF >= fabric-1.16.5
//    @Inject(method = "keyPressed", at = @At(value = "INVOKE", target = "Lnet/minecraft/client/gui/widget/TextFieldWidget;getText()Ljava/lang/String;"), cancellable = true)
// ELSE IF forge-1.16.5
//    @Inject(method = "keyPressed", at = @At(value = "INVOKE", target = "Lnet/minecraft/client/gui/widget/TextFieldWidget;getValue()Ljava/lang/String;"), cancellable = true)
// ELSE
//    @Inject(method = "keyPressed", at = @At(value = "INVOKE", target = "Lnet/minecraft/client/gui/components/EditBox;getValue()Ljava/lang/String;"), cancellable = true)
// END IF
    private void chatimage$submitKey(CallbackInfoReturnable<Boolean> ci) {
// IF >= fabric-1.16.5
//        String text = chatField.getText();
// ELSE
//        String text = input.getValue();
// END IF
        if (chatimage$intercept(text, true, true)) ci.setReturnValue(true);
    }

    // The short-lived 1.19 live preview feature queries the server while typing.
// IF >= fabric-1.19 && <= fabric-1.19.2
//    @Inject(method = "updatePreviewer", at = @At("HEAD"), cancellable = true)
// ELSE IF >= forge-1.19 && < forge-1.19.3
//    @Inject(method = "updateChatPreview", at = @At("HEAD"), cancellable = true)
// END IF
// IF >= *-1.19 && < *-1.19.3
//    private void chatimage$guardPreview(String text, CallbackInfo ci) {
//        if (ImageAccess.containsLocalUri(text)) ci.cancel();
//    }
// END IF

    // Also guard submissions made directly through the chat screen. Through 1.18
    // this method belongs to Screen instead and its hook lives in ScreenMixin.
// IF >= fabric-1.19
//    @Inject(method = "sendMessage", at = @At("HEAD"), cancellable = true)
// ELSE IF >= *-1.19
//    @Inject(method = "handleChatInput", at = @At("HEAD"), cancellable = true)
// END IF
// IF *-1.19 || >= fabric-1.20.5 || >= neoforge-1.20.5
//    private void chatimage$direct(String text, boolean explicit, CallbackInfo ci) {
//        if (chatimage$intercept(text, explicit, false)) ci.cancel();
//    }
// ELSE IF >= *-1.19
//    private void chatimage$direct(String text, boolean explicit, CallbackInfoReturnable<Boolean> ci) {
//        if (chatimage$intercept(text, explicit, false)) ci.setReturnValue(false);
//    }
// END IF

    @Override
    public boolean chatimage$intercept(String text, boolean explicit, boolean fromKey) {
        ChatScreen screen = (ChatScreen) (Object) this;
// IF >= fabric-1.16.5
//        #MinecraftClient# = net.minecraft.client.MinecraftClient.getInstance();
//        return chatimage$draft.intercept(text, explicit, fromKey, client::execute,
//                () -> #kituin$clientCurrentScreen# == screen && client.player != null,
// IF > fabric-1.19 && < fabric-1.20.5
//                ready -> screen.sendMessage(ready, true),
// ELSE
//                ready -> { screen.sendMessage(ready, true); return true; },
// END IF
//                () -> chatField.getText(), value -> chatField.setText(value),
//                () -> io.github.kituin.chatimage.tool.SimpleUtil.setScreen(client, null));
// ELSE
//        net.minecraft.client.Minecraft client = net.minecraft.client.Minecraft.getInstance();
//        return chatimage$draft.intercept(text, explicit, fromKey, client::execute,
//                () -> client.screen == screen && client.player != null,
// IF < forge-1.19
//                ready -> { screen.sendMessage(ready, true); return true; },
// ELSE IF > *-1.19 && < *-1.20.5
//                ready -> screen.handleChatInput(ready, true),
// ELSE
//                ready -> { screen.handleChatInput(ready, true); return true; },
// END IF
//                () -> input.getValue(), value -> input.setValue(value), () -> client.setScreen(null));
// END IF
    }

    @Inject(method = "removed", at = @At("HEAD"))
    private void chatimage$cancel(CallbackInfo ci) {
        chatimage$draft.discard();
    }
}
