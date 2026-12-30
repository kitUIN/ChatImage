package io.github.kituin.chatimage.client;

import io.github.kituin.chatimage.command.ImageCommands;
import io.github.kituin.chatimage.integration.ClientRuntime;
import io.github.kituin.ChatImageCode.ChatImageConfig;
import io.github.kituin.chatimage.command.ChatImageCommand;
import io.github.kituin.chatimage.gui.ConfigScreen;
import io.github.kituin.chatimage.network.ChatImagePacket;
import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
// IF fabric-1.16.5 || fabric-1.18.2
//import net.fabricmc.fabric.api.client.command.v1.ClientCommandManager;
// ELSE
//import net.fabricmc.fabric.api.client.command.v2.ClientCommandRegistrationCallback;
// END IF
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.keybinding.v1.KeyBindingHelper;
import net.fabricmc.loader.api.FabricLoader;
import net.minecraft.client.option.KeyBinding;
import net.minecraft.client.util.InputUtil;
import org.lwjgl.glfw.GLFW;


import static io.github.kituin.chatimage.tool.SimpleUtil.setScreen;

/**
 * @author kitUIN
 */
@Environment(EnvType.CLIENT)
public class ChatImageClient implements ClientModInitializer {
    public static String MOD_ID = "chatimage";

    public static volatile ChatImageConfig CONFIG;
    private static KeyBinding configKeyBinding;

    static {
        CONFIG = ClientRuntime.initialize(FabricLoader.getInstance().getConfigDir());
    }

    @Override
    public void onInitializeClient() {
        ChatImagePacket.registerClient();
        configKeyBinding = KeyBindingHelper.registerKeyBinding(new KeyBinding(
                "config.chatimage.key",
                InputUtil.Type.KEYSYM,
                GLFW.GLFW_KEY_END,
// IF >= fabric-1.21.9
//                KeyBinding.Category.create(net.minecraft.util.Identifier.ofVanilla("config.chatimage.category"))
// ELSE
//                 "config.chatimage.category"
// END IF
        ));
        ClientTickEvents.END_CLIENT_TICK.register(client -> {
            while (configKeyBinding.wasPressed()) {
                setScreen(client, new ConfigScreen());
            }
        });
// IF fabric-1.16.5 || fabric-1.18.2
//        ImageCommands.register(ClientCommandManager.DISPATCHER, true, ChatImageCommand::help,
//                ChatImageCommand::reloadConfig, ChatImageCommand::sendChatImage);
// ELSE
//        ClientCommandRegistrationCallback.EVENT.register((dispatcher, registryAccess) ->
//                ImageCommands.register(dispatcher, true, ChatImageCommand::help,
//                        ChatImageCommand::reloadConfig, ChatImageCommand::sendChatImage));
// END IF
    }
}