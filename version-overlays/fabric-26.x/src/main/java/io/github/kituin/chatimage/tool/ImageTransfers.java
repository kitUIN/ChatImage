package io.github.kituin.chatimage.tool;

import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.Map;

/**
 * 记录正在传输中的图片请求,避免同一图片被重复请求。
 * <p>
 * 仅保留最近 {@link #MAX_ENTRIES} 条记录,超过后自动淘汰最早的记录。
 */
public final class ImageTransfers {
    /**
     * 同一图片两次请求之间的最小间隔(纳秒)
     */
    private static final long COOLDOWN_NANOS = 15_000_000_000L;
    /**
     * 最多记录的图片数量
     */
    private static final int MAX_ENTRIES = 128;
    private static final Map<String, Long> IN_FLIGHT = Collections.synchronizedMap(new LinkedHashMap<String, Long>() {
        @Override
        protected boolean removeEldestEntry(Map.Entry<String, Long> eldest) {
            return size() > MAX_ENTRIES;
        }
    });

    private ImageTransfers() {
    }

    /**
     * 尝试开始一次图片传输
     *
     * @param url 图片url
     * @return 若该图片在冷却时间内已请求过则返回false,否则记录并返回true
     */
    public static boolean begin(String url) {
        if (url == null) {
            return false;
        }
        long now = System.nanoTime();
        synchronized (IN_FLIGHT) {
            Long last = IN_FLIGHT.get(url);
            if (last != null && now - last < COOLDOWN_NANOS) {
                return false;
            }
            IN_FLIGHT.put(url, now);
            return true;
        }
    }

    /**
     * 忘记某个图片的传输记录,允许立即重试
     *
     * @param url 图片url
     */
    public static void forget(String url) {
        if (url == null) {
            return;
        }
        IN_FLIGHT.remove(url);
    }

    /**
     * 清空所有传输记录(断开连接时调用)
     */
    public static void clear() {
        IN_FLIGHT.clear();
    }
}
