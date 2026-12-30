// ONLY >= neoforge-26.1
package io.github.kituin.chatimage.client;

import io.github.kituin.chatimage.command.ImageCommands;
import io.github.kituin.chatimage.integration.ClientRuntime;
import com.mojang.brigadier.CommandDispatcher;
import net.minecraft.commands.CommandSourceStack;
import io.github.kituin.chatimage.platform.GameScreens;
import java.nio.file.Path;
import java.util.function.Consumer;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.resources.Identifier;
import com.mojang.blaze3d.platform.InputConstants;
import io.github.kituin.ChatImageCode.ChatImageConfig;
import io.github.kituin.chatimage.command.ChatImageCommand;
import io.github.kituin.chatimage.gui.ConfigScreen;

public final class ChatImageClient {
    public static final String MOD_ID = "chatimage";
    public static volatile ChatImageConfig CONFIG;
    private static KeyMapping configKey;

    public static void initialize(Path configDir) {
        CONFIG = ClientRuntime.initialize(configDir);
    }

    public static void registerKeys(Consumer<KeyMapping> register) {
        configKey = new KeyMapping("config.chatimage.key", InputConstants.KEY_END,
                KeyMapping.Category.register(Identifier.fromNamespaceAndPath(MOD_ID, "config")));
        register.accept(configKey);
    }

    public static void tick() {
        if (configKey == null) return;
        while (configKey.consumeClick()) GameScreens.set(Minecraft.getInstance(), new ConfigScreen());
    }

    public static void registerCommands(CommandDispatcher<CommandSourceStack> dispatcher) {
        ImageCommands.register(dispatcher, true, ChatImageCommand::help,
                ChatImageCommand::reloadConfig, ChatImageCommand::sendChatImage);
    }
}
