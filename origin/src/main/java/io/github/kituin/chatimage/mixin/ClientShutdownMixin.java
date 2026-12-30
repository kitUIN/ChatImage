// ONLY >= fabric-26.1 || >= neoforge-26.1
package io.github.kituin.chatimage.mixin;

import io.github.kituin.ChatImageCode.ClientStorage;
import io.github.kituin.chatimage.tool.ChatImageStyle;
import net.minecraft.client.Minecraft;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(Minecraft.class)
public class ClientShutdownMixin {
    @Inject(method = "close()V", at = @At("HEAD"))
    private void chatimage$stopRequests(CallbackInfo ci) {
        ChatImageStyle.clearHover();
        ClientStorage.clear();
    }
}
