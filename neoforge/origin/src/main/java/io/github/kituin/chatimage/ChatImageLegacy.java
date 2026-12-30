// ONLY < neoforge-26.1
// RENAME ChatImage.java
package io.github.kituin.chatimage;

import io.github.kituin.chatimage.command.ImageCommands;
import io.github.kituin.chatimage.integration.ClientRuntime;

import io.github.kituin.chatimage.command.Help;
import io.github.kituin.chatimage.command.ReloadConfig;
import io.github.kituin.chatimage.command.SendChatImage;
import io.github.kituin.chatimage.gui.ConfigScreen;
import io.github.kituin.chatimage.integration.ChatImageLogger;
import io.github.kituin.chatimage.network.ChatImagePacket;
import io.github.kituin.chatimage.network.PlaySession;
import io.github.kituin.ChatImageCode.protocol.V2;
import net.minecraft.server.level.ServerPlayer;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.client.event.RegisterClientCommandsEvent;
import io.github.kituin.ChatImageCode.ChatImageCodeInstance;
import io.github.kituin.ChatImageCode.ChatImageConfig;
import net.minecraft.client.Minecraft;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.ModLoadingContext;
import net.neoforged.fml.common.Mod;
import net.neoforged.fml.event.lifecycle.FMLClientSetupEvent;
import net.neoforged.fml.loading.FMLPaths;
import net.neoforged.neoforge.client.event.InputEvent;
import net.neoforged.neoforge.client.event.RegisterKeyMappingsEvent;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.RegisterCommandsEvent;
import net.neoforged.neoforge.event.server.ServerStartingEvent;


import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;

// IF <= neoforge-1.20.3
//import net.neoforged.fml.event.lifecycle.FMLCommonSetupEvent;
//import net.neoforged.neoforge.client.ConfigScreenHandler;
// ELSE IF >= neoforge-1.20.5
//import net.neoforged.neoforge.client.gui.IConfigScreenFactory;
//import net.neoforged.fml.common.EventBusSubscriber;
// ELSE
// import net.neoforged.neoforge.client.ConfigScreenHandler;
// END IF



@Mod(ChatImage.MOD_ID)
public class ChatImage {
    public static final Logger LOGGER = LogManager.getLogger();

    public static final String MOD_ID = "chatimage";

    public static volatile ChatImageConfig CONFIG;

    static {
        ChatImageCodeInstance.LOGGER = new ChatImageLogger();
    }

    public ChatImage(IEventBus modEventBus) {
        NeoForge.EVENT_BUS.register(this);
        NeoForge.EVENT_BUS.addListener((net.neoforged.neoforge.event.server.ServerStoppedEvent stopped) ->
                V2.stopServer());
        NeoForge.EVENT_BUS.addListener((PlayerEvent.PlayerLoggedOutEvent event) -> {
            if (event.getEntity() instanceof ServerPlayer player) V2.serverDisconnect(player.connection);
        });
// IF <= neoforge-1.20.3
//        modEventBus.addListener((FMLCommonSetupEvent event) -> event.enqueueWork(ChatImagePacket::register));
// ELSE
//        modEventBus.addListener(ChatImagePacket::register);
// END IF
    }

    @SubscribeEvent
    public void onServerStarting(ServerStartingEvent event) {
        LOGGER.info("[ChatImage]Server starting");
        V2.startServer(FMLPaths.CONFIGDIR.get());
    }
// IF >= neoforge-1.21.6
//    @EventBusSubscriber(modid = MOD_ID, value = Dist.CLIENT)
// ELSE IF >= neoforge-1.20.5
//     @EventBusSubscriber(modid = MOD_ID, bus = EventBusSubscriber.Bus.MOD, value = Dist.CLIENT)
// ELSE
//    @Mod.EventBusSubscriber(modid = MOD_ID, bus = Mod.EventBusSubscriber.Bus.MOD, value = Dist.CLIENT)
// END IF
    public static class ClientModEvents {
        static {
            CONFIG = ClientRuntime.initialize(FMLPaths.CONFIGDIR.get());
        }

        @SubscribeEvent
        public static void onKeyBindRegister(RegisterKeyMappingsEvent event) {
            KeyBindings.init(event);
            LOGGER.info("KeyBindings Register");
        }

        @SubscribeEvent
        public static void onClientSetup(FMLClientSetupEvent event) {

            LOGGER.info("[ChatImage]Client start");
// IF >= neoforge-1.20.5
//            ModLoadingContext.get().registerExtensionPoint(IConfigScreenFactory.class, () -> (minecraft, screen) -> new ConfigScreen(screen));
// ELSE
//             ModLoadingContext.get().registerExtensionPoint(ConfigScreenHandler.ConfigScreenFactory.class, () -> new ConfigScreenHandler.ConfigScreenFactory((minecraft, screen) -> new ConfigScreen(screen)));
// END IF
            PlaySession play = ClientRuntime.sessions();
            NeoForge.EVENT_BUS.addListener((net.neoforged.neoforge.client.event.ClientPlayerNetworkEvent.LoggingIn login) ->
                    play.join(ChatImagePacket.key(login.getConnection())));
            NeoForge.EVENT_BUS.addListener((net.neoforged.neoforge.client.event.ClientPlayerNetworkEvent.LoggingOut logout) ->
                    play.leave(ChatImagePacket.key(logout.getConnection())));
// IF <= neoforge-1.20.4
//            NeoForge.EVENT_BUS.addListener((net.neoforged.neoforge.event.TickEvent.ClientTickEvent tick) -> {
//                if (tick.phase == net.neoforged.neoforge.event.TickEvent.Phase.END) ChatImagePacket.connect(play);
//            });
// ELSE
//            NeoForge.EVENT_BUS.addListener((net.neoforged.neoforge.client.event.ClientTickEvent.Post tick) ->
//                    ChatImagePacket.connect(play));
// END IF
            NeoForge.EVENT_BUS.addListener(ClientModEvents::onKeyInput);
            NeoForge.EVENT_BUS.addListener(ClientModEvents::onClientStaring);
            NeoForge.EVENT_BUS.addListener(ClientModEvents::onClientCommand);

        }

        public static void onClientCommand(RegisterClientCommandsEvent event) {
            ImageCommands.register(event.getDispatcher(), false, Help.instance, ReloadConfig.instance,
                    SendChatImage::send);
        }

        public static void onKeyInput(InputEvent.Key event) {
            if (KeyBindings.gatherManaKeyMapping.consumeClick()) {
                Minecraft.getInstance().setScreen(new ConfigScreen(Minecraft.getInstance().screen));
            }
        }

        public static void onClientStaring(RegisterCommandsEvent event) {

        }
    }

}
