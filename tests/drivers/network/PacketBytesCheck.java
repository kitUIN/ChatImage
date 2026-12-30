import io.github.kituin.chatimage.network.PacketBytes;
import io.github.kituin.chatimage.network.PlaySession;
import io.github.kituin.chatimage.network.V2ChannelRegistration;
import io.netty.buffer.ByteBuf;
import io.netty.buffer.Unpooled;
import io.netty.util.DefaultAttributeMap;

import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

/** Wire vectors from section 10.2, at the common Fabric, Forge and NeoForge boundary. */
public final class PacketBytesCheck {
    private static byte[] hex(String value) {
        byte[] result = new byte[value.length() / 2];
        for (int i = 0; i < result.length; i++) {
            result[i] = (byte) Integer.parseInt(value.substring(i * 2, i * 2 + 2), 16);
        }
        return result;
    }

    private static void roundTrip(byte[] frame) {
        for (boolean simpleSender : new boolean[]{true, false}) {
            for (boolean simpleReceiver : new boolean[]{true, false}) {
                roundTrip(frame, simpleSender, simpleReceiver);
            }
        }
    }

    private static void roundTrip(byte[] frame, boolean simpleSender, boolean simpleReceiver) {
        ByteBuf buffer = Unpooled.directBuffer();
        byte[] copy;
        try {
            // The Minecraft channel header is already consumed on entry to the decoder.
            buffer.writeByte(123);
            if (simpleSender) {
                buffer.writeByte(PacketBytes.DISCRIMINATOR);
                PacketBytes.writeAfterDiscriminator(buffer, frame);
            } else {
                PacketBytes.write(buffer, frame);
            }
            assert buffer.readByte() == 123;
            assert buffer.readableBytes() == frame.length;
            if (simpleReceiver) {
                assert buffer.readUnsignedByte() == PacketBytes.DISCRIMINATOR;
                copy = PacketBytes.readAfterDiscriminator(buffer);
            } else {
                copy = PacketBytes.read(buffer);
            }
            assert !buffer.isReadable();
            buffer.setZero(1, frame.length);
        } finally {
            buffer.release();
        }
        assert Arrays.equals(copy, frame) : "frame changed or still borrowed from Netty";
    }

    private static void reject(int size, boolean simple) {
        byte[] frame = new byte[size];
        if (size > 0) frame[0] = PacketBytes.DISCRIMINATOR;
        ByteBuf buffer = Unpooled.wrappedBuffer(frame);
        try {
            if (simple) {
                if (size > 0) buffer.readByte();
                assert PacketBytes.readAfterDiscriminator(buffer).length == 0;
            } else {
                assert PacketBytes.read(buffer).length == 0;
            }
            assert !buffer.isReadable();
            buffer.clear();
            try {
                if (simple) PacketBytes.writeAfterDiscriminator(buffer, frame);
                else PacketBytes.write(buffer, frame);
                throw new AssertionError("accepted invalid frame length " + size);
            } catch (IllegalArgumentException expected) {
                assert buffer.writerIndex() == 0;
            }
        } finally {
            buffer.release();
        }
    }

    private static void sessions() {
        List<Object> cleared = new ArrayList<>();
        PlaySession play = new PlaySession(cleared::add);
        Object a = new String("same player"), b = new String("same player");
        assert !play.start(a, () -> true);
        play.join(a);
        assert !play.start(a, () -> false);
        assert play.start(a, () -> true);
        play.join(a);
        assert !play.start(a, () -> true);
        play.join(b);
        assert !play.active(a);
        assert cleared.size() == 1 && cleared.get(0) == a;
        assert play.start(b, () -> true);
        play.leave(a);
        play.leave(null);
        assert play.active(b) && cleared.size() == 1;
        play.leave(b);
        play.leave(b);
        assert !play.active(b) && !play.start(b, () -> true);
        assert cleared.size() == 2 && cleared.get(1) == b;
        play.join(a);
        assert !play.start(a, () -> false);
        play.leave(a);
        assert cleared.size() == 3 : "a server without the mod still has a session cache";
    }

    private static void announce(DefaultAttributeMap connection, boolean register, String channels) {
        announce(V2ChannelRegistration.C2S, connection, register, channels);
    }

    private static void announce(V2ChannelRegistration inbound, DefaultAttributeMap connection, boolean register, String channels) {
        ByteBuf payload = Unpooled.directBuffer();
        try {
            payload.writeByte(123).writeBytes(channels.getBytes(StandardCharsets.UTF_8));
            payload.skipBytes(1);
            inbound.update(connection, payload, register);
            assert payload.readerIndex() == 1 && payload.refCnt() == 1 : "Forge must still own the full announcement";
        } finally {
            payload.release();
        }
    }

    private static void forge1165Channels() {
        DefaultAttributeMap first = new DefaultAttributeMap(), second = new DefaultAttributeMap();
        PlaySession play = new PlaySession(connection -> {});
        play.join(first);
        announce(first, true, "chatimage:v2_s2c\0chatimage:v2_c2s_extra\0other:chatimage:v2_c2s\0");
        assert !play.start(first, () -> V2ChannelRegistration.C2S.isRegistered(first));
        announce(first, true, "other:before\0chatimage:v2_c2s\0other:after\0");
        assert play.start(first, () -> V2ChannelRegistration.C2S.isRegistered(first));
        announce(first, false, "other:before\0");
        assert V2ChannelRegistration.C2S.isRegistered(first);
        announce(first, false, "chatimage:v2_c2s");
        assert !V2ChannelRegistration.C2S.isRegistered(first);
        announce(first, true, "other:channel\0chatimage:v2_c2s");
        assert V2ChannelRegistration.C2S.isRegistered(first);
        assert !play.start(first, () -> V2ChannelRegistration.C2S.isRegistered(first));
        announce(V2ChannelRegistration.S2C, second, true, "chatimage:v2_c2s\0chatimage:v2_s2c_extra");
        assert !V2ChannelRegistration.S2C.isRegistered(second);
        announce(V2ChannelRegistration.S2C, second, true, "other:test\0chatimage:v2_s2c");
        assert V2ChannelRegistration.S2C.isRegistered(second);
        assert !V2ChannelRegistration.S2C.isRegistered(first);
        announce(V2ChannelRegistration.S2C, second, false, "chatimage:v2_s2c\0other:after");
        assert !V2ChannelRegistration.S2C.isRegistered(second);
        assert V2ChannelRegistration.C2S.isRegistered(first);
        play.join(second);
        assert !play.start(second, () -> V2ChannelRegistration.C2S.isRegistered(second));
    }

    public static void main(String[] args) {
        String id = "00112233445546778899aabbccddeeff";
        roundTrip(hex("02010000000000000000000000000000000000038080800580c00108"));
        roundTrip(hex("0220" + id + "010001017f"));
        roundTrip(hex("0221" + id + "02"));
        roundTrip(hex("0222" + id));
        byte[] maximum = new byte[30_000];
        maximum[0] = 2;
        roundTrip(maximum);
        for (int size : new int[]{0, 1, 17, 30_001, 100_000}) {
            reject(size, true);
            reject(size, false);
        }
        sessions();
        forge1165Channels();
    }
}
