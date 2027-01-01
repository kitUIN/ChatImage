package io.github.kituin.chatimage.mixin;

import io.github.kituin.chatimage.integration.ClientRuntime;
import io.github.kituin.chatimage.paste.DraftController;
import io.github.kituin.chatimage.tool.SimpleUtil;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** Keep the native action bar visible only while the current chat draft can be cancelled. */
// IF >= *-26.2
//@Mixin(net.minecraft.client.gui.Hud.class)
// ELSE IF < fabric-26.1
//@Mixin(net.minecraft.client.gui.hud.InGameHud.class)
// ELSE IF forge-1.16.5
//@Mixin(net.minecraft.client.gui.IngameGui.class)
// ELSE
//@Mixin(net.minecraft.client.gui.Gui.class)
// END IF
public abstract class UploadOverlayMixin {
    @Shadow public abstract void setOverlayMessage(#Component# message, boolean animated);
// IF < fabric-26.1
//    @Shadow private #Component# overlayMessage;
//    @Shadow private int overlayRemaining;
// ELSE
//    @Shadow private #Component# overlayMessageString;
//    @Shadow private int overlayMessageTime;
// END IF
    @Unique private #Component# chatimage$uploadMessage;

    @Inject(method = "tick()V", at = @At("TAIL"))
    private void chatimage$updateUpload(CallbackInfo ci) {
        DraftController draft = ClientRuntime.currentDraft();
        boolean active = draft != null && draft.isUploading();
        if (!active && chatimage$uploadMessage == null) return;

// IF < fabric-26.1
//        boolean owned = overlayMessage == chatimage$uploadMessage;
// ELSE
//        boolean owned = overlayMessageString == chatimage$uploadMessage;
// END IF
        if (active && (chatimage$uploadMessage == null || !owned)) {
            chatimage$uploadMessage = SimpleUtil.createTranslatableComponent("upload_started.chatimage.message");
            setOverlayMessage(chatimage$uploadMessage, false);
            return;
        }
        // Refresh the timer without re-announcing the message. Never clear another sender's text.
        if (owned) {
// IF < fabric-26.1
//            overlayRemaining = active ? 60 : 0;
// ELSE
//            overlayMessageTime = active ? 60 : 0;
// END IF
        }
        if (!active) chatimage$uploadMessage = null;
    }
}
