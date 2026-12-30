// ONLY (>= fabric-26.1 || >= neoforge-26.1) && < *-26.4
// RENAME NativeImageBackedTexture.java
package io.github.kituin.chatimage.integration;

import com.mojang.blaze3d.platform.NativeImage;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.texture.DynamicTexture;
import net.minecraft.resources.Identifier;

/** Created on the render thread by ChatImageClientAdapter. */
public class NativeImageBackedTexture extends DynamicTexture {
    public NativeImageBackedTexture(NativeImage image) {
        super(() -> "ChatImage", image);
    }

    public static void register(Identifier id, NativeImageBackedTexture texture) {
        Minecraft.getInstance().getTextureManager().register(id, texture);
    }

    public static void release(Identifier id) {
        Minecraft.getInstance().getTextureManager().release(id);
    }
}
