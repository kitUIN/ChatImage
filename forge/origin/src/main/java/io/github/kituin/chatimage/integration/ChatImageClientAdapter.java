package io.github.kituin.chatimage.integration;

import com.mojang.blaze3d.systems.RenderSystem;
import io.github.kituin.ChatImageCode.ChatImageFrame;
import io.github.kituin.ChatImageCode.IClientAdapter;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.texture.DynamicTexture;
import net.minecraft.client.renderer.texture.TextureManager;
import #NativeImage#;
import #ResourceLocation#;

import java.awt.image.BufferedImage;
import java.io.File;
import java.io.IOException;
import java.io.InputStream;
// IF < forge-1.20
//import java.util.HashMap;
//import java.util.Map;
// END IF

import static #kituin$ChatImageConfig#;
import static io.github.kituin.chatimage.ChatImage.MOD_ID;
import static io.github.kituin.chatimage.tool.SimpleUtil.createTranslatableComponent;

public class ChatImageClientAdapter implements IClientAdapter {
// IF < forge-1.20
//    // TextureManager.release on these versions removes the entry and GL name only.
//    private final Map<ResourceLocation, NativeImage> legacyPixels = new HashMap<>();
// END IF

    @Override
    public int getTimeOut() {
        return CONFIG.timeout;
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
            ResourceLocation id = client.getTextureManager().register(MOD_ID + "/chatimage", texture);
// IF < forge-1.20
//            legacyPixels.put(id, image);
// END IF
            return id;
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
        else client.tell(task);
    }

    @Override
    public void releaseTexture(Object id) {
        if (!(id instanceof ResourceLocation)) return;
        if (!RenderSystem.isOnRenderThread()) {
            scheduleTextureRelease(() -> releaseTexture(id));
            return;
        }
        TextureManager manager = Minecraft.getInstance().getTextureManager();
// IF < forge-1.20
//        NativeImage image = legacyPixels.remove(id);
//        if (image == null) return;
//        try {
//            manager.release((ResourceLocation) id);
//        } finally {
//            image.close();
//        }
// ELSE
//        manager.release((ResourceLocation) id);
// END IF
    }

    @Override
    public void uploadNotice(String key) {
        Minecraft.getInstance().gui.getChat().addMessage(createTranslatableComponent(key));
    }

    @Override
    public void checkCachePath() {
        File folder = new File(CONFIG.cachePath);
        if (!folder.exists()) {
            folder.mkdirs();
        }
    }

    @Override
    public int getMaxFileSize() {
        return CONFIG.MaxFileSize;
    }

    @Override
    public #MutableComponent# getProcessMessage(int i) {
        return createTranslatableComponent("process.chatimage.message", i);
    }
}