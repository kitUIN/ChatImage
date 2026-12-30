package io.github.kituin.chatimage.network;

import io.netty.buffer.ByteBuf;

/** Each play payload contains exactly one V2 frame, without another length prefix. */
public final class PacketBytes {
    // SimpleChannel writes its discriminator as a byte or a VarInt. For 2 both
    // encodings are the V2 version byte, so other loaders see the very same frame.
    public static final int DISCRIMINATOR = 2;
    private static final int HEADER = 18;
    private static final int MAX_FRAME = 30_000;
    private static final byte[] INVALID = new byte[0];

    private PacketBytes() {
    }

    public static byte[] read(ByteBuf buffer) {
        return read(buffer, 0);
    }

    public static byte[] readAfterDiscriminator(ByteBuf buffer) {
        return read(buffer, 1);
    }

    private static byte[] read(ByteBuf buffer, int prefix) {
        int length = buffer.readableBytes();
        if (length < HEADER - prefix || length > MAX_FRAME - prefix) {
            buffer.skipBytes(length);
            return INVALID;
        }
        byte[] frame = new byte[length + prefix];
        if (prefix != 0) frame[0] = DISCRIMINATOR;
        buffer.readBytes(frame, prefix, length);
        return frame;
    }

    public static void write(ByteBuf buffer, byte[] frame) {
        write(buffer, frame, 0);
    }

    public static void writeAfterDiscriminator(ByteBuf buffer, byte[] frame) {
        write(buffer, frame, 1);
    }

    private static void write(ByteBuf buffer, byte[] frame, int prefix) {
        if (frame.length < HEADER || frame.length > MAX_FRAME || frame[0] != DISCRIMINATOR) {
            throw new IllegalArgumentException("Invalid V2 frame");
        }
        buffer.writeBytes(frame, prefix, frame.length - prefix);
    }
}