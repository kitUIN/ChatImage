// ONLY <= forge-1.19
package io.github.kituin.chatimage.mixin;

import io.github.kituin.chatimage.network.V2ChannelRegistration;
import #NetworkDirection#;
import #NetworkEvent#;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

import java.util.function.Supplier;

// IF forge-1.16.5
//@Mixin(value = net.minecraftforge.fml.network.FMLMCRegisterPacketHandler.ChannelList.class, remap = false)
// ELSE
//@Mixin(value = net.minecraftforge.network.MCRegisterPacketHandler.ChannelList.class, remap = false)
// END IF
public abstract class ChannelRegistrationMixin {
    // Later registration events also include channels advertised by the local endpoint.
    @Inject(method = "updateFrom", at = @At("HEAD"))
    private void chatimage$trackRemoteChannels(Supplier<NetworkEvent.Context> source, #FriendlyByteBuf# payload,
                                              NetworkEvent.RegistrationChangeType change, CallbackInfo ci) {
        NetworkEvent.Context context = source.get();
        V2ChannelRegistration inbound;
        if (context.getDirection() == NetworkDirection.PLAY_TO_CLIENT) inbound = V2ChannelRegistration.C2S;
        else if (context.getDirection() == NetworkDirection.PLAY_TO_SERVER) inbound = V2ChannelRegistration.S2C;
        else return;
        inbound.update(context.getNetworkManager().channel(), payload,
                change == NetworkEvent.RegistrationChangeType.REGISTER);
    }
}
