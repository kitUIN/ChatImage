package io.github.kituin.chatimage.mixin;

import io.github.kituin.chatimage.message.MinecraftMessages;
// IF >= *-26.1 || neoforge-1.21.11
// IF neoforge-1.21.11
//import net.minecraft.client.GuiMessage;
// ELSE
//import net.minecraft.client.multiplayer.chat.GuiMessage;
// END IF
//import net.minecraft.network.chat.Component;
//import net.minecraft.network.chat.FormattedText;
// END IF
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.ModifyArg;

// IF >= *-26.1 || neoforge-1.21.11
//import static #kituin$ChatImageConfig#;
//
//@Mixin(GuiMessage.class)
//public class ChatComponentMixin {
//    // Only the line splitter sees the decorated component, including on reflow.
//    @ModifyArg(method = "splitLines(Lnet/minecraft/client/gui/Font;I)Ljava/util/List;",
//            at = @At(value = "INVOKE", target = "Lnet/minecraft/client/gui/components/ComponentRenderUtils;wrapComponents(Lnet/minecraft/network/chat/FormattedText;ILnet/minecraft/client/gui/Font;)Ljava/util/List;"),
//            index = 0)
//    private FormattedText chatimage$decorate(FormattedText message) {
//        return message instanceof Component component ? MinecraftMessages.replace(component, CONFIG) : message;
//    }
// ELSE
//@Mixin(#ChatComponent#.class)
//public class #kituin$ChatComponentMixinClass# {
//    // History and subsequent reflows must keep the original, undecorated component.
//    @ModifyArg(method = "#kituin$chatLayoutMethod#",
//            at = @At(value = "INVOKE", target = "#kituin$wrapComponents#"), index = 0)
//    private #FormattedText# chatimage$decorate(#FormattedText# message) {
//        if (!(message instanceof #Component#)) return message;
//        return MinecraftMessages.replace((#Component#) message, #kituin$ChatImageConfig#);
//    }
// END IF
}
