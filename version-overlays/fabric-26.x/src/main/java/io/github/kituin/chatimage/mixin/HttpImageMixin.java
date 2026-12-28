package io.github.kituin.chatimage.mixin;

import chatimage.okhttp3.OkHttpClient;
import io.github.kituin.ChatImageCode.HttpImageHandler;
import io.github.kituin.chatimage.tool.ImageRequests;
import io.github.kituin.chatimage.tool.ImageTransfers;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;

@Mixin(value = HttpImageHandler.class, remap = false)
public class HttpImageMixin {
    // 0.12.2 checks for a texture ID on every hover frame, including failed decodes.
    // Treat a duplicate as already handled so the decoder retains the original error.
    @Inject(method = "request(Ljava/lang/String;)Z", at = @At("HEAD"), cancellable = true)
    private static void chatimage$coalesceRequests(String url, CallbackInfoReturnable<Boolean> result) {
        if (url != null && !ImageTransfers.begin(url)) {
            result.setReturnValue(true);
        }
    }

    @Redirect(method = "request(Ljava/lang/String;)Z", at = @At(value = "INVOKE",
            target = "Lchatimage/okhttp3/OkHttpClient$Builder;build()Lchatimage/okhttp3/OkHttpClient;"))
    private static OkHttpClient chatimage$createClient(OkHttpClient.Builder builder) {
        return builder.dispatcher(ImageRequests.DISPATCHER).build();
    }
}
