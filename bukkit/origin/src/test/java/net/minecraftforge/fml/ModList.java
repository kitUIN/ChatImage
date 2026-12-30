package net.minecraftforge.fml;

import java.util.HashSet;
import java.util.Set;

/** Minimal Forge registry fixture. Only present on the test classpath. */
public final class ModList {
    private static final ModList INSTANCE = new ModList();
    public final Set<String> mods = new HashSet<>();

    public static ModList get() {
        return INSTANCE;
    }

    public boolean isLoaded(String id) {
        return mods.contains(id);
    }
}
