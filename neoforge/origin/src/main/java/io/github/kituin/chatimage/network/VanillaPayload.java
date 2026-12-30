// ONLY neoforge-1.20.2
package io.github.kituin.chatimage.network;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;

/** A vanilla play payload has no NeoForge packet index before its data. */
public record VanillaPayload(ResourceLocation id, byte[] bytes) implements CustomPacketPayload {
    @Override
    public void write(FriendlyByteBuf buffer) {
        buffer.writeBytes(bytes);
    }
}
