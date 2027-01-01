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
import io.github.kituin.ChatImageCode.ChatImageCodeInstance;
import io.github.kituin.ChatImageCode.ChatImageConfig;
import net.minecraft.client.Minecraft;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.event.RegisterCommandsEvent;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.eventbus.api.IEventBus;
import net.minecraftforge.eventbus.api.SubscribeEvent;

import net.minecraftforge.fml.ModLoadingContext;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.event.lifecycle.FMLClientSetupEvent;
import net.minecraftforge.fml.event.lifecycle.FMLCommonSetupEvent;
import net.minecraftforge.fml.javafmlmod.FMLJavaModLoadingContext;
import net.minecraftforge.fml.loading.FMLPaths;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;

// IF > forge-1.18.2
//import net.minecraftforge.client.event.RegisterKeyMappingsEvent;
// END IF
// IF forge-1.16.5
//import net.minecraftforge.fml.ExtensionPoint;
// ELSE
//import net.minecraftforge.client.event.RegisterClientCommandsEvent;
//import net.minecraftforge.event.server.ServerStartingEvent;
// END IF


@Mod(ChatImage.MOD_ID)
public class ChatImage {
    public static final Logger LOGGER = LogManager.getLogger();

    public static final String MOD_ID = "chatimage";

    public static volatile ChatImageConfig CONFIG;

    static {
        ChatImageCodeInstance.LOGGER = new ChatImageLogger();
    }
    public ChatImage() {
        IEventBus modEventBus = FMLJavaModLoadingContext.get().getModEventBus();
        MinecraftForge.EVENT_BUS.register(this);
// IF forge-1.16.5
//        MinecraftForge.EVENT_BUS.addListener((net.minecraftforge.fml.event.server.FMLServerStartingEvent starting) ->
//                V2.startServer(FMLPaths.CONFIGDIR.get()));
//        MinecraftForge.EVENT_BUS.addListener((net.minecraftforge.fml.event.server.FMLServerStoppedEvent stopped) ->
// ELSE
//        MinecraftForge.EVENT_BUS.addListener((ServerStartingEvent starting) -> V2.startServer(FMLPaths.CONFIGDIR.get()));
//        MinecraftForge.EVENT_BUS.addListener((net.minecraftforge.event.server.ServerStoppedEvent stopped) ->
// END IF
                V2.stopServer());
        MinecraftForge.EVENT_BUS.addListener((net.minecraftforge.event.entity.player.PlayerEvent.PlayerLoggedOutEvent event) -> {
// IF < forge-1.19
//            Object player = event.getPlayer();
// ELSE
//            Object player = event.getEntity();
// END IF
            if (player instanceof #ServerPlayer#) V2.serverDisconnect(((#ServerPlayer#) player).connection);
        });
        modEventBus.addListener(ChatImage::init);
    }

    public static void init(FMLCommonSetupEvent event) {
        event.enqueueWork(ChatImagePacket::register);
    }

    @Mod.EventBusSubscriber(modid = MOD_ID, bus = Mod.EventBusSubscriber.Bus.MOD, value = Dist.CLIENT)
    public static class ClientModEvents {
        static{
            CONFIG = ClientRuntime.initialize(FMLPaths.CONFIGDIR.get());
        }
// IF >= forge-1.19
//    @SubscribeEvent
//    public static void onKeyBindRegister(RegisterKeyMappingsEvent event) {
//        KeyBindings.init(event);
//        LOGGER.info("KeyBindings Register");
//    }
// END IF

