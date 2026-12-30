package chatimage.tests.input;

import chatimage.tests.ChatImageInput;
import com.mojang.blaze3d.platform.ClipboardManager;
import io.github.kituin.chatimage.paste.WindowsPasteCompat;
import java.awt.Toolkit;
import java.awt.datatransfer.Clipboard;
import org.lwjgl.glfw.GLFWErrorCallbackI;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.Redirect;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

// Replace only the two external sources. Keep KeyboardHandler's return injection,
// WindowsPasteCompat's flavor dispatch, the bitmap encoder and EditBox insertion intact.
@Mixin(value = ClipboardManager.class, remap = false)
abstract class ChatImageInputVanilla implements ChatImageInput.Isolated {
    @Inject(method = "m_83995_", at = @At("HEAD"), cancellable = true)
    private void inputText(long window, GLFWErrorCallbackI errors, CallbackInfoReturnable<String> cir) {
        cir.setReturnValue(ChatImageInput.vanillaSource());
    }
}

@Mixin(value = WindowsPasteCompat.class, remap = false)
abstract class ChatImageInputAwt implements ChatImageInput.Isolated {
    @Redirect(method = "doPaste", at = @At(value = "INVOKE",
            target = "Ljava/awt/Toolkit;getSystemClipboard()Ljava/awt/datatransfer/Clipboard;"))
    private Clipboard inputImage(Toolkit toolkit) {
        return ChatImageInput.imageSource();
    }
}
