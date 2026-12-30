// ONLY >= neoforge-26.1
package io.github.kituin.chatimage.platform;

import io.github.kituin.chatimage.tool.SimpleUtil;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.screens.Screen;

/** Minecraft version-specific screen ownership. */
public final class GameScreens {
    private GameScreens() {}
    public static Screen current(Minecraft client) { return SimpleUtil.getScreen(client); }
    public static void set(Minecraft client, Screen screen) { SimpleUtil.setScreen(client, screen); }
}
