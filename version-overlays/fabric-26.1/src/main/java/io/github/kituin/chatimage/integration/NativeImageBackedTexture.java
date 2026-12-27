package io.github.kituin.chatimage.integration;

import com.mojang.blaze3d.platform.NativeImage;
import net.minecraft.client.renderer.texture.DynamicTexture;

/** Created on the render thread by ChatImageClientAdapter. */
public class NativeImageBackedTexture extends DynamicTexture {
    public NativeImageBackedTexture(NativeImage image) {
        super(() -> "ChatImage", image);
    }
}
