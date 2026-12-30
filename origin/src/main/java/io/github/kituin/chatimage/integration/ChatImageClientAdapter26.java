// ONLY >= fabric-26.1 || >= neoforge-26.1
// RENAME ChatImageClientAdapter.java
package io.github.kituin.chatimage.integration;

import com.mojang.blaze3d.platform.NativeImage;
import com.mojang.blaze3d.systems.RenderSystem;
import io.github.kituin.ChatImageCode.ChatImageFrame;
import io.github.kituin.ChatImageCode.IClientAdapter;
import net.minecraft.client.Minecraft;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;

import java.awt.image.BufferedImage;
import java.io.File;
import java.io.IOException;
import java.io.InputStream;
import java.util.concurrent.CompletableFuture;

import static io.github.kituin.chatimage.client.ChatImageClient.CONFIG;
import static io.github.kituin.chatimage.client.ChatImageClient.MOD_ID;
import static io.github.kituin.chatimage.tool.SimpleUtil.createTranslatableComponent;

public class ChatImageClientAdapter implements IClientAdapter {
    private static long nextTextureId;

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
        int width = image.getWidth();
        int height = image.getHeight();
        int[] row = new int[width];
        NativeImage pixels = new NativeImage(width, height, false);
        try {
            for (int y = 0; y < height; y++) {
                image.getRGB(0, y, width, 1, row, 0, width);
                for (int x = 0; x < width; x++) {
                    pixels.setPixel(x, y, row[x]);
                }
            }
        } catch (RuntimeException | Error failure) {
            pixels.close();
            throw failure;
        }
        return upload(pixels);
    }

    private ChatImageFrame.TextureReader<Identifier> upload(NativeImage image) throws IOException {
        int width = image.getWidth();
        int height = image.getHeight();
        try {
            Identifier id = RenderSystem.isOnRenderThread() ? registerTexture(image)
                    : CompletableFuture.supplyAsync(() -> registerTexture(image), Minecraft.getInstance()).join();
            return new ChatImageFrame.TextureReader<>(id, width, height);
        } catch (RuntimeException failure) {
            image.close();
            throw new IOException("Could not register chat image texture", failure);
        }
    }

    private Identifier registerTexture(NativeImage image) {
        Identifier id = Identifier.fromNamespaceAndPath(MOD_ID, "dynamic/" + ++nextTextureId);
        NativeImageBackedTexture texture = new NativeImageBackedTexture(image);
        try {
            NativeImageBackedTexture.register(id, texture);
            return id;
        } catch (RuntimeException | Error failure) {
            texture.close();
            throw failure;
        }
    }

    @Override
    public boolean supportsTextureRelease() {
        return true;
    }

    @Override
    public void scheduleTextureRelease(Runnable task) {
        Minecraft client = Minecraft.getInstance();
        if (RenderSystem.isOnRenderThread() && !client.isRunning()) task.run();
        else client.schedule(task);
    }

    @Override
    public void releaseTexture(Object id) {
        if (!(id instanceof Identifier identifier)) return;
        if (RenderSystem.isOnRenderThread()) NativeImageBackedTexture.release(identifier);
        else scheduleTextureRelease(() -> NativeImageBackedTexture.release(identifier));
    }

    @Override
    public void uploadNotice(String key) {
        if (Minecraft.getInstance().player != null) {
            Minecraft.getInstance().player.sendSystemMessage(createTranslatableComponent(key));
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
    public Component getProcessMessage(int i) {
        return createTranslatableComponent("process.chatimage.message", i);
    }
}
