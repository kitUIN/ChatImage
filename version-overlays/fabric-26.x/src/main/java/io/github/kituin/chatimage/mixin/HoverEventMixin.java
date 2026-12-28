package io.github.kituin.chatimage.mixin;

import com.llamalad7.mixinextras.injector.ModifyExpressionValue;
import com.mojang.serialization.Codec;
import io.github.kituin.chatimage.tool.ChatImageStyle;
import net.minecraft.network.chat.HoverEvent;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;

@Mixin(HoverEvent.class)
public interface HoverEventMixin {
    @ModifyExpressionValue(method = "<clinit>", at = @At(value = "INVOKE",
            target = "Lcom/mojang/serialization/Codec;dispatch(Ljava/lang/String;Ljava/util/function/Function;Ljava/util/function/Function;)Lcom/mojang/serialization/Codec;"))
    private static Codec<HoverEvent> chatimage$readImageAction(Codec<HoverEvent> vanilla) {
        return ChatImageStyle.withImageAction(vanilla);
    }
}
