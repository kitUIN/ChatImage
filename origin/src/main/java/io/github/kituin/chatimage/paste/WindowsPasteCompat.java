package io.github.kituin.chatimage.paste;

import io.github.kituin.ChatImageCode.ChatImageConfig;
import io.github.kituin.ChatImageCode.ChatImageCodeInstance;

import java.awt.HeadlessException;
import java.awt.Toolkit;
import java.awt.datatransfer.DataFlavor;
import java.awt.datatransfer.Transferable;
import java.awt.datatransfer.UnsupportedFlavorException;
import java.awt.image.BufferedImage;
import java.io.File;
import java.io.IOException;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;

public class WindowsPasteCompat implements IPasteCompat {
    @Override
    public String doPaste(ChatDraft screen, ChatImageConfig config) {
        try {
            Transferable clipboard = Toolkit.getDefaultToolkit().getSystemClipboard().getContents(null);
            if (clipboard == null) return null;
            List<Path> paths = new ArrayList<>();
            if (clipboard.isDataFlavorSupported(DataFlavor.javaFileListFlavor)) {
                Object files = clipboard.getTransferData(DataFlavor.javaFileListFlavor);
                if (files instanceof List<?>) {
                    for (Object entry : (List<?>) files) {
                        if (entry instanceof File) paths.add(((File) entry).toPath());
                    }
                }
            } else if (clipboard.isDataFlavorSupported(DataFlavor.imageFlavor)) {
                Object image = clipboard.getTransferData(DataFlavor.imageFlavor);
                if (!(image instanceof BufferedImage)) return null;
                return screen.chatimage$controller().pasteImage(screen, (BufferedImage) image, config);
            }
            String text = PasteToolkit.format(paths, config.pasteImageUseCicode);
            return text.isEmpty() ? null : screen.chatimage$selection(text, config.autoUseFileName);
        } catch (IOException | UnsupportedFlavorException | HeadlessException | IllegalStateException | SecurityException e) {
            ChatImageCodeInstance.LOGGER.warn("Clipboard image unavailable: {}", e.getClass().getSimpleName());
            return null;
        }
    }
}