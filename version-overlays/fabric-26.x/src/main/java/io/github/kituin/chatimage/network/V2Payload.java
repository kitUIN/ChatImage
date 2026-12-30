package io.github.kituin.chatimage.network;

import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.Identifier;

/** Fabric and NeoForge share this payload and its exact wire representation. */
public record V2Payload(Type<V2Payload> type, byte[] frame) implements CustomPacketPayload {
    public static final Type<V2Payload> C2S = new Type<>(Identifier.fromNamespaceAndPath("chatimage", "v2_c2s"));
    public static final Type<V2Payload> S2C = new Type<>(Identifier.fromNamespaceAndPath("chatimage", "v2_s2c"));

    public static StreamCodec<RegistryFriendlyByteBuf, V2Payload> codec(Type<V2Payload> type) {
        return StreamCodec.of((buffer, packet) -> PacketBytes.write(buffer, packet.frame),
                buffer -> new V2Payload(type, PacketBytes.read(buffer)));
    }
}
