package io.github.kituin.chatimage.paste;

import io.github.kituin.ChatImageCode.ChatImageConfig;
import io.github.kituin.ChatImageCode.ImageAccess;

import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.nio.file.InvalidPathException;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.StringJoiner;
import java.util.regex.Pattern;

/** Shared clipboard and drag-and-drop formatting. No upload until the player submits chat. */
public final class PasteToolkit {
    private static final Pattern IMAGE = Pattern.compile("(?i).+\\.(?:png|jpe?g|jfif|bmp|gif|ico|webp)");
    private static final IPasteCompat CLIPBOARD = isMac() ? new MacPasteCompat() : new WindowsPasteCompat();

    private PasteToolkit() {}

    public static boolean isMac() {
        return System.getProperty("os.name", "").toLowerCase(Locale.ROOT).contains("mac");
    }

    public static String paste(ChatDraft screen, ChatImageConfig config) {
        return CLIPBOARD.doPaste(screen, config);
    }

    public static String formatNames(Iterable<String> names, boolean useCode) {
        List<Path> paths = new ArrayList<>();
        for (String name : names) {
            try {
                paths.add(Paths.get(name));
            } catch (InvalidPathException ignored) {
                // Other files from the same drop may still be usable.
            }
        }
        return format(paths, useCode);
    }

    public static String format(Iterable<Path> paths, boolean useCode) {
        StringJoiner draft = new StringJoiner(useCode ? "" : " ");
        for (Path path : paths) {
            if (path == null || path.getFileName() == null
                    || !IMAGE.matcher(path.getFileName().toString()).matches() || !Files.isRegularFile(path)) continue;
            String uri = ImageAccess.fileUri(path);
            draft.add(useCode ? "[[CICode,url=" + uri + "]]" : uri);
        }
        return draft.toString();
    }
}