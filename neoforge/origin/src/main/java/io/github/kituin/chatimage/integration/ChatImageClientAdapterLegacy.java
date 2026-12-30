// ONLY < neoforge-26.1
// RENAME ChatImageClientAdapter.java
package io.github.kituin.chatimage.integration;

import com.mojang.blaze3d.platform.NativeImage;
import com.mojang.blaze3d.systems.RenderSystem;
import io.github.kituin.ChatImageCode.ChatImageFrame;
import io.github.kituin.ChatImageCode.IClientAdapter;
import net.minecraft.client.Minecraft;
// IF < neoforge-1.21.5
//import net.minecraft.client.renderer.texture.DynamicTexture;
// END IF
import net.minecraft.client.renderer.texture.TextureManager;
import #Component#;
import net.minecraft.resources.ResourceLocation;

import java.awt.image.BufferedImage;
import java.io.File;
import java.io.IOException;
import java.io.InputStream;

import static io.github.kituin.chatimage.ChatImage.MOD_ID;

public class ChatImageClientAdapter implements IClientAdapter {
// IF >= neoforge-1.21.4
//    private static long nextTextureId;
// END IF

    @Override
    public int getTimeOut() {
        return #kituin$ChatImageConfig#.timeout;
    }

    @Override
    public ChatImageFrame.TextureReader<ResourceLocation> loadTexture(InputStream image) throws IOException {
        return upload(NativeImage.read(image));
    }

    @Override
    public ChatImageFrame.TextureReader<ResourceLocation> loadTexture(BufferedImage image) throws IOException {
        return upload(TextureUpload.pixels(image));
    }

    private ChatImageFrame.TextureReader<ResourceLocation> upload(NativeImage image) throws IOException {
        Minecraft client = Minecraft.getInstance();
        return TextureUpload.register(image, client, () -> new DynamicTexture(image), texture -> {
            TextureManager manager = client.getTextureManager();
// IF >= neoforge-1.21.4
//            ResourceLocation id = #ResourceLocationfromNamespaceAndPath#(MOD_ID, "dynamic/" + ++nextTextureId);
//            manager.register(id, texture);
//            return id;
// ELSE
//            return manager.register(MOD_ID + "/chatimage", texture);
// END IF
        });
    }

    @Override
    public boolean supportsTextureRelease() {
        return true;
    }

    @Override
    public void scheduleTextureRelease(Runnable task) {
        Minecraft client = Minecraft.getInstance();
        if (RenderSystem.isOnRenderThread() && !client.isRunning()) task.run();
// IF >= neoforge-1.21.2
//        else client.schedule(task);
// ELSE
//        else client.tell(task);
// END IF
    }

    @Override
    public void releaseTexture(Object id) {
        if (!(id instanceof ResourceLocation)) return;
        if (!RenderSystem.isOnRenderThread()) {
            scheduleTextureRelease(() -> releaseTexture(id));
            return;
        }
        Minecraft.getInstance().getTextureManager().release((ResourceLocation) id);
    }

    @Override
    public void uploadNotice(String key) {
        if (Minecraft.getInstance().player != null) {
            Minecraft.getInstance().gui.getChat().addMessage(Component.translatable(key));
        }
    }

    @Override
    public void checkCachePath() {
        File folder = new File(#kituin$ChatImageConfig#.cachePath);
        if (!folder.exists()) {
            folder.mkdirs();
        }
    }

    @Override
    public int getMaxFileSize() {
        return #kituin$ChatImageConfig#.MaxFileSize;
    }

    @Override
    public Component getProcessMessage(int i) {
        return Component.translatable("process.chatimage.message", i);
    }
}
