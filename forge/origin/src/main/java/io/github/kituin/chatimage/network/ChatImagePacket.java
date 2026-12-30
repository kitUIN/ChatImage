package io.github.kituin.chatimage.network;

import io.github.kituin.ChatImageCode.protocol.V2;
import net.minecraft.client.Minecraft;
// IF <= forge-1.20
//import java.util.function.Supplier;
// ELSE
//import net.minecraftforge.event.network.CustomPayloadEvent;
// END IF

import static io.github.kituin.chatimage.ChatImage.MOD_ID;

/** SimpleChannel consumes and restores the V2 version byte as its discriminator. */
public final class ChatImagePacket {
    private static #SimpleChannel# c2s;
    private static #SimpleChannel# s2c;
    private final byte[] frame;

    private ChatImagePacket(byte[] frame) {
        this.frame = frame;
    }

    private ChatImagePacket(#FriendlyByteBuf# buffer) {
        this(PacketBytes.readAfterDiscriminator(buffer));
    }

    private void write(#FriendlyByteBuf# buffer) {
        PacketBytes.writeAfterDiscriminator(buffer, frame);
    }

    private static #SimpleChannel# channel(String name) {
        return #ChannelBuilder#.named(new #ResourceLocation#(MOD_ID, name))
// IF <= forge-1.20
//                .networkProtocolVersion(() -> "2")
//                .clientAcceptedVersions(version -> true)
//                .serverAcceptedVersions(version -> true)
// ELSE
//                .networkProtocolVersion(2)
//                .optional()
// END IF
                .simpleChannel();
    }

    public static void register() {
        c2s = channel("v2_c2s");
        s2c = channel("v2_s2c");
        c2s.messageBuilder(ChatImagePacket.class, PacketBytes.DISCRIMINATOR, #NetworkDirection#.PLAY_TO_SERVER)
                .encoder(ChatImagePacket::write).decoder(ChatImagePacket::new)
// IF < forge-1.19
//                .consumer(ChatImagePacket::toServer)
// ELSE
//                .consumerNetworkThread(ChatImagePacket::toServer)
// END IF
                .add();
        s2c.messageBuilder(ChatImagePacket.class, PacketBytes.DISCRIMINATOR, #NetworkDirection#.PLAY_TO_CLIENT)
                .encoder(ChatImagePacket::write).decoder(ChatImagePacket::new)
// IF < forge-1.19
//                .consumer(ChatImagePacket::toClient)
// ELSE
//                .consumerNetworkThread(ChatImagePacket::toClient)
// END IF
                .add();
    }

// IF <= forge-1.20
//    private boolean toServer(Supplier<#NetworkEvent#.Context> supplier) {
//        #NetworkEvent#.Context context = supplier.get();
// IF <= forge-1.19
//        if (frame.length != 0 && canReplyV2(context.getNetworkManager())) {
// ELSE
//        if (frame.length != 0 && (context.getNetworkManager().isMemoryConnection()
//                || s2c.isRemotePresent(context.getNetworkManager()))) {
// END IF
// ELSE
//    private boolean toServer(CustomPayloadEvent.Context context) {
//        if (frame.length != 0 && (context.getConnection().isMemoryConnection()
//                || s2c.isRemotePresent(context.getConnection()))) {
// END IF
            context.enqueueWork(() -> receive(context.getSender(), frame));
        }
        return true;
    }

// IF <= forge-1.20
//    private boolean toClient(Supplier<#NetworkEvent#.Context> supplier) {
//        V2.clientReceive(supplier.get().getNetworkManager(), frame);
// ELSE
//    private boolean toClient(CustomPayloadEvent.Context context) {
//        V2.clientReceive(context.getConnection(), frame);
// END IF
        return true;
    }

    private static void receive(#ServerPlayer# player, byte[] frame) {
        if (player == null || player.hasDisconnected()) return;
        // The play listener survives respawn, but never a reconnect with the same UUID.
        V2.serverReceive(player.connection, frame, reply -> player.server.execute(() -> {
            #ServerPlayer# target = player.connection.player;
            if (target.hasDisconnected()) return;
// IF <= forge-1.19
//            if (!canReplyV2(target.connection.getConnection())) return;
// END IF
// IF <= forge-1.20
//            s2c.send(#PacketDistributor#.PLAYER.with(() -> target), new ChatImagePacket(reply));
// ELSE
//            s2c.send(new ChatImagePacket(reply), #PacketDistributor#.PLAYER.with(target));
// END IF
        }));
    }

// IF <= forge-1.19
//    private static boolean canReplyV2(#ForgeConnection# connection) {
//        return connection.isMemoryConnection() || s2c.isRemotePresent(connection)
//                || V2ChannelRegistration.S2C.isRegistered(connection.channel());
//    }
//
//    private static boolean canSendV2(#ForgeConnection# connection) {
//        return connection.isMemoryConnection() || c2s.isRemotePresent(connection)
//                || V2ChannelRegistration.C2S.isRegistered(connection.channel());
//    }
// END IF

    public static void connect(PlaySession play) {
        Minecraft client = Minecraft.getInstance();
        if (client.getConnection() == null) return;
        // Other loaders advertise only inbound channels. The server checks S2C before replying.
        #ForgeConnection# connection = client.getConnection().getConnection();
// IF <= forge-1.19
//        if (!play.start(connection, () -> canSendV2(connection))) return;
// ELSE
//        if (!play.start(connection, () -> connection.isMemoryConnection() || c2s.isRemotePresent(connection))) return;
// END IF
        V2.connect(connection, frame -> client.execute(() -> {
            if (!play.active(connection) || client.getConnection() == null
                    || client.getConnection().getConnection() != connection) return;
// IF <= forge-1.19
//            if (!canSendV2(connection)) return;
// ELSE
//            if (!connection.isMemoryConnection() && !c2s.isRemotePresent(connection)) return;
// END IF
// IF <= forge-1.20
//            c2s.sendTo(new ChatImagePacket(frame), connection, #NetworkDirection#.PLAY_TO_SERVER);
// ELSE
//            c2s.send(new ChatImagePacket(frame), connection);
// END IF
        }));
    }
}
