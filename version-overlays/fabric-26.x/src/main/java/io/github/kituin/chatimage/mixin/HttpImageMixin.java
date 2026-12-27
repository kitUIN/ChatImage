package io.github.kituin.chatimage.mixin;

import chatimage.okhttp3.OkHttpClient;
import io.github.kituin.ChatImageCode.HttpImageHandler;
import io.github.kituin.chatimage.tool.ImageRequests;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;

@Mixin(value = HttpImageHandler.class, remap = false)
public class HttpImageMixin {
    @Redirect(method = "request(Ljava/lang/String;)Z", at = @At(value = "INVOKE",
            target = "Lchatimage/okhttp3/OkHttpClient$Builder;build()Lchatimage/okhttp3/OkHttpClient;"))
    private static OkHttpClient chatimage$createClient(OkHttpClient.Builder builder) {
        return builder.dispatcher(ImageRequests.DISPATCHER).build();
    }
}
