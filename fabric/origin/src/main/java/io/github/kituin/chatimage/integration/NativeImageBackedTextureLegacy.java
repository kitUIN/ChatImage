// ONLY >= fabric-1.21.5 && < fabric-26.1
// RENAME NativeImageBackedTexture.java
package io.github.kituin.chatimage.integration;

import net.minecraft.client.texture.NativeImage;

/** The adapter constructs this on the render thread. Vanilla owns upload and cleanup. */
public class NativeImageBackedTexture extends net.minecraft.client.texture.NativeImageBackedTexture {
    public NativeImageBackedTexture(NativeImage image) {
        super(() -> "ChatImage", image);
    }
}
