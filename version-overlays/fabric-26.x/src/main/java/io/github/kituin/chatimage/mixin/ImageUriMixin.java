package io.github.kituin.chatimage.mixin;

import io.github.kituin.ChatImageCode.ChatImageCodeTool;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;

import java.util.regex.Pattern;

@Mixin(value = ChatImageCodeTool.class, remap = false)
public class ImageUriMixin {
    // 0.12.2 otherwise recognizes only the substring following the host colon.
    // Keep the original extension/query rules and support absolute file URIs.
    @Unique
    private static final Pattern chatimage$imageUri = Pattern.compile(
            "(?:(?:https?://)?(?:[\\w-]+(?:\\.[\\w-]+)*|\\[[\\da-fA-F:]+\\])(?::\\d{1,5})?|file://)"
                    + "(?:/[^\\s]*)?\\.(?:png!thumbnail|bmp|png|jpe?g|gif|ico)(?:\\?[a-zA-Z0-9_&=+-]+)?");

    @Redirect(method = "checkImageUri", at = @At(value = "FIELD",
            target = "Lio/github/kituin/ChatImageCode/ChatImageCodeTool;uriPattern:Ljava/util/regex/Pattern;"))
    private static Pattern chatimage$matchImageUri() {
        return chatimage$imageUri;
    }
}
