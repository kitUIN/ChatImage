// ONLY < fabric-26.1
// RENAME ChatImagePacket.java
package io.github.kituin.chatimage.network;

import io.github.kituin.ChatImageCode.protocol.V2;
import io.github.kituin.chatimage.integration.ClientRuntime;
import net.fabricmc.api.EnvType;
import net.fabricmc.api.Environment;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayConnectionEvents;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking;
import net.fabricmc.fabric.api.networking.v1.ServerPlayConnectionEvents;
import net.fabricmc.fabric.api.networking.v1.ServerPlayNetworking;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.network.ServerPlayNetworkHandler;
// IF >= fabric-1.20.5
//import net.fabricmc.fabric.api.networking.v1.PayloadTypeRegistry;
//import net.minecraft.network.RegistryByteBuf;
//import net.minecraft.network.codec.PacketCodec;
//import net.minecraft.network.packet.CustomPayload;
// ELSE
//import net.fabricmc.fabric.api.networking.v1.PacketByteBufs;
//import net.minecraft.network.PacketByteBuf;
// END IF
import net.minecraft.util.Identifier;

public final class ChatImagePacket {
// IF >= fabric-1.20.5
//    private static final CustomPayload.Id<V2Payload> C2S = new CustomPayload.Id<>(Identifier.of("chatimage", "v2_c2s"));
//    private static final CustomPayload.Id<V2Payload> S2C = new CustomPayload.Id<>(Identifier.of("chatimage", "v2_s2c"));
//
//    private record V2Payload(Id<V2Payload> id, byte[] frame) implements CustomPayload {
//        @Override
//        public Id<V2Payload> getId() {
//            return id;
//        }
//    }
//
//    private static PacketCodec<RegistryByteBuf, V2Payload> codec(CustomPayload.Id<V2Payload> id) {
//        return PacketCodec.ofStatic((buffer, packet) -> PacketBytes.write(buffer, packet.frame()),
//                buffer -> new V2Payload(id, PacketBytes.read(buffer)));
//    }
// ELSE
//    private static final Identifier C2S = new Identifier("chatimage", "v2_c2s");
//    private static final Identifier S2C = new Identifier("chatimage", "v2_s2c");
//
//    private static PacketByteBuf packet(byte[] frame) {
//        PacketByteBuf buffer = PacketByteBufs.create();
//        PacketBytes.write(buffer, frame);
//        return buffer;
//    }
// END IF

    public static void register() {
        ServerPlayConnectionEvents.DISCONNECT.register((handler, server) -> V2.serverDisconnect(handler));
// IF >= fabric-1.20.5
//        PayloadTypeRegistry.playC2S().register(C2S, codec(C2S));
//        PayloadTypeRegistry.playS2C().register(S2C, codec(S2C));
//        ServerPlayNetworking.registerGlobalReceiver(C2S, (payload, context) ->
// IF >= fabric-1.21.9
//                receive(context.server(), context.player().networkHandler, payload.frame()));
// ELSE
//                receive(context.player().getServer(), context.player().networkHandler, payload.frame()));
// END IF
// ELSE
//        ServerPlayNetworking.registerGlobalReceiver(C2S, (server, player, handler, buffer, sender) -> {
//            byte[] frame = PacketBytes.read(buffer);
//            if (frame.length != 0) server.execute(() -> receive(server, handler, frame));
//        });
// END IF
    }

    private static void receive(MinecraftServer server, ServerPlayNetworkHandler handler, byte[] frame) {
        if (server == null || handler.player.isDisconnected() || !ServerPlayNetworking.canSend(handler, S2C)) return;
        V2.serverReceive(handler, frame, reply -> server.execute(() -> {
            if (handler.player.isDisconnected() || !ServerPlayNetworking.canSend(handler, S2C)) return;
// IF >= fabric-1.20.5
//            ServerPlayNetworking.send(handler.player, new V2Payload(S2C, reply));
// ELSE
//            ServerPlayNetworking.send(handler.player, S2C, packet(reply));
// END IF
        }));
    }

    @Environment(EnvType.CLIENT)
    public static void registerClient() {
        PlaySession play = ClientRuntime.sessions();
        ClientPlayConnectionEvents.JOIN.register((handler, sender, client) -> play.join(handler));
        ClientPlayConnectionEvents.DISCONNECT.register((handler, client) -> client.execute(() -> play.leave(handler)));
// IF >= fabric-1.20.5
//        ClientPlayNetworking.registerGlobalReceiver(S2C, (payload, context) -> {
//            // The player can already belong to a new server when this callback runs.
//            Object handler = context.client().getNetworkHandler();
//            if (handler != null && context.responseSender() == ClientPlayNetworking.getSender()) {
//                V2.clientReceive(handler, payload.frame());
//            }
//        });
// ELSE
//        ClientPlayNetworking.registerGlobalReceiver(S2C, (client, handler, buffer, sender) ->
//                V2.clientReceive(handler, PacketBytes.read(buffer)));
// END IF
        // The server may advertise its C2S receiver after the join event.
        ClientTickEvents.END_CLIENT_TICK.register(client -> {
            Object handler = client.getNetworkHandler();
            if (!play.start(handler, () -> ClientPlayNetworking.canSend(C2S))) return;
            V2.connect(handler, frame -> client.execute(() -> {
                if (!play.active(handler) || handler != client.getNetworkHandler() || !ClientPlayNetworking.canSend(C2S)) return;
// IF >= fabric-1.20.5
//                ClientPlayNetworking.send(new V2Payload(C2S, frame));
// ELSE
//                ClientPlayNetworking.send(C2S, packet(frame));
// END IF
            }));
        });
    }
}
