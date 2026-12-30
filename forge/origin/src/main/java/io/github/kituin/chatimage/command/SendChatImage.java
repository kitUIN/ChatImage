package io.github.kituin.chatimage.command;

import net.minecraft.client.Minecraft;
// IF forge-1.16.5
//import net.minecraftforge.api.distmarker.Dist;
//import net.minecraftforge.client.event.ClientChatEvent;
//import net.minecraftforge.eventbus.api.SubscribeEvent;
//import net.minecraftforge.fml.common.Mod;
// END IF

import static io.github.kituin.chatimage.tool.SimpleUtil.createLiteralComponent;

// IF forge-1.16.5
//@Mod.EventBusSubscriber(modid = io.github.kituin.chatimage.ChatImage.MOD_ID, value = Dist.CLIENT)
// END IF
public final class SendChatImage {
    private SendChatImage() {}
// IF forge-1.16.5
//    // This Forge version does not have RegisterClientCommandsEvent.
//    @SubscribeEvent
//    public static void onClientChat(ClientChatEvent event) {
//        if (!event.getMessage().startsWith("/chatimage ")) return;
//        String message = io.github.kituin.ChatImageCode.ImageAccess.expandImageCommand(event.getMessage());
//        if (message.isEmpty()) event.setCanceled(true);
//        else event.setMessage(message);
//    }
// END IF

    public static void send(#CommandSourceStack# source, String message) {
        if (Minecraft.getInstance().player != null) {
// IF forge-1.16.5 || forge-1.18.2
//            Minecraft.getInstance().player.chat(message);
// ELSE IF forge-1.19
//            Minecraft.getInstance().player.chat(message, createLiteralComponent(message));
// ELSE IF < forge-1.19.3
//            Minecraft.getInstance().player.chatSigned(message, createLiteralComponent(message));
// ELSE
//            Minecraft.getInstance().player.connection.sendChat(message);
// END IF
        }
    }

}