package io.github.kituin.chatimage.paste;

import io.github.kituin.ChatImageCode.ChatImageCodeInstance;
import io.github.kituin.ChatImageCode.ChatImageConfig;
import io.github.kituin.ChatImageCode.ChatImageFrame;
import io.github.kituin.ChatImageCode.ChatImageFrame.FrameError;
import io.github.kituin.ChatImageCode.IClientAdapter;
import io.github.kituin.ChatImageCode.ImageAccess;

import javax.imageio.ImageIO;
import java.awt.image.BufferedImage;
import java.io.InputStream;
import java.net.URI;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.concurrent.BlockingQueue;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.LinkedBlockingQueue;
import java.util.concurrent.TimeUnit;

/** Feed synthetic pixels directly to the controller. No AWT clipboard implementation is loaded. */
public final class ClipboardImageCheck implements ChatDraft, IClientAdapter {
    private final ChatImageConfig config = new ChatImageConfig();
    private final DraftController controller = new DraftController(() -> this);
    private final BlockingQueue<Runnable> game = new LinkedBlockingQueue<>();
    private String field = "";
    private String highlighted = "";
    private Path selected;
    private FrameError failure;
    private int cancellations;
    private int submissions;
    private boolean closed;

    private ClipboardImageCheck() {
        config.cachePath = "cache with space,comma";
        config.autoUseFileName = true;
        ChatImageCodeInstance.CLIENT_ADAPTER = this;
    }

    @Override public DraftController chatimage$controller() { return controller; }
    @Override public void chatimage$insert(String text) { throw new AssertionError("Unexpected insertion"); }
    @Override public String chatimage$selection(String formatted, boolean autoUseFileName) {
        int start = formatted.indexOf("file:///");
        selected = Paths.get(URI.create(formatted.substring(start, formatted.lastIndexOf(".png") + 4)));
        assert selected.getParent().equals(Paths.get(config.cachePath).toAbsolutePath());
        if (closed) throw new IllegalStateException("Chat field is unavailable");
        return controller.select(formatted, field, highlighted, field.length() - highlighted.length(), autoUseFileName);
    }
    @Override public boolean chatimage$intercept(String text, boolean explicit, boolean fromKey) {
        return controller.intercept(text, explicit, fromKey, game::add, () -> !closed,
                ready -> { submissions++; return true; }, () -> field, value -> field = value, () -> closed = true);
    }

    @Override public void uploadFailed(FrameError error) { failure = error; }
    @Override public void uploadCancelled() { cancellations++; }
    @Override public int getTimeOut() { return 10; }
    @Override public int getMaxFileSize() { return 1024; }
    @Override public void checkCachePath() { throw new AssertionError("Unexpected cache access"); }
    @Override public <T> T getProcessMessage(int progress) { throw new AssertionError("Unexpected progress"); }
    @Override public <T> ChatImageFrame.TextureReader<T> loadTexture(InputStream data) {
        throw new AssertionError("Unexpected texture upload");
    }

    // Pause the PNG encoder after it opens its output, without timing assumptions about the worker.
    private static final class PausedImage extends BufferedImage {
        final Thread caller = Thread.currentThread();
        final CountDownLatch started = new CountDownLatch(1);
        final CountDownLatch resume = new CountDownLatch(1);

        PausedImage() {
            super(3, 2, TYPE_INT_ARGB);
            setRGB(2, 1, 0x8080ff30);
        }

        @Override public int getWidth() {
            if (caller != null && Thread.currentThread() != caller) {
                started.countDown();
                try {
                    if (!resume.await(10, TimeUnit.SECONDS)) throw new AssertionError("Encoder was never resumed");
                } catch (InterruptedException e) {
                    throw new AssertionError(e);
                }
            }
            return super.getWidth();
        }
    }

    private void runCompletion() throws Exception {
        Runnable task = game.poll(10, TimeUnit.SECONDS);
        assert task != null : "Missing completion on the game thread";
        task.run();
    }

