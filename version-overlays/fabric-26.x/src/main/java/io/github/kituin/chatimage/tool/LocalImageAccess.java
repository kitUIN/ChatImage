package io.github.kituin.chatimage.tool;

import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;

import java.io.File;
import java.net.URI;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;

/**
 * 本地文件访问授权表。
 * <p>
 * 仅允许客户端用户显式输入的 {@code file:///} 图片地址在短时间内被读取一次。
 * 授权与消费过程均不访问文件系统，仅做规范化路径的精确匹配。
 */
@Environment(EnvType.CLIENT)
public final class LocalImageAccess {
    private static final long EXPIRY_NANOS = 30_000_000_000L;
    private static final int MAX_ENTRIES = 32;
    private static final String FILE_SCHEME_PREFIX = "file:///";
    private static final Set<String> ALLOWED_EXTENSIONS = Set.of(
            "png", "jpeg", "jpg", "jfif", "gif", "bmp", "ico", "webp"
    );

    private static final Map<Path, Long> AUTHORIZED = new LinkedHashMap<>();

    /** Encode the native path exactly once, including the CICode field separator. */
    public static String fileUri(Path path) {
        return path.toAbsolutePath().normalize().toUri().toASCIIString().replace(",", "%2C");
    }

    private LocalImageAccess() {
    }

    /**
     * 从一次客户端提交的原始文本中解析并授权本地图片地址。
     * 每次提交都会清空之前的授权。
     */
    public static synchronized void authorize(String outbound) {
        clear();
        if (outbound == null || outbound.isEmpty()) {
            return;
        }
        outbound = outbound.strip();
        if (outbound.startsWith("/") && !outbound.startsWith("/chatimage url ")
                && !outbound.startsWith("/chatimage send ")) {
            return;
        }
        for (String raw : extractFileUrls(outbound)) {
            try {
                Path path = parseFileUri(raw);
                if (path != null) {
                    put(path);
                }
            } catch (Exception ignored) {
                // 单条解析失败不影响其它条目
            }
        }
    }

    /**
     * 消费一次授权。命中后立即失效，且不访问文件系统。
     */
    public static synchronized boolean consume(File file) {
        if (file == null) {
            return false;
        }
        Path target;
        try {
            target = file.toPath().toAbsolutePath().normalize();
        } catch (Exception e) {
            return false;
        }
        Long expiry = AUTHORIZED.remove(target);
        if (expiry == null) {
            return false;
        }
        return expiry - System.nanoTime() > 0L;
    }

    public static synchronized void clear() {
        AUTHORIZED.clear();
    }

    private static void put(Path path) {
        long now = System.nanoTime();
        AUTHORIZED.entrySet().removeIf(entry -> entry.getValue() - now <= 0L);
        while (AUTHORIZED.size() >= MAX_ENTRIES) {
            var iterator = AUTHORIZED.entrySet().iterator();
            if (!iterator.hasNext()) {
                break;
            }
            iterator.next();
            iterator.remove();
        }
        AUTHORIZED.put(path, now + EXPIRY_NANOS);
    }

    private static List<String> extractFileUrls(String text) {
        List<String> result = new ArrayList<>();
        String lower = text.toLowerCase(Locale.ROOT);
        int index = 0;
        while (true) {
            int start = lower.indexOf(FILE_SCHEME_PREFIX, index);
            if (start < 0) {
                break;
            }
            if (start > 0 && !Character.isWhitespace(text.charAt(start - 1))
                    && !isPrecededByUrlEquals(text, start) && text.charAt(start - 1) != '"') {
                index = start + FILE_SCHEME_PREFIX.length();
                continue;
            }
            int end = findEnd(text, start);
            if (end > start) {
                result.add(text.substring(start, end));
            }
            index = Math.max(end, start + FILE_SCHEME_PREFIX.length());
        }
        return result;
    }

    private static int findEnd(String text, int start) {
        char prev = start > 0 ? text.charAt(start - 1) : '\0';
        if (prev == '"' || prev == '\'') {
            int quote = text.indexOf(prev, start);
            return quote < 0 ? text.length() : quote;
        }
        if (isPrecededByUrlEquals(text, start)) {
            int end = text.length();
            int comma = text.indexOf(',', start);
            if (comma >= 0) {
                end = Math.min(end, comma);
            }
            int close = text.indexOf("]]", start);
            if (close >= 0) {
                end = Math.min(end, close);
            }
            return end;
        }
        int next = text.indexOf(" " + FILE_SCHEME_PREFIX, start);
        int end = next < 0 ? text.length() : next;
        while (end > start && Character.isWhitespace(text.charAt(end - 1))) {
            end--;
        }
        return end;
    }

    private static boolean isPrecededByUrlEquals(String text, int start) {
        int i = start - 1;
        if (i >= 0 && (text.charAt(i) == '"' || text.charAt(i) == '\'')) {
            i--;
        }
        if (i < 3) {
            return false;
        }
        return text.regionMatches(true, i - 3, "url=", 0, 4);
    }

    private static Path parseFileUri(String raw) {
        String normalized = raw.replace('\\', '/').replace(" ", "%20");
        URI uri = URI.create(normalized);
        if (!"file".equalsIgnoreCase(uri.getScheme())) {
            return null;
        }
        if (uri.getAuthority() != null || uri.getRawAuthority() != null) {
            return null;
        }
        if (uri.getPath() == null || uri.getPath().startsWith("//")) return null;
        Path path = Path.of(uri).normalize();
        if (!path.isAbsolute()) {
            return null;
        }
        if (!hasAllowedExtension(path)) {
            return null;
        }
        return path.toAbsolutePath().normalize();
    }

    private static boolean hasAllowedExtension(Path path) {
        Path fileName = path.getFileName();
        if (fileName == null) {
            return false;
        }
        String name = fileName.toString();
        int dot = name.lastIndexOf('.');
        if (dot < 0 || dot == name.length() - 1) {
            return false;
        }
        String extension = name.substring(dot + 1).toLowerCase(Locale.ROOT);
        return ALLOWED_EXTENSIONS.contains(extension);
    }
}
