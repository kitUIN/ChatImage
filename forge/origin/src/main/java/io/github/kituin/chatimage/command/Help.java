package io.github.kituin.chatimage.command;

import com.mojang.brigadier.Command;
import com.mojang.brigadier.context.CommandContext;

import static io.github.kituin.chatimage.tool.SimpleUtil.createLiteralComponent;
import static io.github.kituin.chatimage.tool.SimpleUtil.createTranslatableComponent;
public class Help implements Command<#CommandSourceStack#> {
    @Override
    public int run(CommandContext<#CommandSourceStack#> context) {
        context.getSource().#sendSystemMessage#(
                ImageCommands.help(35, Help::getHelpText, (left, right) -> left.append(right))
// IF <= forge-1.19
//                , false
// END IF
        );
        return Command.SINGLE_SUCCESS;
    }
    public final static Help instance = new Help();


    private static #MutableComponent# getHelpText(String help, String label, String usage) {
        return createLiteralComponent(label).setStyle(
                #Style#.EMPTY.withColor(
                        #ChatFormatting#.GOLD
                ).withClickEvent(new #ClickEvent#(#ClickEvent#.Action.SUGGEST_COMMAND, help))
        ).append(createTranslatableComponent(usage)).append(createLiteralComponent("\n"));
    }

}