    // The single PNG writer completes earlier tasks and their cleanup callbacks before this marker.
    private static void drainWriter() throws Exception {
        ClipboardImage marker = new ClipboardImage(Paths.get("marker"), new BufferedImage(1, 1, BufferedImage.TYPE_INT_RGB));
        assert marker.ready.get(10, TimeUnit.SECONDS).equals(marker.path);
        marker.discard();
        assert Files.notExists(marker.path);
    }

    private void pending(boolean closeScreen) throws Exception {
        config.pasteImageUseCicode = !closeScreen;
        PausedImage image = new PausedImage();
        String insertion = controller.pasteImage(this, image, config);
        try {
            assert image.started.await(10, TimeUnit.SECONDS) : "PNG encoding did not start off-thread";
            assert insertion.startsWith(closeScreen ? "ci-draft://" : "[[CICode,url=ci-draft://");
            assert !insertion.contains("file:") && !insertion.contains("paste-");
            field = insertion;
            assert !controller.isUploading() : "Paste alone must not show upload progress";
            assert chatimage$intercept(field, true, true);
            assert controller.isUploading() : "Encoding the submitted image is cancellable";
            assert game.isEmpty() && failure == null && submissions == 0;
            if (closeScreen) {
                closed = true;
                controller.discard();
            } else {
                assert controller.cancelPending();
                assert cancellations == 1;
            }
            assert !controller.cancelPending();
            assert !controller.isUploading() : "Closing or cancelling must hide upload progress";
        } finally {
            image.resume.countDown();
        }
        runCompletion();
        assert !controller.isUploading() : "A cancelled encoder must not restore upload progress";
        drainWriter();
        assert failure == null && submissions == 0 && field.equals(insertion);
        if (closeScreen) {
            assert Files.notExists(selected) : "Closing during encoding leaked a file";
        } else {
            // Escape cancels submission but retains the draft for another attempt.
            assert !closed && Files.isRegularFile(selected);
            BufferedImage decoded = ImageIO.read(selected.toFile());
            assert decoded.getWidth() == 3 && decoded.getHeight() == 2;
            assert decoded.getRGB(2, 1) == 0x8080ff30;
            assert chatimage$intercept(field, true, true);
            assert failure == FrameError.NO_ATTACHMENT_CHANNEL && submissions == 0;
            controller.discard();
            assert Files.notExists(selected) : "Closing a finished draft leaked a file";
        }
    }

    private void rejectedSelection() throws Exception {
        field = new String(new char[256]).replace('\0', 'x');
        String result = controller.pasteImage(this, new BufferedImage(2, 2, BufferedImage.TYPE_INT_RGB), config);
        assert result.isEmpty() && failure == FrameError.DRAFT_TOO_LONG;
        drainWriter();
        assert Files.notExists(selected) : "Rejected paste leaked a file";
    }

    private void rejectedPasteOverDroppedToken(boolean encodingFails) throws Exception {
        Path original = Files.createTempFile(Paths.get("."), "drag-", ".png").toAbsolutePath().normalize();
        highlighted = controller.select(ImageAccess.fileUri(original), "", "", 0, false);
        field = new String(new char[255 - highlighted.length()]).replace('\0', 'x') + " " + highlighted;
        if (encodingFails) config.cachePath = original.toString();
        config.pasteImageUseCicode = true;
        String insertion = controller.pasteImage(this, new BufferedImage(3, 2, BufferedImage.TYPE_INT_RGB), config);
        assert insertion.equals(highlighted) && failure == FrameError.DRAFT_TOO_LONG;
        drainWriter();
        if (encodingFails) {
            // A regular file blocks the cache directory. On Linux ENOTDIR makes Files.notExists inconclusive.
            assert selected.getParent().equals(original) && Files.isRegularFile(original);
            assert !Files.exists(selected) : "Clipboard file created under a blocked cache path";
        } else {
            assert Files.notExists(selected) : "Rejected clipboard file was bound to the original dropped token";
        }
        assert chatimage$intercept(field, true, true);
        assert failure == FrameError.NO_ATTACHMENT_CHANNEL && game.isEmpty() : "Rejected paste blocked submission";
        controller.discard();
        assert Files.isRegularFile(original) : "User file removed";
    }

