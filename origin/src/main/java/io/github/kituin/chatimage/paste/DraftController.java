package io.github.kituin.chatimage.paste;

import io.github.kituin.ChatImageCode.ChatImageCodeInstance;
import io.github.kituin.ChatImageCode.ChatImageConfig;
import io.github.kituin.ChatImageCode.ChatImageFrame.FrameError;
import io.github.kituin.ChatImageCode.ImageAccess;

import java.awt.image.BufferedImage;
import java.nio.file.Paths;
import java.util.HashMap;
import java.util.Map;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.Executor;
import java.util.concurrent.RejectedExecutionException;
import java.util.function.BooleanSupplier;
import java.util.function.Consumer;
import java.util.function.Predicate;
import java.util.function.Supplier;

/** One controller per chat screen. All widget access stays on the game thread. */
public final class DraftController {
    private final ImageAccess.Draft draft;
    private final Map<String, ClipboardImage> imagesByUri = new HashMap<>();
    private CompletableFuture<Void> waiting;
    private String encodingText;
    private long submission;
    private long uploading;

    public DraftController(Supplier<Object> connection) {
        draft = new ImageAccess.Draft(connection);
    }

    /** Called synchronously by Draft only when it starts a new batch. */
    public void uploadStarted() {
        uploading = submission;
    }

    public boolean isUploading() {
        return waiting != null || uploading != 0;
    }

    public String select(String formatted, String text, String highlighted, int start, boolean autoUseFileName) {
        String insertion = draft.select(formatted, text, highlighted, start, autoUseFileName, encodingText);
        // Only bitmap files created by this screen are ours to delete. The draft also retains submitted tokens.
        imagesByUri.entrySet().removeIf(entry -> {
            if (draft.selectedToken(entry.getKey()) != null) return false;
            entry.getValue().discard();
            return true;
        });
        return insertion;
    }

    String pasteImage(ChatDraft screen, BufferedImage image, ChatImageConfig config) {
        if ((long) image.getWidth() * image.getHeight() > 16L * 1024 * 1024) {
            return failedPaste(FrameError.FILE_TOO_LARGE);
        }
        final ClipboardImage file;
        try {
            file = new ClipboardImage(Paths.get(config.cachePath).toAbsolutePath(), image);
        } catch (RejectedExecutionException busy) {
            return failedPaste(FrameError.ATTACHMENT_BUSY);
        }
        boolean retained = false;
        try {
            String uri = ImageAccess.fileUri(file.path);
            String formatted = config.pasteImageUseCicode ? "[[CICode,url=" + uri + "]]" : uri;
            // A screenshot's temporary filename must never become its public display name.
            String insertion = screen.chatimage$selection(formatted, false);
            // A rejected paste may return an unrelated highlighted token. Bind only this URI's registration.
            if (draft.selectedToken(uri) != null) {
                imagesByUri.put(uri, file);
                retained = true;
            }
            return insertion;
        } finally {
            if (!retained) file.discard();
        }
    }

    private static String failedPaste(FrameError error) {
        if (ChatImageCodeInstance.CLIENT_ADAPTER != null) ChatImageCodeInstance.CLIENT_ADAPTER.uploadFailed(error);
        return null;
    }

    public boolean intercept(String text, boolean explicit, boolean fromKey, Executor game,
                             BooleanSupplier active, Predicate<String> submit, Supplier<String> read,
                             Consumer<String> write, Runnable close) {
        if (explicit) stopWaiting();
        if (explicit && !imagesByUri.isEmpty()) {
            CompletableFuture<?>[] encodings = imagesByUri.entrySet().stream()
                    .filter(entry -> {
                        String token = draft.selectedToken(entry.getKey());
                        return token != null && text.contains(token);
                    })
                    .map(entry -> entry.getValue().ready).toArray(CompletableFuture<?>[]::new);
            if (encodings.length != 0) {
                CompletableFuture<Void> batch = CompletableFuture.allOf(encodings);
                if (!batch.isDone() || batch.isCompletedExceptionally()) {
                    draft.cancel();
                    waiting = batch;
                    encodingText = text;
                    batch.whenCompleteAsync((unused, error) -> {
                        if (waiting != batch) return;
                        stopWaiting();
                        if (!active.getAsBoolean()) return;
                        if (error != null) failedPaste(FrameError.STORAGE_ERROR);
                        else intercept(text, true, fromKey, game, active, submit, read, write, close);
                    }, game);
                    return true;
                }
            }
        }
        // Draft posts its batch completion to this executor on success, failure and cancellation.
        // A late completion must not clear a replacement upload, even with identical text.
        long attempt = ++submission;
        return draft.intercept(text, explicit, task -> game.execute(() -> {
            if (uploading == attempt) uploading = 0;
            task.run();
        }), ready -> {
            if (!active.getAsBoolean()) return;
            boolean sent = submit.test(ready);
            // Submission can replace the screen. Never overwrite edits made during upload.
            if (!active.getAsBoolean() || !text.equals(read.get())) return;
            if (!sent) write.accept(ready);
            else if (fromKey) {
                write.accept("");
                clearImages();
                close.run();
            }
        });
    }

    public boolean cancelPending() {
        uploading = 0;
        if (waiting == null) return draft.cancelPending();
        stopWaiting();
        if (ChatImageCodeInstance.CLIENT_ADAPTER != null) ChatImageCodeInstance.CLIENT_ADAPTER.uploadCancelled();
        return true;
    }

    public void discard() {
        uploading = 0;
        stopWaiting();
        draft.discard();
        clearImages();
    }

    private void stopWaiting() {
        waiting = null;
        encodingText = null;
    }

    private void clearImages() {
        imagesByUri.values().forEach(ClipboardImage::discard);
        imagesByUri.clear();
    }
}
