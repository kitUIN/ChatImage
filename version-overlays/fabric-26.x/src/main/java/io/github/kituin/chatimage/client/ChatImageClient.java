package io.github.kituin.chatimage.client;

import io.github.kituin.chatimage.command.ImageCommands;
import io.github.kituin.chatimage.integration.ClientRuntime;
import com.mojang.blaze3d.platform.InputConstants;
import io.github.kituin.ChatImageCode.ChatImageConfig;
import io.github.kituin.chatimage.command.ChatImageCommand;
import io.github.kituin.chatimage.gui.ConfigScreen;
import io.github.kituin.chatimage.network.ChatImagePacket;
import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.fabricmc.fabric.api.client.command.v2.ClientCommandRegistrationCallback;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.keymapping.v1.KeyMappingHelper;
import net.fabricmc.loader.api.FabricLoader;
import net.minecraft.client.KeyMapping;


import static io.github.kituin.chatimage.tool.SimpleUtil.setScreen;

/**
 * @author kitUIN
 */
@Environment(EnvType.CLIENT)
public class ChatImageClient implements ClientModInitializer {
    public static final String MOD_ID = "chatimage";

    public static volatile ChatImageConfig CONFIG;
    private static KeyMapping configKeyBinding;

    static {
        CONFIG = ClientRuntime.initialize(FabricLoader.getInstance().getConfigDir());
    }

    @Override
    public void onInitializeClient() {
        ChatImagePacket.registerClient();
        configKeyBinding = KeyMappingHelper.registerKeyMapping(new KeyMapping(
                "config.chatimage.key",
                InputConstants.KEY_END,
                KeyMapping.Category.register(net.minecraft.resources.Identifier.withDefaultNamespace("config.chatimage.category"))
        ));
        ClientTickEvents.END_CLIENT_TICK.register(client -> {
            while (configKeyBinding.consumeClick()) {
                setScreen(client, new ConfigScreen());
            }
        });
        ClientCommandRegistrationCallback.EVENT.register((dispatcher, registryAccess) ->
                ImageCommands.register(dispatcher, true, ChatImageCommand::help,
                        ChatImageCommand::reloadConfig, ChatImageCommand::sendChatImage));
    }
}
