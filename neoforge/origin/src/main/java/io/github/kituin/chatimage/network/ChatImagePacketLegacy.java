// ONLY < neoforge-26.1
// RENAME ChatImagePacket.java
package io.github.kituin.chatimage.network;

import io.github.kituin.ChatImageCode.protocol.V2;
import net.minecraft.client.Minecraft;
import net.minecraft.network.Connection;
import net.minecraft.server.level.ServerPlayer;
import net.neoforged.neoforge.network.PacketDistributor;
// IF <= neoforge-1.20.3
//import net.minecraft.resources.ResourceLocation;
//import net.neoforged.neoforge.network.NetworkRegistry;
//import net.neoforged.neoforge.network.PlayNetworkDirection;
//import net.neoforged.neoforge.network.simple.SimpleChannel;
// END IF

import static io.github.kituin.chatimage.network.V2Payload.*;

public final class ChatImagePacket {
// IF <= neoforge-1.20.3
//    private static SimpleChannel c2s;
//    private static SimpleChannel s2c;
//
//    private static SimpleChannel channel(ResourceLocation name) {
//        return NetworkRegistry.ChannelBuilder.named(name)
//                .networkProtocolVersion(() -> "2")
//                .clientAcceptedVersions(version -> true)
//                .serverAcceptedVersions(version -> true)
//                .simpleChannel();
//    }
//
//    public static void register() {
//        c2s = channel(C2S);
//        s2c = channel(S2C);
//        c2s.messageBuilder(V2Payload.class, PacketBytes.DISCRIMINATOR, PlayNetworkDirection.PLAY_TO_SERVER)
//                .encoder(V2Payload::write).decoder(buffer -> new V2Payload(C2S, PacketBytes.readAfterDiscriminator(buffer)))
//                .consumerNetworkThread((packet, context) -> {
//                    var connection = context.getNetworkManager();
//                    if (packet.frame().length != 0 && (connection.isMemoryConnection() || s2c.isRemotePresent(connection))) {
//                        context.enqueueWork(() -> receive(context.getSender(), packet.frame()));
//                    }
//                })
//                .add();
//        s2c.messageBuilder(V2Payload.class, PacketBytes.DISCRIMINATOR, PlayNetworkDirection.PLAY_TO_CLIENT)
//                .encoder(V2Payload::write).decoder(buffer -> new V2Payload(S2C, PacketBytes.readAfterDiscriminator(buffer)))
//                .consumerNetworkThread((packet, context) ->
//                        V2.clientReceive(context.getNetworkManager(), packet.frame()))
//                .add();
//    }
// ELSE IF neoforge-1.20.4
//    public static void register(#RegisterPayloadHandlerEvent# event) {
//        var registrar = event.registrar("chatimage").optional();
//        registrar.play(C2S, buffer -> new V2Payload(C2S, PacketBytes.read(buffer)), handler ->
//                handler.server((packet, context) -> context.workHandler().execute(() ->
//                        context.player().ifPresent(player -> receive((ServerPlayer) player, packet.frame())))));
//        registrar.play(S2C, buffer -> new V2Payload(S2C, PacketBytes.read(buffer)), handler ->
//                handler.client((packet, context) -> {
//                    // A delayed payload can outlive its connection's pipeline.
//                    var inbound = context.channelHandlerContext();
//                    if (inbound == null || !inbound.channel().isActive()) return;
//                    V2.clientReceive(inbound.channel(), packet.frame());
//                }));
//    }
// ELSE
//    public static void register(#RegisterPayloadHandlerEvent# event) {
//        var registrar = event.registrar("2").optional();
//        registrar.playToServer(C2S, codec(C2S), (packet, context) ->
//                receive((ServerPlayer) context.player(), packet.frame()));
//        registrar.playToClient(S2C, codec(S2C), (packet, context) ->
//                V2.clientReceive(context.connection(), packet.frame()));
//    }
// END IF

    private static void receive(ServerPlayer player, byte[] frame) {
        if (player == null || player.hasDisconnected()) return;
// IF >= neoforge-1.21.9
//        var server = player.level().getServer();
// ELSE
//        var server = player.getServer();
// END IF
        if (server == null) return;
        var handler = player.connection;
// IF neoforge-1.20.4
//        if (!handler.isConnected(S2C)) return;
// ELSE IF >= neoforge-1.20.5
//        if (!handler.hasChannel(S2C)) return;
// END IF
        V2.serverReceive(handler, frame, reply -> server.execute(() -> {
            if (handler.player.hasDisconnected()) return;
            V2Payload packet = new V2Payload(S2C, reply);
// IF <= neoforge-1.20.3
//            s2c.send(PacketDistributor.PLAYER.with(() -> handler.player), packet);
// ELSE IF neoforge-1.20.4
//            if (handler.isConnected(S2C)) handler.send(packet);
// ELSE
//            if (handler.hasChannel(S2C)) PacketDistributor.sendToPlayer(handler.player, packet);
// END IF
        }));
    }

    public static Object key(Connection connection) {
// IF neoforge-1.20.4
//        // This release exposes the inbound channel, not the Connection, in its context.
//        return connection == null ? null : connection.channel();
// ELSE
//        return connection;
// END IF
    }

    public static void connect(PlaySession play) {
        Minecraft client = Minecraft.getInstance();
        var handler = client.getConnection();
        if (handler == null) return;
        Connection connection = handler.getConnection();
        Object key = key(connection);
        // Only the receiving end advertises its channel on non-NeoForge connections.
// IF <= neoforge-1.20.3
//        if (!play.start(key, () -> connection.isMemoryConnection() || c2s.isRemotePresent(connection))) return;
// ELSE IF neoforge-1.20.4
//        if (!play.start(key, () -> handler.isConnected(C2S))) return;
// ELSE
//        if (!play.start(key, () -> handler.hasChannel(C2S))) return;
// END IF
        V2.connect(key, frame -> client.execute(() -> {
            if (!play.active(key) || client.getConnection() != handler) return;
            V2Payload packet = new V2Payload(C2S, frame);
// IF <= neoforge-1.20.3
//            if (connection.isMemoryConnection() || c2s.isRemotePresent(connection)) {
// IF neoforge-1.20.2
//                if (net.neoforged.neoforge.network.NetworkHooks.isVanillaConnection(connection)) {
//                    connection.send(new net.minecraft.network.protocol.common.ServerboundCustomPayloadPacket(
//                            new VanillaPayload(C2S, frame)));
//                    return;
//                }
// END IF
//                c2s.sendTo(packet, connection, PlayNetworkDirection.PLAY_TO_SERVER);
//            }
// ELSE IF neoforge-1.20.4
//            if (handler.isConnected(C2S)) PacketDistributor.SERVER.noArg().send(packet);
// ELSE IF >= neoforge-1.21.7
//            // The client distributor moved in 21.7.1. Send on the negotiated connection across both APIs.
//            if (handler.hasChannel(C2S)) handler.send(packet);
// ELSE
//            if (handler.hasChannel(C2S)) PacketDistributor.sendToServer(packet);
// END IF
        }));
    }
}
