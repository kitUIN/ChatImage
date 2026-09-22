// ONLY >= fabric-1.20.5
package io.github.kituin.chatimage.network;

import #RegistryByteBuf#;
import #PacketCodec#;
import #CustomPayload#;


public record DownloadFileChannelPacket(String message) implements #CustomPayload# {
    /**
     * 发送文件分块到客户端通道(Map)
     */
    public static final #CustomPayload.Id#<DownloadFileChannelPacket> ID =
            new #CustomPayload.Id#<>(#Identifier.of#("chatimage", "download_file_channel"));

    public static final #PacketCodec#<#RegistryByteBuf#, DownloadFileChannelPacket> CODEC =
            #PacketCodec.tuple#(#PacketCodecs.STRING#, DownloadFileChannelPacket::message, DownloadFileChannelPacket::new);

    @Override
    public #CustomPayload.Id#<? extends #CustomPayload#> #kituin$payloadIdMethod#() {
        return ID;
    }
}
