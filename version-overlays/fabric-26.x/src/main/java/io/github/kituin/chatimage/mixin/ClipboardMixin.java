package io.github.kituin.chatimage.mixin;


import io.github.kituin.chatimage.paste.PasteToolkit;
import io.github.kituin.chatimage.paste.ChatDraft;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;


/**
 * 注入修改剪切板,支持粘贴图片
 *
 * @author kitUIN
 */
@Mixin(net.minecraft.client.KeyboardHandler.class)
public class ClipboardMixin {

    @Shadow
    @Final
    private net.minecraft.client.Minecraft minecraft;

    @Inject(at = @At("RETURN"), method = "getClipboard", cancellable = true)
    public void getClipboard(CallbackInfoReturnable<String> cir) {
        Object screen = io.github.kituin.chatimage.tool.SimpleUtil.getScreen(this.minecraft);
        if (!(screen instanceof ChatDraft)) return;
        String pasteImage = PasteToolkit.paste((ChatDraft) screen, io.github.kituin.chatimage.client.ChatImageClient.CONFIG);
        if (pasteImage == null) return;
        cir.setReturnValue(pasteImage);
    }
}
