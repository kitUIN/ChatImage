// ONLY < fabric-26.1
// RENAME ChatImageClientAdapter.java
package io.github.kituin.chatimage.integration;

import com.mojang.blaze3d.systems.RenderSystem;
import io.github.kituin.ChatImageCode.ChatImageFrame;
import io.github.kituin.ChatImageCode.IClientAdapter;
// IF < fabric-1.20
//import io.github.kituin.chatimage.mixin.TextureManagerAccessor;
//import #AbstractTexture#;
// END IF
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.texture.NativeImage;
// IF < fabric-1.21.5
//import net.minecraft.client.texture.NativeImageBackedTexture;
// END IF
import net.minecraft.client.texture.TextureManager;
import #Component#;
import net.minecraft.util.Identifier;

import java.awt.image.BufferedImage;
import java.io.File;
import java.io.IOException;
import java.io.InputStream;

import static #kituin$ChatImageConfig#;
import static io.github.kituin.chatimage.client.ChatImageClient.MOD_ID;
import static io.github.kituin.chatimage.tool.SimpleUtil.createTranslatableComponent;

public class ChatImageClientAdapter implements IClientAdapter {
// IF >= fabric-1.21.4
//    private static long nextTextureId;
// END IF

    @Override
    public int getTimeOut() {
        return CONFIG.timeout;
    }

    @Override
    public ChatImageFrame.TextureReader<Identifier> loadTexture(InputStream image) throws IOException {
        return upload(NativeImage.read(image));
    }

    @Override
    public ChatImageFrame.TextureReader<Identifier> loadTexture(BufferedImage image) throws IOException {
        return upload(TextureUpload.pixels(image));
    }

    private ChatImageFrame.TextureReader<Identifier> upload(NativeImage image) throws IOException {
        MinecraftClient client = MinecraftClient.getInstance();
        return TextureUpload.register(image, client, () -> new NativeImageBackedTexture(image), texture -> {
            TextureManager manager = client.getTextureManager();
// IF >= fabric-1.21.4
//            Identifier id = Identifier.of(MOD_ID, "dynamic/" + ++nextTextureId);
//            manager.registerTexture(id, texture);
//            return id;
// ELSE
//            return manager.registerDynamicTexture(MOD_ID + "/chatimage", texture);
// END IF
        });
    }

    @Override
    public boolean supportsTextureRelease() {
        return true;
    }

    @Override
    public void scheduleTextureRelease(Runnable task) {
        MinecraftClient client = MinecraftClient.getInstance();
        if (RenderSystem.isOnRenderThread() && !client.isRunning()) task.run();
        else client.send(task);
    }

    @Override
    public void releaseTexture(Object id) {
        if (!(id instanceof Identifier)) return;
        if (!RenderSystem.isOnRenderThread()) {
            scheduleTextureRelease(() -> releaseTexture(id));
            return;
        }
        TextureManager manager = MinecraftClient.getInstance().getTextureManager();
// IF < fabric-1.20
//        AbstractTexture texture = ((TextureManagerAccessor) manager).chatimage$getTextures().remove(id);
//        if (texture != null) texture.close();
// ELSE
//        manager.destroyTexture((Identifier) id);
// END IF
    }

    @Override
    public void uploadNotice(String key) {
        if (MinecraftClient.getInstance().player != null) {
            MinecraftClient.getInstance().player.sendMessage(createTranslatableComponent(key), false);
        }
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
    public Text getProcessMessage(int i) {
        return createTranslatableComponent("process.chatimage.message", i);
    }
}
