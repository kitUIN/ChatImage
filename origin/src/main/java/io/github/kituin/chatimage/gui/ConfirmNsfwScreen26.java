// ONLY >= fabric-26.1 || >= neoforge-26.1
// RENAME ConfirmNsfwScreen.java
package io.github.kituin.chatimage.gui;

import it.unimi.dsi.fastutil.booleans.BooleanConsumer;
// IF >= fabric-26.1
//import net.fabricmc.api.EnvType;
//import net.fabricmc.api.Environment;
// END IF
import net.minecraft.ChatFormatting;
import net.minecraft.client.gui.screens.ConfirmScreen;
import net.minecraft.network.chat.Component;

// IF >= fabric-26.1
//@Environment(EnvType.CLIENT)
// END IF
public class ConfirmNsfwScreen extends ConfirmScreen {
    public ConfirmNsfwScreen(BooleanConsumer callback, String link) {
        this(callback, Component.translatable("nsfw.chatimage.open"), Component.literal(link));
    }

    public ConfirmNsfwScreen(BooleanConsumer callback, Component title, Component message) {
        super(callback, title, Component.empty()
                .append(Component.translatable("nsfw.chatimage.warning").withStyle(ChatFormatting.GOLD))
                .append("\n").append(message));
    }
}
