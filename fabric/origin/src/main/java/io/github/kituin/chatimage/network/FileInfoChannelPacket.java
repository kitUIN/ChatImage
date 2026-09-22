// ONLY >= fabric-1.20.5
package io.github.kituin.chatimage.network;

import #RegistryByteBuf#;
import #PacketCodec#;
import #CustomPayload#;


public record FileInfoChannelPacket(String message) implements #CustomPayload# {

    public static final #CustomPayload.Id#<FileInfoChannelPacket> ID =
            new #CustomPayload.Id#<>(#Identifier.of#("chatimage", "file_info"));
    public static final #PacketCodec#<#RegistryByteBuf#, FileInfoChannelPacket> CODEC =
            #PacketCodec.tuple#(#PacketCodecs.STRING#, FileInfoChannelPacket::message, FileInfoChannelPacket::new);

    @Override
    public #CustomPayload.Id#<? extends #CustomPayload#> #kituin$payloadIdMethod#() {
        return ID;
    }
}
