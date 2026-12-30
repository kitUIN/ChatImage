// ONLY >= neoforge-1.21.5 && < neoforge-26.1
package io.github.kituin.chatimage.integration;

import com.mojang.blaze3d.platform.NativeImage;

/** The adapter constructs this on the render thread. Vanilla owns upload and cleanup. */
public class DynamicTexture extends net.minecraft.client.renderer.texture.DynamicTexture {
    public DynamicTexture(NativeImage image) {
        super(() -> "ChatImage", image);
    }
}
