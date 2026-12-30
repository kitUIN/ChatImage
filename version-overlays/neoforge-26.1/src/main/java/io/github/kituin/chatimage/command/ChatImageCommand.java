package io.github.kituin.chatimage.command;

import com.mojang.brigadier.Command;
import com.mojang.brigadier.context.CommandContext;
import io.github.kituin.ChatImageCode.ChatImageConfig;
import io.github.kituin.chatimage.message.MinecraftMessages;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.ClickEvent;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.network.chat.Style;

import static io.github.kituin.chatimage.client.ChatImageClient.CONFIG;
import static io.github.kituin.chatimage.tool.SimpleUtil.createTranslatableComponent;

public class ChatImageCommand {
    public static void sendChatImage(CommandSourceStack source, String message) {
        net.minecraft.client.Minecraft.getInstance().player.connection.sendChat(message);
    }

    public static int help(CommandContext<CommandSourceStack> context) {

        context.getSource().sendSystemMessage(
                ImageCommands.help(35, ChatImageCommand::getHelpText, (left, right) -> left.append(right))
        );
        return Command.SINGLE_SUCCESS;
    }

    public static int reloadConfig(CommandContext<CommandSourceStack> context) {
        CONFIG = ChatImageConfig.loadConfig();
        MinecraftMessages.refresh();
        context.getSource().sendSystemMessage(createTranslatableComponent("success.reload.chatimage.command").setStyle(Style.EMPTY.withColor(ChatFormatting.GREEN)));
        return Command.SINGLE_SUCCESS;
    }

    private static MutableComponent getHelpText(String help, String label, String usage) {
        MutableComponent text = (MutableComponent) Component.nullToEmpty(label);
        MutableComponent info = Component.translatable(usage);
        return text.setStyle(Style.EMPTY.withColor(ChatFormatting.GOLD).withClickEvent(
                new ClickEvent.SuggestCommand(help)
        )).append(info).append(Component.nullToEmpty("\n"));
    }

}
