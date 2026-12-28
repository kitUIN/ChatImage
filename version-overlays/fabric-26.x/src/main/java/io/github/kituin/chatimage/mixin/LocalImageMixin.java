package io.github.kituin.chatimage.mixin;

import io.github.kituin.chatimage.tool.ChatImageStyle;
import io.github.kituin.chatimage.tool.LocalImageAccess;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;

import java.io.File;

/**
 * 拦截 ChatImageCode 的本地文件存在性检查，仅放行用户显式授权的本地图片。
 *
 * @author kitUIN
 */
@Mixin(value = io.github.kituin.ChatImageCode.ChatImageCode.class, remap = false)
public class LocalImageMixin implements ChatImageStyle.OriginalUrl {

    @Shadow
    private String url;

    @Override
    public String chatimage$originalUrl() {
        return this.url;
    }

    @Redirect(
            method = "ClientLoadImage()V",
            at = @At(value = "INVOKE", target = "Ljava/io/File;exists()Z"),
            require = 1
    )
    private boolean chatimage$localFile(File file) {
        return LocalImageAccess.consume(file) && file.isFile();
    }
}
