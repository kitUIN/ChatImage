// ONLY neoforge-1.20.2
package io.github.kituin.chatimage.mixin;

import io.github.kituin.chatimage.network.VanillaPayload;
import net.minecraft.network.Connection;
import net.minecraft.network.protocol.Packet;
import net.minecraft.network.protocol.common.ServerboundCustomPayloadPacket;
import net.minecraft.resources.ResourceLocation;
import net.neoforged.neoforge.network.INetworkDirection;
import net.neoforged.neoforge.network.MCRegisterPacketHandler;
import net.neoforged.neoforge.network.NetworkHooks;
import net.neoforged.neoforge.network.PlayNetworkDirection;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;

@Mixin(value = MCRegisterPacketHandler.class, remap = false)
abstract class VanillaRegistrationMixin {
    // NeoForge 20.2 prepends index zero, which Bukkit reads as an empty channel name.
    @Redirect(method = "sendRegistry", at = @At(value = "INVOKE",
            target = "Lnet/neoforged/neoforge/network/PlayNetworkDirection;buildPacket(Lnet/neoforged/neoforge/network/INetworkDirection$PacketData;Lnet/minecraft/resources/ResourceLocation;)Lnet/minecraft/network/protocol/Packet;"))
    private Packet<?> chatimage$register(PlayNetworkDirection direction, INetworkDirection.PacketData data,
                                         ResourceLocation id, Connection connection, PlayNetworkDirection side) {
        if (direction != PlayNetworkDirection.PLAY_TO_SERVER || !NetworkHooks.isVanillaConnection(connection)) {
            return direction.buildPacket(data, id);
        }
        var channels = data.buffer();
        byte[] bytes = new byte[channels.readableBytes()];
        channels.getBytes(channels.readerIndex(), bytes);
        return new ServerboundCustomPayloadPacket(new VanillaPayload(id, bytes));
    }
}
