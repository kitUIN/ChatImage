// ONLY >= fabric-26.1 || >= neoforge-1.21.11
// RENAME SimpleUtil.java
package io.github.kituin.chatimage.tool;

import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;

public class SimpleUtil {

    public static Screen getScreen(Minecraft client) {
// IF >= *-26.2
//        return client.gui.screen();
// ELSE
//        return client.screen;
// END IF
    }

    public static void setScreen(Minecraft client, Screen screen) {
// IF >= *-26.2
//        client.gui.setScreen(screen);
// ELSE
//        client.setScreen(screen);
// END IF
    }

    public static MutableComponent createTranslatableComponent(String text) {
        return Component.translatable(text);
    }

    public static MutableComponent createTranslatableComponent(String key, Object... args) {
        return Component.translatable(key, args);
    }

    public static MutableComponent createLiteralComponent(String text) {
        return Component.literal(text);
    }

    public static MutableComponent composeGenericOptionText(Component text, Component value) {
        return net.minecraft.network.chat.CommonComponents.optionNameValue(text, value);
    }
}
