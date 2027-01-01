// ONLY >= fabric-26.1 || >= neoforge-1.21.11
// RENAME BookViewScreenMixin.java
package io.github.kituin.chatimage.mixin;

import io.github.kituin.chatimage.tool.PreviewClicks;
import net.minecraft.client.gui.ActiveTextCollector;
import net.minecraft.client.gui.screens.inventory.BookViewScreen;
import net.minecraft.client.input.MouseButtonEvent;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(BookViewScreen.class)
public abstract class BookViewScreenMixin {
    @Shadow protected abstract void visitText(ActiveTextCollector collector, boolean click);

    // The left-button API and button numbering change across 26.x. Let the
    // book filter the click before it starts its own text hit test.
    @Inject(method = "mouseClicked", at = @At(value = "NEW",
            target = "Lnet/minecraft/client/gui/ActiveTextCollector$ClickableStyleFinder;"), cancellable = true)
    private void chatimage$bookClick(MouseButtonEvent event, boolean doubleClick, CallbackInfoReturnable<Boolean> ci) {
        var finder = PreviewClicks.bookHitTest((int) event.x(), (int) event.y());
        visitText(finder, true);
        if (PreviewClicks.handle(finder.result(), (BookViewScreen) (Object) this)) ci.setReturnValue(true);
    }
}
