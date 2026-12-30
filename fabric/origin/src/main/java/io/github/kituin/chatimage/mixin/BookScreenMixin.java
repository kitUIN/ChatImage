// ONLY <= fabric-1.21.5
package io.github.kituin.chatimage.mixin;

import io.github.kituin.chatimage.tool.PreviewClicks;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.client.gui.screen.Screen;
import net.minecraft.client.gui.screen.ingame.BookScreen;
import #Style#;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Environment(EnvType.CLIENT)
@Mixin(BookScreen.class)
public abstract class BookScreenMixin {
    @Inject(at = @At("HEAD"), method = "handleTextClick", cancellable = true)
    private void chatimage$bookClick(Style style, CallbackInfoReturnable<Boolean> cir) {
        if (PreviewClicks.handle(style, (Screen) (Object) this)) cir.setReturnValue(true);
    }
}