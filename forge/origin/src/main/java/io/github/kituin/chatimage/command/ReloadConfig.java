// 此注释用来预防插件识别出错
package io.github.kituin.chatimage.command;

import com.mojang.brigadier.Command;
import com.mojang.brigadier.context.CommandContext;
import io.github.kituin.ChatImageCode.ChatImageConfig;
import io.github.kituin.chatimage.message.MinecraftMessages;
import net.minecraft.client.Minecraft;


import static #kituin$ChatImageConfig#;
import static io.github.kituin.chatimage.tool.SimpleUtil.createTranslatableComponent;

public class ReloadConfig implements Command<#CommandSourceStack#> {

    @Override
    public int run(CommandContext<#CommandSourceStack#> context) {
        CONFIG = ChatImageConfig.loadConfig();
        MinecraftMessages.refresh();
        context.getSource()
                .#sendSystemMessage#(
                        createTranslatableComponent("success.reload.chatimage.command")
                                .setStyle(
                                        #Style#.EMPTY.withColor(
                                                #ChatFormatting#.GREEN
                                        ))
// IF <= forge-1.19
//                        , false
// END IF
                );
        return Command.SINGLE_SUCCESS;
    }

    public final static ReloadConfig instance = new ReloadConfig();
}