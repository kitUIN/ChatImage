// ONLY <= fabric-1.21.5 || fabric-1.21.11
package io.github.kituin.chatimage.mixin;

import io.github.kituin.chatimage.tool.PreviewClicks;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
// IF fabric-1.21.11
//import net.minecraft.client.font.DrawnTextConsumer;
//import net.minecraft.client.gui.Click;
//import org.spongepowered.asm.mixin.Shadow;
// END IF
import #Screen#;
import net.minecraft.client.gui.screen.ingame.BookScreen;
import #Style#;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Environment(EnvType.CLIENT)
@Mixin(BookScreen.class)
public abstract class BookScreenMixin {
// IF fabric-1.21.11
//    @Shadow protected abstract void render(DrawnTextConsumer consumer, boolean click);
//
//    @Inject(method = "mouseClicked", at = @At(value = "NEW",
//            target = "Lnet/minecraft/client/font/DrawnTextConsumer$ClickHandler;"), cancellable = true)
//    private void chatimage$bookClick(Click click, boolean doubleClick, CallbackInfoReturnable<Boolean> cir) {
//        var finder = PreviewClicks.bookHitTest((int) click.x(), (int) click.y());
//        render(finder, true);
//        Style style = finder.getStyle();
// ELSE
//    @Inject(at = @At("HEAD"), method = "handleTextClick", cancellable = true)
//    private void chatimage$bookClick(Style style, CallbackInfoReturnable<Boolean> cir) {
// END IF
        if (PreviewClicks.handle(style, (Screen) (Object) this)) cir.setReturnValue(true);
    }
}