// ONLY >= fabric-26.1 || >= neoforge-26.1
// RENAME FileDragMixin.java
package io.github.kituin.chatimage.mixin;

import io.github.kituin.chatimage.client.ChatImageClient;
import io.github.kituin.chatimage.paste.ChatDraft;
import io.github.kituin.chatimage.paste.PasteToolkit;
import io.github.kituin.chatimage.tool.SimpleUtil;
// IF >= fabric-26.1
//import net.fabricmc.api.EnvType;
//import net.fabricmc.api.Environment;
// END IF
import net.minecraft.client.Minecraft;
import net.minecraft.client.MouseHandler;
import net.minecraft.client.gui.screens.ChatScreen;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

// IF < *-26.3
//import java.nio.file.Path;
// END IF
import java.util.List;

// IF >= fabric-26.1
//@Environment(EnvType.CLIENT)
// END IF
@Mixin(MouseHandler.class)
public class FileDragMixin {

    @Shadow
    @Final
    private Minecraft minecraft;

    @Inject(at = @At("RETURN"), method = "onDrop")
// IF >= *-26.4
//    private void onFilesDropped(List<String> paths, CallbackInfo ci) {
// ELSE IF >= *-26.3
//    private void onFilesDropped(long window, List<String> paths, CallbackInfo ci) {
// ELSE
//    private void onFilesDropped(long window, List<Path> paths, int invalidFilesCount, CallbackInfo ci) {
// END IF
        if (SimpleUtil.getScreen(minecraft) instanceof ChatScreen screen &&
                minecraft.level != null && ChatImageClient.CONFIG.dragImage) {
// IF >= *-26.3
//            String draft = PasteToolkit.formatNames(paths, ChatImageClient.CONFIG.dragUseCicode);
// ELSE
//            String draft = PasteToolkit.format(paths, ChatImageClient.CONFIG.dragUseCicode);
// END IF
            if (!draft.isEmpty()) ((ChatDraft) screen).chatimage$insert(draft);
        }
    }
}
