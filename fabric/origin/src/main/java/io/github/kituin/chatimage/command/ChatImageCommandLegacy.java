// ONLY < fabric-26.1
// RENAME ChatImageCommand.java
package io.github.kituin.chatimage.command;

import com.mojang.brigadier.Command;
import com.mojang.brigadier.context.CommandContext;
import io.github.kituin.ChatImageCode.ChatImageConfig;
import io.github.kituin.chatimage.message.MinecraftMessages;
// IF fabric-1.16.5 || fabric-1.18.2
//import net.fabricmc.fabric.api.client.command.v1.FabricClientCommandSource;
// ELSE
//import net.fabricmc.fabric.api.client.command.v2.FabricClientCommandSource;
// END IF
import net.minecraft.text.*;
import net.minecraft.util.Formatting;

import static #kituin$ChatImageConfig#;
import static io.github.kituin.chatimage.tool.SimpleUtil.createTranslatableComponent;

public class ChatImageCommand {
    public static void sendChatImage(FabricClientCommandSource source, String message) {
// IF <= fabric-1.19
//        source.getPlayer().sendChatMessage(message);
// ELSE IF fabric-1.19.1 || fabric-1.19.2
//        source.getPlayer().sendChatMessage(message, null);
// ELSE
//        source.getPlayer().networkHandler.sendChatMessage(message);
// END IF
    }

    public static int help(CommandContext<FabricClientCommandSource> context) {

        context.getSource().sendFeedback(
                ImageCommands.help(35, ChatImageCommand::getHelpText, (left, right) -> left.append(right))
        );
        return Command.SINGLE_SUCCESS;
    }

    public static int reloadConfig(CommandContext<FabricClientCommandSource> context) {
        CONFIG = ChatImageConfig.loadConfig();
        MinecraftMessages.refresh();
        context.getSource().sendFeedback(createTranslatableComponent("success.reload.chatimage.command").setStyle(Style.EMPTY.withColor(Formatting.GREEN)));
        return Command.SINGLE_SUCCESS;
    }

    private static MutableText getHelpText(String help, String label, String usage) {
        MutableText text = (MutableText) Text.of(label);
// IF fabric-1.16.5 || fabric-1.18.2
//        MutableText info = new TranslatableText(usage);
// ELSE
//        MutableText info = Text.translatable(usage);
// END IF
        return text.setStyle(Style.EMPTY.withColor(Formatting.GOLD).withClickEvent(
// IF >= fabric-1.21.5
//                new ClickEvent.SuggestCommand(help)
// ELSE
//                 new ClickEvent(ClickEvent.Action.SUGGEST_COMMAND, help)
// END IF
        )).append(info).append(Text.of("\n"));
    }

}
