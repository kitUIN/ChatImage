// ONLY < neoforge-1.21.6
// RENAME BookViewScreenMixin.java
package io.github.kituin.chatimage.mixin;

import io.github.kituin.chatimage.tool.PreviewClicks;
import net.minecraft.client.gui.screens.inventory.BookViewScreen;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(BookViewScreen.class)
public abstract class BookViewScreenMixin {
    @Inject(at = @At("HEAD"), method = "handleComponentClicked", cancellable = true)
    private void chatimage$bookClick(#Style# style, CallbackInfoReturnable<Boolean> cir) {
        if (PreviewClicks.handle(style, (BookViewScreen) (Object) this)) cir.setReturnValue(true);
    }
}
