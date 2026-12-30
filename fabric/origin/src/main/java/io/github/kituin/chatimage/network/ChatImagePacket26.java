// ONLY >= fabric-26.1
// RENAME ChatImagePacket.java
package io.github.kituin.chatimage.network;

import io.github.kituin.ChatImageCode.protocol.V2;
import io.github.kituin.chatimage.integration.ClientRuntime;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayConnectionEvents;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking;
import net.fabricmc.fabric.api.networking.v1.PayloadTypeRegistry;
import net.fabricmc.fabric.api.networking.v1.ServerPlayConnectionEvents;
import net.fabricmc.fabric.api.networking.v1.ServerPlayNetworking;

import static io.github.kituin.chatimage.network.V2Payload.*;

public final class ChatImagePacket {
    public static void register() {
        ServerPlayConnectionEvents.DISCONNECT.register((handler, server) -> V2.serverDisconnect(handler));
        PayloadTypeRegistry.serverboundPlay().register(C2S, codec(C2S));
        PayloadTypeRegistry.clientboundPlay().register(S2C, codec(S2C));
        ServerPlayNetworking.registerGlobalReceiver(C2S, (packet, context) -> {
            var handler = context.player().connection;
            var server = context.server();
            if (server.getPlayerList().getPlayer(handler.player.getUUID()) != handler.player
                    || !ServerPlayNetworking.canSend(handler, S2C)) return;
            V2.serverReceive(handler, packet.frame(), reply -> server.execute(() -> {
                if (server.getPlayerList().getPlayer(handler.player.getUUID()) == handler.player
                        && ServerPlayNetworking.canSend(handler, S2C)) {
                    ServerPlayNetworking.send(handler.player, new V2Payload(S2C, reply));
                }
            }));
        });
    }

    @Environment(EnvType.CLIENT)
    public static void registerClient() {
        PlaySession play = ClientRuntime.sessions();
        ClientPlayConnectionEvents.JOIN.register((handler, sender, client) -> play.join(handler));
        ClientPlayConnectionEvents.DISCONNECT.register((handler, client) -> client.execute(() -> play.leave(handler)));
        ClientPlayNetworking.registerGlobalReceiver(S2C, (packet, context) -> {
            // The player can already belong to a new server when this callback runs.
            Object handler = context.client().getConnection();
            if (handler != null && context.responseSender() == ClientPlayNetworking.getSender()) {
                V2.clientReceive(handler, packet.frame());
            }
        });
        ClientTickEvents.END_CLIENT_TICK.register(client -> {
            var handler = client.getConnection();
            if (!play.start(handler, () -> ClientPlayNetworking.canSend(C2S))) return;
            V2.connect(handler, frame -> client.execute(() -> {
                if (!play.active(handler) || handler != client.getConnection() || !ClientPlayNetworking.canSend(C2S)) return;
                ClientPlayNetworking.send(new V2Payload(C2S, frame));
            }));
        });
    }
}
