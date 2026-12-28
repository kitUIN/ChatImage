package io.github.kituin.chatimage.paste;

public class MacPasteCompat implements IPasteCompat {
    @Override
    public String doPaste() {
        return null; // Let Minecraft handle normal text paste.
    }
}