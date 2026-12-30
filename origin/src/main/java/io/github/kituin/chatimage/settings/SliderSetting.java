package io.github.kituin.chatimage.settings;

import io.github.kituin.ChatImageCode.ChatImageConfig;

import java.util.Locale;
import java.util.function.ObjIntConsumer;
import java.util.function.ToIntFunction;

/** Dimensions are in scaled GUI pixels. A screen resize creates a new range. */
public enum SliderSetting {
    GIF("gif", rateStep(ChatImageConfig.MIN_GIF_RATE), rateStep(ChatImageConfig.MAX_GIF_RATE),
            c -> rateStep(c.gifRate), (c, v) -> c.gifRate = v / (double) SliderSetting.STEPS_PER_RATE),
    TIMEOUT("timeout", 3, 60, c -> c.timeout, (c, v) -> c.timeout = v),
    FILE_SIZE("file.size", 1, 16, c -> c.MaxFileSize / 1024, (c, v) -> c.MaxFileSize = v * 1024),
    LEFT("left.padding", 0, 0, c -> c.paddingLeft, (c, v) -> c.paddingLeft = v),
    RIGHT("right.padding", 0, 0, c -> c.paddingRight, (c, v) -> c.paddingRight = v),
    TOP("top.padding", 0, 0, c -> c.paddingTop, (c, v) -> c.paddingTop = v),
    BOTTOM("bottom.padding", 0, 0, c -> c.paddingBottom, (c, v) -> c.paddingBottom = v),
    WIDTH("width.limit", 1, 0, c -> c.limitWidth, (c, v) -> c.limitWidth = v),
    HEIGHT("height.limit", 1, 0, c -> c.limitHeight, (c, v) -> c.limitHeight = v);

    private static final int STEPS_PER_RATE = 20; // Each slider step is 0.05×.
    public final String title;
    public final String tooltip;
    public final int min;
    private final int max;
    private final ToIntFunction<ChatImageConfig> read;
    private final ObjIntConsumer<ChatImageConfig> write;

    SliderSetting(String key, int min, int max, ToIntFunction<ChatImageConfig> read,
                  ObjIntConsumer<ChatImageConfig> write) {
        title = key + ".chatimage.gui";
        tooltip = key + ".chatimage.tooltip";
        this.min = min;
        this.max = max;
        this.read = read;
        this.write = write;
    }

    private int maximum(int width, int height) {
        switch (this) {
            case LEFT: case RIGHT: return width / 2;
            case TOP: case BOTTOM: return height / 2;
            case WIDTH: return width;
            case HEIGHT: return height;
            default: return max;
        }
    }

    public int get(ChatImageConfig config) {
        return read.applyAsInt(config);
    }

    private static int rateStep(double rate) {
        return (int) Math.round(rate * STEPS_PER_RATE);
    }

    public String displayValue(ChatImageConfig config) {
        return this == GIF ? String.format(Locale.ROOT, "%.2f×", config.gifRate) : Integer.toString(get(config));
    }

    public double initialValue(ChatImageConfig config, int width, int height) {
        int range = maximum(width, height) - min;
        return range <= 0 ? 0.0 : clamp((get(config) - (double) min) / range);
    }

    /** Rebuilding the screen must never persist an approximation of the original integer. */
    public int apply(ChatImageConfig config, double fraction, int width, int height) {
        int range = Math.max(0, maximum(width, height) - min);
        int next = min + (int) Math.round(clamp(fraction) * range);
        if (next != get(config)) {
            write.accept(config, next);
            config.save();
        }
        return next;
    }

    private static double clamp(double value) {
        return Math.max(0.0, Math.min(value, 1.0));
    }
}