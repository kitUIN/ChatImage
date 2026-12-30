package io.github.kituin.chatimage.mixin;

import io.github.kituin.chatimage.message.MinecraftMessages;
import net.minecraft.client.multiplayer.chat.GuiMessage;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.FormattedText;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.ModifyArg;

import static io.github.kituin.chatimage.client.ChatImageClient.CONFIG;

@Mixin(GuiMessage.class)
public class ChatComponentMixin {
    // Only the line splitter sees the decorated component, including on reflow.
    @ModifyArg(method = "splitLines(Lnet/minecraft/client/gui/Font;I)Ljava/util/List;",
            at = @At(value = "INVOKE", target = "Lnet/minecraft/client/gui/components/ComponentRenderUtils;wrapComponents(Lnet/minecraft/network/chat/FormattedText;ILnet/minecraft/client/gui/Font;)Ljava/util/List;"),
            index = 0)
    private FormattedText chatimage$decorate(FormattedText message) {
        return message instanceof Component component ? MinecraftMessages.replace(component, CONFIG) : message;
    }
}
