package io.github.kituin.chatimage.preview;

import io.github.kituin.ChatImageCode.ChatImageCode;
import io.github.kituin.ChatImageCode.ChatImageConfig;
import io.github.kituin.ChatImageCode.ChatImageFrame;
import io.github.kituin.ChatImageCode.ClientStorage;

import java.util.function.BiConsumer;
import java.util.function.BiFunction;
import java.util.function.Function;

/** One hover draw. The cache owns the texture, so never retain this across frames. */
public final class ImagePreview {
    private static final int MARGIN = 6;
    private final ChatImageCode code;
    private final ChatImageFrame<?> frame;
    private final double gifRate;
    private final int paddingLeft;
    private final int paddingTop;

    public final Object texture;
    public final int width;
    public final int height;
    public final int boxWidth;
    public final int boxHeight;

    public static ImagePreview prepare(ChatImageCode code, ChatImageConfig config) {
        return prepare(code, config, Integer.MAX_VALUE, Integer.MAX_VALUE);
    }

    public static ImagePreview prepare(ChatImageCode code, ChatImageConfig config, int screenWidth, int screenHeight) {
        // A blocked preview must not start a request or touch the image cache.
        ChatImageFrame<?> frame = code.load(config.nsfw) ? code.getFrame() : null;
        return new ImagePreview(code, frame, config, Math.max(1, screenWidth - 2 * MARGIN),
                Math.max(1, screenHeight - 2 * MARGIN));
    }

    private static int padding(int value, int space) {
        // Saved padding can refer to a much larger GUI. Keep at least one pixel for the image.
        return Math.max(0, Math.min(value, (space - 1) / 2));
    }

    private ImagePreview(ChatImageCode code, ChatImageFrame<?> frame, ChatImageConfig config, int spaceX, int spaceY) {
        this.code = code;
        this.frame = frame;
        gifRate = config.gifRate;
        paddingLeft = padding(config.paddingLeft, spaceX);
        paddingTop = padding(config.paddingTop, spaceY);
        int horizontal = paddingLeft + padding(config.paddingRight, spaceX);
        int vertical = paddingTop + padding(config.paddingBottom, spaceY);
        boolean ready = frame != null && frame.loadImage(Math.min(config.limitWidth, spaceX - horizontal),
                Math.min(config.limitHeight, spaceY - vertical));
        texture = ready ? frame.getId() : null;
        width = ready ? frame.getWidth() : 0;
        height = ready ? frame.getHeight() : 0;
        boxWidth = width + horizontal;
        boxHeight = height + vertical;
    }

    public <T> T message(Function<String, T> literal, Function<String, T> translate, BiFunction<T, T, T> append) {
        if (frame == null) return translate.apply("nsfw.chatimage.message");
        T text = frame.getErrorMessage(literal, translate, append, code);
        if (!canRetry(frame)) return text;
        return append.apply(append.apply(text, literal.apply("\n")), translate.apply("retry.chatimage.message"));
    }

    /** Consume only the confirmation or an explicit retry. Never replay a link or command on acceptance. */
    public static boolean handleClick(ChatImageCode code, boolean allowNsfw, boolean retry,
                                      BiConsumer<String, Runnable> confirm) {
        if (code == null) return false;
        if (!code.canPreview(allowNsfw)) {
            String url = code.getUrl();
            confirm.accept(url, () -> ClientStorage.AddNsfw(url, 1));
            return true;
        }
        if (!retry || !canRetry(code.getFrame())) return false;
        code.retry();
        return true;
    }

    private static boolean canRetry(ChatImageFrame<?> frame) {
        switch (frame.getError()) {
            case TIMEOUT:
            case ATTACHMENT_BUSY:
            case CACHE_FULL:
            // A syntactically valid HTTP URL can return a temporary 503 or 429.
            case INVALID_IMAGE_URL:
            case FILE_LOAD_ERROR:
            case SERVER_FILE_LOAD_ERROR:
            case INTEGRITY_FAILED:
                return true;
            default:
                return false;
        }
    }

    public static int wrapWidth(int screenWidth) {
        return Math.max(screenWidth / 2, 200);
    }

    private static int position(int desired, int space) {
        int margin = Math.min(MARGIN, Math.max(0, space / 2));
        return Math.max(margin, Math.min(desired, space - margin));
    }

    // Platforms with a native tooltip positioner supply their own box origin and zero offset.
    public int boxLeft(int mouseX, int screenWidth, int offset) {
        return position(mouseX + offset, screenWidth - boxWidth);
    }

    public int boxTop(int mouseY, int screenHeight, int offset) {
        return position(mouseY - offset, screenHeight - boxHeight);
    }

    public int imageX(int left) {
        return left + paddingLeft;
    }

    public int imageY(int top) {
        return top + paddingTop;
    }

    @FunctionalInterface
    public interface Gradient {
        void fill(int x1, int y1, int x2, int y2, int topColor, int bottomColor);
    }

    /** Reproduce the vanilla border on versions without a tooltip background renderer. */
    public void drawLegacyBackground(int left, int top, Gradient gradient) {
        int x1 = left - 3;
        int y1 = top - 3;
        int x2 = left + boxWidth + 3;
        int y2 = top + boxHeight + 3;
        int background = 0xf0100010;
        int start = 0x505000ff;
        int end = 0x5028007f;
        gradient.fill(x1, y1 - 1, x2, y1, background, background);
        gradient.fill(x1, y2, x2, y2 + 1, background, background);
        gradient.fill(x1, y1, x2, y2, background, background);
        gradient.fill(x1 - 1, y1, x1, y2, background, background);
        gradient.fill(x2, y1, x2 + 1, y2, background, background);
        gradient.fill(x1, y1 + 1, x1 + 1, y2 - 1, start, end);
        gradient.fill(x2 - 1, y1 + 1, x2, y2 - 1, start, end);
        gradient.fill(x1, y1, x2, y1 + 1, start, start);
        gradient.fill(x1, y2 - 1, x2, y2, end, end);
    }

    /** Advance only after the current texture has been drawn. */
    public void drawn() {
        frame.gifLoop(gifRate);
    }
}