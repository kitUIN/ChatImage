// ONLY < neoforge-26.1
package io.github.kituin.chatimage.command;

import net.minecraft.client.Minecraft;
import net.minecraft.commands.CommandSourceStack;

public final class SendChatImage {
    private SendChatImage() {}

    public static void send(CommandSourceStack source, String message) {
        if (Minecraft.getInstance().player != null) {
            Minecraft.getInstance().player.connection.sendChat(message);
        }
    }

}
