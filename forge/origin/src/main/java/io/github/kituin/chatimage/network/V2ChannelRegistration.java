// ONLY <= forge-1.19
package io.github.kituin.chatimage.network;

import io.netty.buffer.ByteBuf;
import io.netty.util.AttributeKey;
import io.netty.util.AttributeMap;

import java.nio.charset.StandardCharsets;

/** Forge 36, 39 and 41 only check the FML handshake in isRemotePresent. */
public enum V2ChannelRegistration {
    C2S("chatimage:v2_c2s"),
    S2C("chatimage:v2_s2c");

    private final String name;
    private final AttributeKey<Boolean> registered;

    V2ChannelRegistration(String name) {
        this.name = name;
        registered = AttributeKey.valueOf(V2ChannelRegistration.class, name);
    }

    public boolean isRegistered(AttributeMap connection) {
        return Boolean.TRUE.equals(connection.attr(registered).get());
    }

    public void update(AttributeMap connection, ByteBuf payload, boolean register) {
        // Read this announcement only. Forge still needs the original reader index.
        int end = payload.writerIndex();
        for (int start = payload.readerIndex(); start < end; ) {
            int stop = payload.indexOf(start, end, (byte) 0);
            if (stop < 0) stop = end;
            if (stop - start == name.length() && name.equals(payload.toString(start, stop - start, StandardCharsets.UTF_8))) {
                connection.attr(registered).set(register);
                return;
            }
            start = stop + 1;
        }
    }
}
