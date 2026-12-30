// ONLY >= fabric-26.4 || >= neoforge-26.4
// RENAME NativeImageBackedTexture.java
package io.github.kituin.chatimage.integration;

import com.mojang.blaze3d.platform.NativeImage;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.texture.ExternalTextureProvider;
import net.minecraft.client.renderer.texture.TextureResources;
import net.minecraft.resources.Identifier;

import java.util.HashMap;
import java.util.Map;

/** All methods run on the render thread. ExternalTextureProvider does not own its GPU resources. */
public final class NativeImageBackedTexture implements AutoCloseable {
    private static final Map<Identifier, NativeImageBackedTexture> REGISTERED = new HashMap<>();
    private final TextureResources resources;

    public NativeImageBackedTexture(NativeImage image) {
        try (image) {
            resources = TextureResources.from2dImage(() -> "chatimage_dynamic", image);
        }
    }

    public static void register(Identifier id, NativeImageBackedTexture texture) {
        Minecraft.getInstance().getTextureManager().registerProvider(id, new ExternalTextureProvider(texture.resources));
        REGISTERED.put(id, texture);
    }

    public static void release(Identifier id) {
        NativeImageBackedTexture texture = REGISTERED.remove(id);
        if (texture == null) return;
        try {
            Minecraft.getInstance().getTextureManager().release(id);
        } finally {
            texture.close();
        }
    }

    @Override
    public void close() {
        resources.close();
    }
}
