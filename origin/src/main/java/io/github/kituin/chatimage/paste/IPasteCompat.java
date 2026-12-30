package io.github.kituin.chatimage.paste;

import io.github.kituin.ChatImageCode.ChatImageConfig;

public interface IPasteCompat {
    /** Return null when Minecraft should keep its original clipboard text. */
    String doPaste(ChatDraft screen, ChatImageConfig config);
}