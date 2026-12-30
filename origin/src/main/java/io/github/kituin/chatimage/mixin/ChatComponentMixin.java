// ONLY < *-26.1
package io.github.kituin.chatimage.mixin;

import io.github.kituin.chatimage.message.MinecraftMessages;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.ModifyArg;

@Mixin(#ChatComponent#.class)
public class #kituin$ChatComponentMixinClass# {
    // History and subsequent reflows must keep the original, undecorated component.
    @ModifyArg(method = "#kituin$chatLayoutMethod#",
            at = @At(value = "INVOKE", target = "#kituin$wrapComponents#"), index = 0)
    private #FormattedText# chatimage$decorate(#FormattedText# message) {
        if (!(message instanceof #Component#)) return message;
        return MinecraftMessages.replace((#Component#) message, #kituin$ChatImageConfig#);
    }
}