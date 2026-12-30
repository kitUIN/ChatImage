package chatimage.tests;

import io.github.kituin.ChatImageCode.ImageAccess;
import io.github.kituin.ChatImageCode.protocol.Frame;
import io.netty.buffer.ByteBuf;
import io.netty.channel.ChannelDuplexHandler;
import io.netty.channel.ChannelHandlerContext;
import io.netty.channel.ChannelPromise;
import net.minecraft.client.multiplayer.ClientPacketListener;
import net.minecraft.network.protocol.game.ClientboundCustomPayloadPacket;
import net.minecraft.network.protocol.game.ClientboundPlayerChatPacket;
import net.minecraft.network.protocol.game.ServerboundChatCommandPacket;
import net.minecraft.network.protocol.game.ServerboundChatPacket;
import net.minecraft.network.protocol.game.ServerboundCommandSuggestionPacket;
import net.minecraft.network.protocol.game.ServerboundCustomPayloadPacket;

import java.util.HexFormat;

import static chatimage.tests.ChatImageInput.record;

/** Observe actual packets on the integrated Play connection. Never send a synthetic confirmation. */
final class ChatImageInputWire extends ChannelDuplexHandler {
    private final ClientPacketListener listener;
    private volatile String holdHash;
    private volatile ClientboundCustomPayloadPacket pending;
    volatile boolean installed;
    private String heldId;

    ChatImageInputWire(ClientPacketListener listener) {
        this.listener = listener;
        listener.getConnection().channel().pipeline().addBefore("packet_handler", "input_evidence", this);
    }

    @Override
    public void handlerAdded(ChannelHandlerContext ctx) {
        installed = true;
    }

    void delay(String digest) {
        if (pending != null || holdHash != null) throw new IllegalStateException("Already holding a confirmation");
        holdHash = digest;
    }

    boolean waiting() { return pending != null; }

    // Run the original listener on the game thread, even for a now-invalid screen or connection.
    void deliver() {
        var packet = pending;
        if (packet == null) throw new IllegalStateException("Missing delayed confirmation");
        pending = null;
        record("deliver", heldId);
        packet.handle(listener);
    }

    private static Frame decode(ByteBuf source, boolean outgoing) {
        byte[] bytes = new byte[source.readableBytes()];
        source.getBytes(source.readerIndex(), bytes);
        Frame frame = Frame.decode(bytes);
        frame.checkDirection(outgoing);
        return frame;
    }

    private static String fingerprint(Frame frame) {
        return frame.id + " " + frame.size + " " + HexFormat.of().formatHex(frame.hash);
    }

    private static void observe(String action, String message) {
        if (ImageAccess.containsLocalUri(message) || message.contains("\\") || message.contains(":/") && !message.contains("ci://")) {
            record("unsafe", action);
        } else if (!action.equals("suggest") || message.startsWith("/ci_control_")) {
            record(action, message);
        }
    }

    @Override
    public void write(ChannelHandlerContext ctx, Object value, ChannelPromise promise) throws Exception {
        if (value instanceof ServerboundCustomPayloadPacket packet
                && "chatimage:v2_c2s".equals(packet.getIdentifier().toString())) {
            var frame = decode(packet.getData(), true);
            if (frame.type == Frame.PUT) record("put", fingerprint(frame));
        } else if (value instanceof ServerboundChatPacket packet) {
            observe("send", packet.message());
        } else if (value instanceof ServerboundChatCommandPacket packet) {
            observe("command", packet.command());
        } else if (value instanceof ServerboundCommandSuggestionPacket packet) {
            observe("suggest", packet.getCommand());
        }
        super.write(ctx, value, promise);
    }

    @Override
    public void channelRead(ChannelHandlerContext ctx, Object value) throws Exception {
        if (value instanceof ClientboundCustomPayloadPacket packet
                && "chatimage:v2_s2c".equals(packet.getIdentifier().toString())) {
            var payload = packet.getData();
            try {
                var frame = decode(payload, false);
                if (frame.type == Frame.STORED) {
                    String proof = fingerprint(frame) + " " + frame.ref;
                    if (HexFormat.of().formatHex(frame.hash).equals(holdHash)) {
                        holdHash = null;
                        heldId = frame.id.toString();
                        record("hold", proof);
                        pending = packet;
                        return;
                    }
                    record("stored", proof);
                }
            } finally {
                payload.release();
            }
        } else if (value instanceof ClientboundPlayerChatPacket packet) {
            observe("echo", packet.body().content());
        }
        super.channelRead(ctx, value);
    }
}