    private void replaceAndDelete() throws Exception {
        BufferedImage image = new BufferedImage(2, 2, BufferedImage.TYPE_INT_RGB);
        Path previous = null;
        for (int i = 0; i < 12; i++) {
            if ((i & 1) == 0) field = "";
            highlighted = field;
            field = controller.pasteImage(this, image, config);
            drainWriter();
            assert Files.isRegularFile(selected);
            assert previous == null || Files.notExists(previous) : "Stale clipboard file retained";
            previous = selected;
        }
        highlighted = field;
        field = field + " " + field;
        controller.pasteImage(this, image, config);
        drainWriter();
        assert Files.isRegularFile(previous) : "Another occurrence of the original token is still visible";
        controller.discard();
        assert Files.notExists(previous) && Files.notExists(selected);
    }

    private void replaceWhileEncoding() throws Exception {
        PausedImage image = new PausedImage();
        field = controller.pasteImage(this, image, config);
        Path inFlight = selected;
        String newer;
        try {
            assert image.started.await(10, TimeUnit.SECONDS);
            assert chatimage$intercept(field, true, true);
            highlighted = field;
            newer = controller.pasteImage(this, new BufferedImage(1, 1, BufferedImage.TYPE_INT_RGB), config);
            field = newer;
        } finally {
            image.resume.countDown();
        }
        drainWriter();
        assert Files.isRegularFile(inFlight) : "The submitted file is still needed by the queued callback";
        assert Files.isRegularFile(selected);
        runCompletion();
        assert failure == FrameError.NO_ATTACHMENT_CHANNEL && field.equals(newer) && !closed;
        assert !controller.isUploading();
        controller.discard();
        assert Files.notExists(inFlight) && Files.notExists(selected);
    }

    private void failedSelection() throws Exception {
        closed = true;
        try {
            String result = controller.pasteImage(this, new BufferedImage(2, 2, BufferedImage.TYPE_INT_RGB), config);
            assert result == null || result.isEmpty();
        } catch (IllegalStateException expected) {
            // The clipboard adapter handles an unavailable screen. It never receives the temporary path.
        }
        assert selected != null : "Selection callback was not exercised";
        drainWriter();
        assert Files.notExists(selected) : "Selection exception leaked the unregistered image";
    }

    private void failedEncoding() throws Exception {
        Path blocked = Files.createFile(Paths.get("occupied"));
        config.cachePath = blocked.toString();
        field = controller.pasteImage(this, new BufferedImage(2, 2, BufferedImage.TYPE_INT_RGB), config);
        assert chatimage$intercept(field, true, true);
        runCompletion();
        assert failure == FrameError.STORAGE_ERROR && submissions == 0 && !closed;
        assert !controller.isUploading();
        controller.discard();
        assert Files.isRegularFile(blocked) && !Files.exists(selected);
    }

    public static void main(String[] args) throws Exception {
        ImageIO.setUseCache(false);
        new ClipboardImageCheck().pending(false);
        new ClipboardImageCheck().pending(true);
        new ClipboardImageCheck().rejectedSelection();
        new ClipboardImageCheck().rejectedPasteOverDroppedToken(false);
        new ClipboardImageCheck().rejectedPasteOverDroppedToken(true);
        new ClipboardImageCheck().replaceAndDelete();
        new ClipboardImageCheck().replaceWhileEncoding();
        new ClipboardImageCheck().failedSelection();
        new ClipboardImageCheck().failedEncoding();
    }
}