        @SubscribeEvent
        public static void onClientSetup(FMLClientSetupEvent event) {
            LOGGER.info("[ChatImage]Client start");
// IF >= forge-1.16 && < forge-1.19
//           KeyBindings.init();
//           LOGGER.info("KeyBindings Register");
// END IF
// IF forge-1.16.5
//            ModLoadingContext.get().registerExtensionPoint(ExtensionPoint.CONFIGGUIFACTORY,
//                    () -> (mc, screen) -> new ConfigScreen(screen));
// ELSE
//            ModLoadingContext.get().registerExtensionPoint(#ConfigScreenFactory#.class, () -> new #ConfigScreenFactory#((minecraft, screen) -> new ConfigScreen(screen)));
// END IF
// IF forge-1.18.2
//            if (net.minecraftforge.versions.forge.ForgeVersion.getVersion().startsWith("38.")) {
//                registerLegacyCommands();
//            } else {
//                ClientCommands.install();
//            }
// ELSE IF > forge-1.18.2
//            MinecraftForge.EVENT_BUS.addListener(ClientModEvents::onClientCommand);
// END IF
            PlaySession play = ClientRuntime.sessions();
// IF forge-1.16.5
//            MinecraftForge.EVENT_BUS.addListener((net.minecraftforge.client.event.ClientPlayerNetworkEvent.LoggedInEvent login) ->
//                    play.join(login.getNetworkManager()));
//            MinecraftForge.EVENT_BUS.addListener((net.minecraftforge.client.event.ClientPlayerNetworkEvent.LoggedOutEvent logout) ->
//                    play.leave(logout.getNetworkManager()));
// ELSE IF < forge-1.19
//            MinecraftForge.EVENT_BUS.addListener((net.minecraftforge.client.event.ClientPlayerNetworkEvent.LoggedInEvent login) ->
//                    play.join(login.getConnection()));
//            MinecraftForge.EVENT_BUS.addListener((net.minecraftforge.client.event.ClientPlayerNetworkEvent.LoggedOutEvent logout) ->
//                    play.leave(logout.getConnection()));
// ELSE
//            MinecraftForge.EVENT_BUS.addListener((net.minecraftforge.client.event.ClientPlayerNetworkEvent.LoggingIn login) ->
//                    play.join(login.getConnection()));
//            MinecraftForge.EVENT_BUS.addListener((net.minecraftforge.client.event.ClientPlayerNetworkEvent.LoggingOut logout) ->
//                    play.leave(logout.getConnection()));
// END IF
            MinecraftForge.EVENT_BUS.addListener((TickEvent.ClientTickEvent tick) -> {
                if (tick.phase == TickEvent.Phase.END) ChatImagePacket.connect(play);
            });
            MinecraftForge.EVENT_BUS.addListener(ClientModEvents::onKeyInput);
            MinecraftForge.EVENT_BUS.addListener(ClientModEvents::onClientStaring);
        }
// IF forge-1.18.2
//        // Forge 38 lacks RegisterClientCommandsEvent. Forge scans the subscriber's
//        // declared methods at startup, so keep that type out of the subscriber.
//        private static final class ClientCommands {
//            static void install() {
//                MinecraftForge.EVENT_BUS.addListener((RegisterClientCommandsEvent event) ->
//                        ImageCommands.register(event.getDispatcher(), false, Help.instance, ReloadConfig.instance,
//                                SendChatImage::send));
//            }
//        }
//
//        private static void registerLegacyCommands() {
//            com.mojang.brigadier.CommandDispatcher<net.minecraft.commands.CommandSourceStack> dispatcher =
//                    new com.mojang.brigadier.CommandDispatcher<>();
//            ImageCommands.register(dispatcher, false, Help.instance, ReloadConfig.instance, SendChatImage::send);
//            MinecraftForge.EVENT_BUS.addListener((net.minecraftforge.client.event.ClientChatEvent event) -> {
//                String input = event.getMessage();
//                if (!input.equals("/chatimage") && !input.startsWith("/chatimage ")) return;
//                event.setCanceled(true);
//                net.minecraft.client.player.LocalPlayer player = Minecraft.getInstance().player;
//                if (player == null) return;
//                try {
//                    dispatcher.execute(input.substring(1), player.createCommandSourceStack());
//                } catch (com.mojang.brigadier.exceptions.CommandSyntaxException error) {
//                    Minecraft.getInstance().gui.getChat().addMessage(new net.minecraft.network.chat.TextComponent(error.getMessage()));
//                }
//            });
//        }
// ELSE IF > forge-1.18.2
//        public static void onClientCommand(RegisterClientCommandsEvent event) {
//            ImageCommands.register(event.getDispatcher(), false, Help.instance, ReloadConfig.instance,
//                    SendChatImage::send);
//        }
// END IF

        public static void onKeyInput(#InputEvent.Key# event) {
            if (KeyBindings.gatherManaKeyMapping.consumeClick()) {
                Minecraft.getInstance().setScreen(new ConfigScreen(Minecraft.getInstance().screen));
            }
        }

        public static void onClientStaring(RegisterCommandsEvent event) {
        }
    }
}