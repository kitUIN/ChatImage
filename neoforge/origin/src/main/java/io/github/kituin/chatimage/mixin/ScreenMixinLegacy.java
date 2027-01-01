// ONLY < neoforge-26.1
// RENAME ScreenMixin.java
package io.github.kituin.chatimage.mixin;

import io.github.kituin.chatimage.tool.PreviewClicks;
import net.minecraft.client.gui.screens.Screen;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

// IF >= neoforge-1.21.11
//@Mixin(#ChatScreen#.class)
// ELSE
//@Mixin(Screen.class)
// END IF
public abstract class ScreenMixin {
    @Inject(at = @At("HEAD"), method = "handleComponentClicked", cancellable = true)
// IF >= neoforge-1.21.11
//    private void chatimage$click(#Style# style, boolean insertion, CallbackInfoReturnable<Boolean> cir) {
//        if (insertion) return;
// ELSE
//    private void chatimage$click(#Style# style, CallbackInfoReturnable<Boolean> cir) {
// END IF
// IF < neoforge-1.21.6
//        // BookViewScreen checks the same style before forwarding a click to super.
//        if ((Object) this instanceof net.minecraft.client.gui.screens.inventory.BookViewScreen) return;
// END IF
        if (PreviewClicks.handle(style, (Screen) (Object) this)) cir.setReturnValue(true);
    }
}
