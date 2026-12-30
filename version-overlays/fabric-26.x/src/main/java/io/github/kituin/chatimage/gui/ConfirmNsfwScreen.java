package io.github.kituin.chatimage.gui;

import it.unimi.dsi.fastutil.booleans.BooleanConsumer;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.minecraft.ChatFormatting;
import net.minecraft.client.gui.screens.ConfirmScreen;
import net.minecraft.network.chat.Component;

@Environment(EnvType.CLIENT)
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
