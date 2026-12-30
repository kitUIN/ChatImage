package io.github.kituin.chatimage.mixin;

import io.github.kituin.chatimage.client.ChatImageClient;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.client.Minecraft;
import net.minecraft.client.MouseHandler;
import net.minecraft.client.gui.screens.ChatScreen;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

import java.util.List;

@Environment(EnvType.CLIENT)
@Mixin(MouseHandler.class)
public class FileDragMixin {

    @Shadow
    @Final
    private Minecraft minecraft;

    @Inject(at = @At("RETURN"), method = "onDrop")
    private void onFilesDropped(long window, List<String> paths, CallbackInfo ci) {
        if (this.minecraft.gui.screen() instanceof ChatScreen &&
                this.minecraft.level != null && ChatImageClient.CONFIG.dragImage) {
            String draft = io.github.kituin.chatimage.paste.PasteToolkit.formatNames(paths, ChatImageClient.CONFIG.dragUseCicode);
            if (!draft.isEmpty()) ((io.github.kituin.chatimage.paste.ChatDraft) this.minecraft.gui.screen()).chatimage$insert(draft);
        }
    }
}
