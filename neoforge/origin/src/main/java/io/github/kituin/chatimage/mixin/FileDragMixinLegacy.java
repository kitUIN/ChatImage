// ONLY < neoforge-26.1
// RENAME FileDragMixin.java
package io.github.kituin.chatimage.mixin;

import io.github.kituin.chatimage.ChatImage;
import net.minecraft.client.Minecraft;
import net.minecraft.client.MouseHandler;
import #ChatScreen#;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

import java.nio.file.Path;
import java.util.List;

@Mixin(MouseHandler.class)
public class FileDragMixin {

    @Shadow
    @Final
    private Minecraft minecraft;

    @Inject(at = @At("RETURN"), method = "onDrop")
    private void onFilesDropped(long window, List<Path> paths,
// IF >= neoforge-1.21.0
//int p_350707_,
// END IF
                                CallbackInfo ci) {
        if (this.#kituin$clientCurrentScreen# != null &&
                this.#kituin$clientCurrentScreen# instanceof ChatScreen &&
                ChatImage.CONFIG.dragImage &&
                this.minecraft.player != null) {
            String draft = io.github.kituin.chatimage.paste.PasteToolkit.format(paths, ChatImage.CONFIG.dragUseCicode);
            if (!draft.isEmpty()) ((io.github.kituin.chatimage.paste.ChatDraft) this.#kituin$clientCurrentScreen#).chatimage$insert(draft);
        }
    }
}
