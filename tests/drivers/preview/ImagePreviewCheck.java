import com.sun.net.httpserver.HttpServer;
import io.github.kituin.ChatImageCode.ChatImageCode;
import io.github.kituin.ChatImageCode.ChatImageCodeInstance;
import io.github.kituin.ChatImageCode.ChatImageConfig;
import io.github.kituin.ChatImageCode.ChatImageFrame;
import io.github.kituin.ChatImageCode.ChatImageFrame.FrameError;
import io.github.kituin.ChatImageCode.ClientStorage;
import io.github.kituin.ChatImageCode.IClientAdapter;
import io.github.kituin.chatimage.preview.ImagePreview;

import javax.imageio.ImageIO;
import java.awt.image.BufferedImage;
import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.net.InetSocketAddress;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicInteger;

public final class ImagePreviewCheck implements IClientAdapter {
    private final ChatImageConfig config = new ChatImageConfig();
    private final AtomicInteger requests = new AtomicInteger();
    private final CountDownLatch reply = new CountDownLatch(1);
    private int attempts;

    public int getTimeOut() { return 10; }
    public int getMaxFileSize() { return 1024; }
    public void checkCachePath() { attempts++; }
    public <T> T getProcessMessage(int progress) { throw new AssertionError("Unexpected progress"); }
    public <T> ChatImageFrame.TextureReader<T> loadTexture(InputStream data) {
        throw new AssertionError("Unexpected PNG conversion");
    }

    @SuppressWarnings("unchecked")
    public <T> ChatImageFrame.TextureReader<T> loadTexture(BufferedImage image) {
        return new ChatImageFrame.TextureReader<>((T) "texture", image.getWidth(), image.getHeight());
    }

    private String message(ChatImageCode code) {
        ImagePreview preview = ImagePreview.prepare(code, config);
        assert preview.texture == null;
        return preview.message(text -> text, key -> key, String::concat);
    }

    private boolean click(ChatImageCode code, boolean retry) {
        return ImagePreview.handleClick(code, config.nsfw, retry, (url, accept) -> {
            throw new AssertionError("Unexpected confirmation");
        });
    }

    private void check(String url) throws Exception {
        ChatImageCode code = ChatImageCode.lazy("[[CICode,url=" + url + ",nsfw=true]]");
        assert !click(null, false);
        assert message(code).equals("nsfw.chatimage.message");
        assert ImagePreview.handleClick(code, false, true, (link, accept) -> { /* decline */ });
        assert !code.canPreview(false);
        assert ImagePreview.handleClick(code, false, false, (link, accept) -> {
            assert link.equals(url);
            accept.run();
        });
        assert code.canPreview(false);
        assert !click(code, false) : "A confirmed link must pass through";
        assert attempts == 0 : "Consent started a request";

        ClientStorage.AddImageError(url, FrameError.FILE_TOO_LARGE);
        assert !message(code).contains("retry.chatimage.message");
        assert !click(code, true);
        for (FrameError error : new FrameError[]{FrameError.ATTACHMENT_BUSY, FrameError.CACHE_FULL,
                FrameError.TIMEOUT, FrameError.INVALID_IMAGE_URL}) {
            ClientStorage.AddImageError(url, error);
            for (int i = 0; i < 100; i++) {
                assert message(code).endsWith("retry.chatimage.message");
            }
            assert !click(code, false);
        }
        assert attempts == 0 : "Hover or an ordinary click retried";
        assert click(code, true);
        assert !click(code, true) : "In-flight request retried";
        assert message(code).equals(FrameError.LOADING.toTranslationKey());
        reply.countDown();

        long deadline = System.nanoTime() + TimeUnit.SECONDS.toNanos(10);
        while (code.getFrame().getId() == null && System.nanoTime() < deadline) Thread.sleep(10);
        ImagePreview image = ImagePreview.prepare(code, config);
        assert "texture".equals(image.texture) : code.getFrame().getError();
        assert image.width == 20 && image.height == 10;
        assert image.boxWidth == 20 + config.paddingLeft + config.paddingRight;
        assert image.boxHeight == 10 + config.paddingTop + config.paddingBottom;
        assert image.boxTop(2, 240, 12) == 6;
        assert image.boxLeft(319, 320, 12) + image.boxWidth == 314;
        ImagePreview scaled = ImagePreview.prepare(code, config, 26, 32);
        assert scaled.width == 12 && scaled.height == 6;
        assert scaled.boxLeft(-80, 26, 0) == 6;
        assert scaled.boxTop(40, 32, 0) + scaled.boxHeight == 26;
        config.paddingLeft = config.paddingRight = Integer.MAX_VALUE;
        config.paddingTop = config.paddingBottom = Integer.MAX_VALUE;
        ImagePreview padded = ImagePreview.prepare(code, config, 160, 90);
        assert padded.width > 0 && padded.height > 0;
        assert padded.boxWidth <= 148 && padded.boxHeight <= 78;
        assert config.paddingLeft == Integer.MAX_VALUE;
        assert !click(code, true);
        assert attempts == 1 && requests.get() == 1;
        ClientStorage.clear();
        assert message(code).equals("nsfw.chatimage.message");
    }

    public static void main(String[] args) throws Exception {
        ImagePreviewCheck check = new ImagePreviewCheck();
        ChatImageCodeInstance.CLIENT_ADAPTER = check;
        ByteArrayOutputStream png = new ByteArrayOutputStream();
        ImageIO.write(new BufferedImage(20, 10, BufferedImage.TYPE_INT_ARGB), "png", png);
        HttpServer server = HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0);
        server.createContext("/preview.png", exchange -> {
            check.requests.incrementAndGet();
            try {
                if (!check.reply.await(10, TimeUnit.SECONDS)) return;
                exchange.sendResponseHeaders(200, png.size());
                png.writeTo(exchange.getResponseBody());
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
            } finally {
                exchange.close();
            }
        });
        server.start();
        try {
            check.check("http://127.0.0.1:" + server.getAddress().getPort() + "/preview.png");
        } finally {
            check.reply.countDown();
            server.stop(0);
            ClientStorage.clear();
        }
    }
}
