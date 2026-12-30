package io.github.kituin.chatimage.paste;

/** Implemented by the chat screen. Dropping files edits the existing field at its cursor. */
public interface ChatDraft {
    DraftController chatimage$controller();

    String chatimage$selection(String formatted, boolean autoUseFileName);

    void chatimage$insert(String text);

    boolean chatimage$intercept(String text, boolean explicit, boolean fromKey);
}