// ONLY >= neoforge-1.20.2 || >= fabric-26.1
package io.github.kituin.chatimage.network;

// IF >= *-26.1
//import net.minecraft.resources.Identifier;
// ELSE
//import net.minecraft.resources.ResourceLocation;
// END IF
// IF >= neoforge-1.20.4 || >= fabric-26.1
//import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
// END IF
// IF >= neoforge-1.20.5 || >= fabric-26.1
//import net.minecraft.network.RegistryFriendlyByteBuf;
//import net.minecraft.network.codec.StreamCodec;
//
//public record V2Payload(Type<V2Payload> type, byte[] frame) implements CustomPacketPayload {
//    public static final Type<V2Payload> C2S = new Type<>(#ResourceLocationfromNamespaceAndPath#("chatimage", "v2_c2s"));
//    public static final Type<V2Payload> S2C = new Type<>(#ResourceLocationfromNamespaceAndPath#("chatimage", "v2_s2c"));
//
//    public static StreamCodec<RegistryFriendlyByteBuf, V2Payload> codec(Type<V2Payload> type) {
//        return StreamCodec.of((buffer, packet) -> PacketBytes.write(buffer, packet.frame),
//                buffer -> new V2Payload(type, PacketBytes.read(buffer)));
//    }
// ELSE
//import net.minecraft.network.FriendlyByteBuf;
//
// IF neoforge-1.20.4
//public record V2Payload(ResourceLocation id, byte[] frame) implements CustomPacketPayload {
// ELSE
//public record V2Payload(ResourceLocation id, byte[] frame) {
// END IF
//    public static final ResourceLocation C2S = #ResourceLocationfromNamespaceAndPath#("chatimage", "v2_c2s");
//    public static final ResourceLocation S2C = #ResourceLocationfromNamespaceAndPath#("chatimage", "v2_s2c");
//
//    public void write(FriendlyByteBuf buffer) {
// IF neoforge-1.20.4
//        PacketBytes.write(buffer, frame);
// ELSE
//        PacketBytes.writeAfterDiscriminator(buffer, frame);
// END IF
//    }
// END IF
}
