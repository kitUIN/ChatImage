// ONLY >= fabric-26.1
package io.github.kituin.chatimage.integration;

import com.mojang.blaze3d.platform.NativeImage;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.client.renderer.texture.DynamicTexture;
import org.jetbrains.annotations.Nullable;

/**
 * 26.1+ (Mojmap) 起官方 {@link DynamicTexture} 已支持直接由 {@link NativeImage} 构造并自动上传,
 * 无需再自行操作 GPU 纹理对象, 因此这里只做一层薄封装以保持上层调用不变.
 *
 * @author kitUIN
 */
@Environment(EnvType.CLIENT)
class NativeImageBackedTexture extends DynamicTexture {

    public NativeImageBackedTexture(NativeImage image) {
        super(() -> "chatimage-dynamic", image);
    }

    @Nullable
    public NativeImage getImage() {
        return this.getPixels();
    }
}
