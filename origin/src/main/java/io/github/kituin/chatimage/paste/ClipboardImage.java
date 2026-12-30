package io.github.kituin.chatimage.paste;

import io.github.kituin.ChatImageCode.ChatImageCodeInstance;

import javax.imageio.ImageIO;
import java.awt.image.BufferedImage;
import java.io.IOException;
import java.io.OutputStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.util.UUID;
import java.util.concurrent.ArrayBlockingQueue;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.CompletionException;
import java.util.concurrent.ThreadPoolExecutor;
import java.util.concurrent.TimeUnit;

/** A temporary image belongs to the selecting screen, never to the global history cache. */
final class ClipboardImage {
    private static final ThreadPoolExecutor WRITER = new ThreadPoolExecutor(
            1, 1, 15, TimeUnit.SECONDS, new ArrayBlockingQueue<>(3), task -> {
                Thread thread = new Thread(task, "ChatImage clipboard");
                thread.setDaemon(true);
                return thread;
            });

    static {
        WRITER.allowCoreThreadTimeOut(true);
    }

    final Path path;
    final CompletableFuture<Path> ready;

    ClipboardImage(Path directory, BufferedImage image) {
        path = directory.resolve("paste-" + UUID.randomUUID() + ".png");
        ready = CompletableFuture.supplyAsync(() -> encode(path, image), WRITER);
    }

    private static Path encode(Path path, BufferedImage image) {
        boolean created = false;
        try {
            Files.createDirectories(path.getParent());
            try (OutputStream out = Files.newOutputStream(path, StandardOpenOption.CREATE_NEW)) {
                created = true;
                if (!ImageIO.write(image, "png", out)) throw new IOException("PNG encoder unavailable");
            }
            return path;
        } catch (IOException | RuntimeException failure) {
            if (created) delete(path);
            throw new CompletionException(failure);
        }
    }

    void discard() {
        // If the screen closes while encoding, delete only after the output stream has closed.
        ready.thenAccept(ClipboardImage::delete);
    }

    private static void delete(Path path) {
        try {
            Files.deleteIfExists(path);
        } catch (IOException | SecurityException failure) {
            if (ChatImageCodeInstance.LOGGER != null) {
                ChatImageCodeInstance.LOGGER.warn("Clipboard cleanup failed: {}", failure.getClass().getSimpleName());
            }
            try {
                path.toFile().deleteOnExit();
            } catch (SecurityException ignored) {
                // The host controls file permissions.
            }
        }
    }
}
