// ONLY < neoforge-26.1
package io.github.kituin.chatimage.command;

import com.mojang.brigadier.Command;
import com.mojang.brigadier.context.CommandContext;
import io.github.kituin.ChatImageCode.ChatImageConfig;
import io.github.kituin.chatimage.message.MinecraftMessages;
import net.minecraft.ChatFormatting;
import net.minecraft.commands.CommandSourceStack;
import #Component#;
import #Style#;

import static #kituin$ChatImageConfig#;

public class ReloadConfig implements Command<CommandSourceStack> {
    public final static ReloadConfig instance = new ReloadConfig();

    @Override
    public int run(CommandContext<CommandSourceStack> context) {
        CONFIG = ChatImageConfig.loadConfig();
        MinecraftMessages.refresh();
        context.getSource().sendSystemMessage(Component.translatable("success.reload.chatimage.command").setStyle(Style.EMPTY.withColor(ChatFormatting.GREEN)));
        return Command.SINGLE_SUCCESS;
    }


}
