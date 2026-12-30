// ONLY < *-26.1
package io.github.kituin.chatimage.integration;

import com.mojang.blaze3d.systems.RenderSystem;
import io.github.kituin.ChatImageCode.ChatImageFrame;
// IF >= fabric-1.16.5
//import net.minecraft.client.texture.NativeImage;
// ELSE IF forge-1.16.5
//import net.minecraft.client.renderer.texture.NativeImage;
// ELSE
//import com.mojang.blaze3d.platform.NativeImage;
// END IF

import java.awt.image.BufferedImage;
import java.io.IOException;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.Executor;
import java.util.function.Function;
import java.util.function.Supplier;

/** CPU pixel conversion can run in the decoder. Only the game thread touches GPU resources. */
final class TextureUpload {
    private TextureUpload() {}

    static NativeImage pixels(BufferedImage image) {
        int width = image.getWidth();
        int height = image.getHeight();
        int[] row = new int[width];
        NativeImage pixels = new NativeImage(width, height, false);
        try {
            for (int y = 0; y < height; y++) {
                image.getRGB(0, y, width, 1, row, 0, width);
                for (int x = 0; x < width; x++) {
// IF >= fabric-1.21.2
//                    pixels.setColorArgb(x, y, row[x]);
// ELSE IF >= neoforge-1.21.2
//                    pixels.setPixel(x, y, row[x]);
// ELSE IF fabric-1.16.5
//                    pixels.setPixelColor(x, y, abgr(row[x]));
// ELSE IF >= fabric-1.18.2
//                    pixels.setColor(x, y, abgr(row[x]));
// ELSE
//                    pixels.setPixelRGBA(x, y, abgr(row[x]));
// END IF
                }
            }
            return pixels;
        } catch (RuntimeException | Error failure) {
            pixels.close();
            throw failure;
        }
    }

    private static int abgr(int argb) {
        return (argb & 0xff00ff00) | ((argb & 0xff) << 16) | ((argb >>> 16) & 0xff);
    }

    static <T extends AutoCloseable, ID> ChatImageFrame.TextureReader<ID> register(
            NativeImage image, Executor client, Supplier<T> create, Function<T, ID> register) throws IOException {
        int width = image.getWidth();
        int height = image.getHeight();
        Supplier<ID> task = () -> {
            T texture = create.get();
            try {
                return register.apply(texture);
            } catch (RuntimeException | Error failure) {
                try {
                    texture.close();
                } catch (Exception cleanup) {
                    failure.addSuppressed(cleanup);
                }
                throw failure;
            }
        };
        try {
            ID id = RenderSystem.isOnRenderThread() ? task.get() : CompletableFuture.supplyAsync(task, client).join();
            return new ChatImageFrame.TextureReader<>(id, width, height);
        } catch (RuntimeException failure) {
            image.close();
            throw new IOException("Could not register chat image texture", failure);
        }
    }
}
