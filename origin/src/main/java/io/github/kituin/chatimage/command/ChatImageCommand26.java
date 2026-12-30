// ONLY >= fabric-26.1 || >= neoforge-26.1
// RENAME ChatImageCommand.java
package io.github.kituin.chatimage.command;

import com.mojang.brigadier.Command;
import com.mojang.brigadier.context.CommandContext;
import io.github.kituin.ChatImageCode.ChatImageConfig;
import io.github.kituin.chatimage.message.MinecraftMessages;
// IF >= fabric-26.1
//import net.fabricmc.fabric.api.client.command.v2.FabricClientCommandSource;
// ELSE
//import net.minecraft.commands.CommandSourceStack;
// END IF
import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.ClickEvent;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.network.chat.Style;

import static io.github.kituin.chatimage.client.ChatImageClient.CONFIG;
import static io.github.kituin.chatimage.tool.SimpleUtil.createTranslatableComponent;

public class ChatImageCommand {
    public static void sendChatImage(#ClientCommandSource26# source, String message) {
// IF >= fabric-26.1
//        source.getPlayer().connection.sendChat(message);
// ELSE
//        net.minecraft.client.Minecraft.getInstance().player.connection.sendChat(message);
// END IF
    }

    public static int help(CommandContext<#ClientCommandSource26#> context) {

        context.getSource().#kituin$commandFeedback26#(
                ImageCommands.help(35, ChatImageCommand::getHelpText, (left, right) -> left.append(right))
        );
        return Command.SINGLE_SUCCESS;
    }

    public static int reloadConfig(CommandContext<#ClientCommandSource26#> context) {
        CONFIG = ChatImageConfig.loadConfig();
        MinecraftMessages.refresh();
        context.getSource().#kituin$commandFeedback26#(createTranslatableComponent("success.reload.chatimage.command").setStyle(Style.EMPTY.withColor(ChatFormatting.GREEN)));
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
