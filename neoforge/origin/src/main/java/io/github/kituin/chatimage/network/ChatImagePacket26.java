// ONLY >= neoforge-26.1
// RENAME ChatImagePacket.java
package io.github.kituin.chatimage.network;

import io.github.kituin.ChatImageCode.protocol.V2;
import net.minecraft.client.Minecraft;
import net.minecraft.network.Connection;
import net.minecraft.server.level.ServerPlayer;
import net.neoforged.neoforge.client.network.ClientPacketDistributor;
import net.neoforged.neoforge.network.PacketDistributor;
import net.neoforged.neoforge.network.event.RegisterPayloadHandlersEvent;

import static io.github.kituin.chatimage.network.V2Payload.*;

public final class ChatImagePacket {
    public static void register(RegisterPayloadHandlersEvent event) {
        var registrar = event.registrar("2").optional();
        registrar.playToServer(C2S, codec(C2S), (packet, context) -> {
            var player = (ServerPlayer) context.player();
            var server = player.level().getServer();
            if (server == null || server.getPlayerList().getPlayer(player.getUUID()) != player) return;
            var handler = player.connection;
            if (!handler.hasChannel(S2C)) return;
            V2.serverReceive(handler, packet.frame(), reply -> server.execute(() -> {
                if (server.getPlayerList().getPlayer(handler.player.getUUID()) == handler.player && handler.hasChannel(S2C)) {
                    PacketDistributor.sendToPlayer(handler.player, new V2Payload(S2C, reply));
                }
            }));
        });
        registrar.playToClient(S2C, codec(S2C), (packet, context) ->
                V2.clientReceive(context.connection(), packet.frame()));
    }

    public static void connect(PlaySession play) {
        Minecraft client = Minecraft.getInstance();
        var handler = client.getConnection();
        if (handler == null) return;
        Connection connection = handler.getConnection();
        if (!play.start(connection, () -> handler.hasChannel(C2S))) return;
        V2.connect(connection, frame -> client.execute(() -> {
            if (play.active(connection) && client.getConnection() == handler && handler.hasChannel(C2S)) {
                ClientPacketDistributor.sendToServer(new V2Payload(C2S, frame));
            }
        }));
    }
}
