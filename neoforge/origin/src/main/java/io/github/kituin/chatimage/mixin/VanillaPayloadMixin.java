// ONLY neoforge-1.20.2
package io.github.kituin.chatimage.mixin;

import io.github.kituin.chatimage.network.PacketBytes;
import io.github.kituin.chatimage.network.V2Payload;
import net.minecraft.network.Connection;
import net.minecraft.network.protocol.Packet;
import net.minecraft.network.protocol.common.ClientboundCustomPayloadPacket;
import net.neoforged.neoforge.network.ICustomPacketPayloadWithBuffer;
import net.neoforged.neoforge.network.NetworkHooks;
import net.neoforged.neoforge.network.custom.payload.SimplePayload;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.ModifyVariable;

@Mixin(value = NetworkHooks.class, remap = false)
abstract class VanillaPayloadMixin {
    @ModifyVariable(method = "onCustomPayload", at = @At("HEAD"), argsOnly = true)
    private static ICustomPacketPayloadWithBuffer chatimage$restoreFirstByte(
            ICustomPacketPayloadWithBuffer value, Packet<?> packet, ICustomPacketPayloadWithBuffer original,
            Connection connection) {
        if (!(packet instanceof ClientboundCustomPayloadPacket) || !(value instanceof SimplePayload payload)
                || !NetworkHooks.isVanillaConnection(connection)) return value;

        // SimplePayload.inbound consumed the first vanilla byte as a VarInt index.
        int first = payload.packetIndex();
        boolean registration = payload.id().toString().equals("minecraft:register")
                || payload.id().toString().equals("minecraft:unregister");
        if (registration) {
            if (first <= 0 || first > 127) return value;
        } else if (!V2Payload.S2C.equals(payload.id()) || first != PacketBytes.DISCRIMINATOR) {
            return value;
        }
        var body = payload.payload();
        int length = body.readableBytes();
        // The 20.2 channel list parser only commits names terminated by a NUL.
        boolean terminate = registration && (length == 0 || body.getByte(body.writerIndex() - 1) != 0);
        byte[] bytes = new byte[1 + length + (terminate ? 1 : 0)];
        bytes[0] = (byte) first;
        body.getBytes(body.readerIndex(), bytes, 1, length);
        return new SimplePayload(bytes, payload.id(), 0);
    }
}
