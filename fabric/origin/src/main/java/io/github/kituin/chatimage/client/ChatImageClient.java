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
// IF >= fabric-26.1
//import net.fabricmc.fabric.api.client.keymapping.v1.KeyMappingHelper;
// ELSE
//import net.fabricmc.fabric.api.client.keybinding.v1.KeyBindingHelper;
// END IF
import net.fabricmc.loader.api.FabricLoader;
// IF >= fabric-26.1
//import com.mojang.blaze3d.platform.InputConstants;
//import net.minecraft.client.KeyMapping;
// ELSE
//import net.minecraft.client.option.KeyBinding;
//import net.minecraft.client.util.InputUtil;
//import org.lwjgl.glfw.GLFW;
// END IF


import static io.github.kituin.chatimage.tool.SimpleUtil.setScreen;

/**
 * @author kitUIN
 */
@Environment(EnvType.CLIENT)
public class ChatImageClient implements ClientModInitializer {
// IF >= fabric-26.1
//    public static final String MOD_ID = "chatimage";
// ELSE
//    public static String MOD_ID = "chatimage";
// END IF

    public static volatile ChatImageConfig CONFIG;
// IF >= fabric-26.1
//    private static KeyMapping configKeyBinding;
// ELSE
//    private static KeyBinding configKeyBinding;
// END IF

    static {
        CONFIG = ClientRuntime.initialize(FabricLoader.getInstance().getConfigDir());
    }

    @Override
    public void onInitializeClient() {
        ChatImagePacket.registerClient();
// IF >= fabric-26.1
//        configKeyBinding = KeyMappingHelper.registerKeyMapping(new KeyMapping(
//                "config.chatimage.key",
//                InputConstants.KEY_END,
//                KeyMapping.Category.register(#ResourceLocation#.withDefaultNamespace("config.chatimage.category"))
// ELSE
//        configKeyBinding = KeyBindingHelper.registerKeyBinding(new KeyBinding(
//                "config.chatimage.key",
//                InputUtil.Type.KEYSYM,
//                GLFW.GLFW_KEY_END,
// IF fabric-1.21.11
//                KeyBinding.Category.create(#ResourceLocation#.of(MOD_ID, "config"))
// ELSE IF >= fabric-1.21.9
//                KeyBinding.Category.create(#ResourceLocation#.ofVanilla("config.chatimage.category"))
// ELSE
//                 "config.chatimage.category"
// END IF
// END IF
        ));
        ClientTickEvents.END_CLIENT_TICK.register(client -> {
// IF >= fabric-26.1
//            while (configKeyBinding.consumeClick()) {
// ELSE
//            while (configKeyBinding.wasPressed()) {
// END IF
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
