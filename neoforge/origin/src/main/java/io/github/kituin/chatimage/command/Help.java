// ONLY < neoforge-26.1
package io.github.kituin.chatimage.command;

import com.mojang.brigadier.Command;
import com.mojang.brigadier.context.CommandContext;
import net.minecraft.ChatFormatting;
import net.minecraft.commands.CommandSourceStack;
import #ClickEvent#;
import #Component#;
import #MutableComponent#;
import #Style#;

public class Help implements Command<CommandSourceStack> {
    public final static Help instance = new Help();

    @Override
    public int run(CommandContext<CommandSourceStack> context) {
        context.getSource().sendSystemMessage(
                ImageCommands.help(30, Help::getHelpText, (left, right) -> left.append(right))
        );
        return Command.SINGLE_SUCCESS;
    }

    private static MutableComponent getHelpText(String help, String label, String usage) {
        MutableComponent text = Component.literal(label);
        MutableComponent info = Component.translatable(usage);
        return text.setStyle(Style.EMPTY.withColor(ChatFormatting.GOLD).withClickEvent(
// IF >= neoforge-1.21.5
//                new ClickEvent.SuggestCommand(
// ELSE
//             new ClickEvent(ClickEvent.Action.SUGGEST_COMMAND,
// END IF

                        help)
        )).append(info).append(Component.literal("\n"));
    }

}
