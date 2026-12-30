package chatimage.tests;

import com.google.gson.Gson;
import io.github.kituin.ChatImageCode.protocol.Frame;
import io.netty.buffer.ByteBuf;
import io.netty.channel.ChannelDuplexHandler;
import io.netty.channel.ChannelHandlerContext;
import io.netty.channel.ChannelPromise;
import net.minecraft.client.multiplayer.ClientPacketListener;
import net.minecraft.network.protocol.game.ClientboundCustomPayloadPacket;
import net.minecraft.network.protocol.game.ClientboundPlayerChatPacket;
import net.minecraft.network.protocol.game.ServerboundChatPacket;
import net.minecraft.network.protocol.game.ServerboundCommandSuggestionPacket;
import net.minecraft.network.protocol.game.ServerboundCustomPayloadPacket;
import net.minecraftforge.client.event.ClientPlayerNetworkEvent;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.eventbus.api.EventPriority;
import net.minecraftforge.fml.loading.FMLLoader;

import java.io.BufferedWriter;
import java.io.IOException;
import java.io.UncheckedIOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HexFormat;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.UUID;
import java.util.regex.Pattern;

import static io.github.kituin.ChatImageCode.protocol.Frame.*;

/** Observes the actual play connection in the isolated client, before Forge consumes each payload. */
final class ChatImageWire extends ChannelDuplexHandler {
    static final String ROLE = System.getenv("CHATIMAGE_ROLE").substring("network-".length());
    static final String RUN = System.getProperty("chatimage.test.run");
    static final Path OUT = Path.of(System.getenv("CHATIMAGE_EVIDENCE"));
    private static final String WORLD = System.getenv("CHATIMAGE_WORLD");
    static final String SUITE = System.getenv("CHATIMAGE_SUITE");
    private static final boolean RECONNECT = "R01".equals(SUITE);
    private static volatile Runnable releaseAccept;
    static volatile int unlockBarrier;
    static volatile boolean downloadPaused, firstChunkAcknowledged;
    private static final Pattern REF = Pattern.compile("ci://[a-f0-9]{32}\\.(?:png|gif)\\b");
    private static final Gson JSON = new Gson();
    private static BufferedWriter trace;
    private static int step, sequence, generation = 1;
    static volatile String receivedRef;
    static volatile boolean welcomed, textReceived, textSent, chatSent, disconnected;

    private final UUID player;
    private final ClientPacketListener listener;
    private final int connection;
    private boolean cut;
    private static volatile int interruptBarrier, resumeBarrier;
    private static volatile String interruptedId;
    private static volatile Runnable lateDelivery;

    private ChatImageWire(ClientPlayerNetworkEvent.LoggingIn login) {
        player = login.getPlayer().getGameProfile().getId();
        listener = login.getPlayer().connection;
        connection = generation;
    }

    static void install() throws IOException {
        trace = Files.newBufferedWriter(OUT.resolve("events.jsonl"), StandardOpenOption.CREATE_NEW);
        event("LOADED", "node", System.getenv("CHATIMAGE_NODE"), "lease_id", System.getenv("CHATIMAGE_LEASE"),
                "jar_sha256", System.getenv("CHATIMAGE_EXPECTED_SHA256"),
                "runtime_mc", FMLLoader.versionInfo().mcVersion());
        // The mod starts HELLO from ClientTickEvent.END after LoggingIn.
        MinecraftForge.EVENT_BUS.addListener(EventPriority.HIGHEST, ChatImageWire::joined);
    }

    private static synchronized void joined(ClientPlayerNetworkEvent.LoggingIn login) {
        if (resumeBarrier > 0) generation++;
        var observer = new ChatImageWire(login);
        String id = identifier(observer.player);
        if (resumeBarrier > 0) {
            event("JOINED", "player", id, "world", WORLD, "barrier", resumeBarrier);
            resumeBarrier = 0;
        } else {
            event("JOINED", "player", id, "world", WORLD);
        }
        login.getConnection().channel().pipeline().addBefore("packet_handler", "chatimage_test", observer);
    }

    static synchronized void step(int number) {
        if (number <= step) throw new IllegalStateException("Unexpected step " + number);
        step = number;
        chatSent = false;
        receivedRef = null;
    }

    static synchronized void event(String kind, Object... fields) {
        eventAt(System.nanoTime(), kind, fields);
    }

    static synchronized void eventAt(long nanos, String kind, Object... fields) {
        var row = new LinkedHashMap<String, Object>();
        row.put("endpoint", ROLE);
        row.put("session_id", RUN);
        row.put("case_id", step == 0 ? "N01" : SUITE != null && SUITE.startsWith("R") ? SUITE :
                step < 4 ? "N02" : step < 7 ? "N05" : "N06");
        row.put("step", step);
        row.put("generation", generation);
        row.put("seq", ++sequence);
        row.put("monotonic_ns", nanos);
        row.put("type", kind);
        for (int i = 0; i < fields.length; i += 2) row.put((String) fields[i], fields[i + 1]);
        try {
            trace.write(JSON.toJson(row));
            trace.newLine();
            trace.flush();
        } catch (IOException failure) {
            throw new UncheckedIOException(failure);
        }
    }

    private static String identifier(UUID id) {
        return id.toString().replace("-", "");
    }

    private static String sha256(byte[] data) {
        try {
            return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(data));
        } catch (NoSuchAlgorithmException impossible) {
            throw new AssertionError(impossible);
        }
    }

    private static Frame decode(ByteBuf data, boolean outgoing) {
        byte[] bytes = new byte[data.readableBytes()];
        data.getBytes(data.readerIndex(), bytes);
        Frame frame = Frame.decode(bytes);
        frame.checkDirection(outgoing);
        return frame;
    }

    private void frame(Frame f) {
        String id = identifier(f.id);
        if (connection != generation) throw new IllegalStateException("Unexpected late network frame");
        switch (f.type) {
            case HELLO, WELCOME -> {
                event(f.type == HELLO ? "HELLO" : "WELCOME", "features", f.features,
                        "max_chunk", f.maxChunk, "max_file", f.maxFile);
                if (f.type == WELCOME) welcomed = true;
            }
            case PUT -> {
                event("PUT", "transfer_id", id, "size", f.size, "sha256", HexFormat.of().formatHex(f.hash));
                if (interruptBarrier > 0) interruptedId = id;
            }
            case ACCEPT -> event("ACCEPT", "transfer_id", id, "chunk_size", f.chunkSize, "start", f.start);
            case STORED -> event("STORED", "transfer_id", id, "ref", f.ref, "size", f.size,
                    "sha256", HexFormat.of().formatHex(f.hash), "ttl_seconds", f.ttlSeconds);
            case GET -> event("GET", "transfer_id", id, "ref", f.ref);
            case META -> event("META", "transfer_id", id, "ref", f.ref, "size", f.size,
                    "sha256", HexFormat.of().formatHex(f.hash), "chunk_size", f.chunkSize, "start", f.start);
            case DATA -> event("DATA", "transfer_id", id, "index", f.index, "codec", f.codec,
                    "wire_len", f.payload.length, "raw_len", f.rawLen, "sha256", sha256(f.unpack(f.codec)));
            case ACK -> {
                event("ACK", "transfer_id", id, "next", f.next);
                if ("R05".equals(SUITE) && "B".equals(ROLE) && connection == 1 && step == 1 && f.next == 1)
                    firstChunkAcknowledged = true;
            }
            case NACK -> event("NACK", "transfer_id", id, "missing", f.missing);
            case FIN, RECEIVED -> event(f.type == FIN ? "FIN" : "RECEIVED", "transfer_id", id);
            default -> event("UNEXPECTED", "transfer_id", id, "frame", f.type, "code", f.code);
        }
    }

    @Override
    public void write(ChannelHandlerContext ctx, Object value, ChannelPromise promise) throws Exception {
        if (value instanceof ServerboundCustomPayloadPacket packet
                && "chatimage:v2_c2s".equals(packet.getIdentifier().toString())) {
            Frame f = decode(packet.getData(), true);
            if (!cut && interruptBarrier > 0 && step == 1 && f.type == DATA && f.index == 1) {
                interruptConnection(ctx, f, null);
                promise.tryFailure(new java.nio.channels.ClosedChannelException());
                return;
            }
            if (!cut) frame(f);
        } else if (value instanceof ServerboundChatPacket packet) {
            String message = packet.message();
            boolean plain = message.equals("ci-" + RUN + "-" + ROLE);
            event(plain ? "TEXT_SENT" : "CHAT_SENT", "message", message);
            if (plain) textSent = true;
            else chatSent = true;
        } else if (value instanceof ServerboundCommandSuggestionPacket packet) {
            event("SUGGEST", "message", packet.getCommand());
        }
        super.write(ctx, value, promise);
    }

    @Override
    public void channelRead(ChannelHandlerContext ctx, Object value) throws Exception {
        if (value instanceof ClientboundCustomPayloadPacket packet
                && "chatimage:v2_s2c".equals(packet.getIdentifier().toString())) {
            // Clientbound getData() owns a new copy. Serverbound getData() above borrows the original.
            var data = packet.getData();
            try {
                Frame f = decode(data, false);
                if ("R02".equals(SUITE) && f.type == ACCEPT) {
                    // Hold each real ACCEPT at the play-channel boundary until the other
                    // server-side upload also exists. No cross-JVM timestamps are compared.
                    if (releaseAccept != null || unlockBarrier != 0) throw new IllegalStateException("Duplicate ACCEPT");
                    frame(f);
                    releaseAccept = () -> ctx.executor().execute(() -> {
                        event("UNLOCKED", "barrier", unlockBarrier, "transfer_id", identifier(f.id));
                        ctx.fireChannelRead(packet);
                        ctx.fireChannelReadComplete();
                    });
                    event("ACCEPT_HELD", "transfer_id", identifier(f.id));
                    return;
                }
                if ("R05".equals(SUITE) && "B".equals(ROLE) && step == 1 && connection == 1) {
                    if (downloadPaused) return;
                    if (f.type == DATA && f.index == 1) {
                        downloadPaused = true;
                        event("DOWNLOAD_CUT", "transfer_id", identifier(f.id), "index", f.index);
                        return;
                    }
                }
                if (!cut && interruptBarrier > 0 && step == 2 && f.type == STORED) {
                    interruptConnection(ctx, f, packet);
                    return;
                }
                if (!cut) frame(f);
            } finally {
                data.release();
            }
        } else if (value instanceof ClientboundPlayerChatPacket packet && !player.equals(packet.sender())) {
            String message = packet.body().content();
            boolean plain = message.equals("ci-" + RUN + "-" + ("A".equals(ROLE) ? "B" : "A"));
            event(plain ? "TEXT_RECEIVED" : "CHAT_RECEIVED", "message", message, "from", identifier(packet.sender()));
            if (plain) textReceived = true;
            else {
                var match = REF.matcher(message);
                if (match.find()) receivedRef = match.group();
            }
        }
        super.channelRead(ctx, value);
    }

    // R01: inject faults only on the designated sender's isolated play channel.
    static synchronized void interrupt(int barrier) {
        if (!RECONNECT || !"A".equals(ROLE) || step < 1 || step > 2 || barrier <= 0 || interruptedId != null) {
            throw new IllegalStateException("Invalid interruption");
        }
        interruptBarrier = barrier;
        event("INTERRUPT_BEGIN", "barrier", barrier);
    }

    private void interruptConnection(ChannelHandlerContext ctx, Frame f, ClientboundCustomPayloadPacket held)
            throws IOException {
        if (!identifier(f.id).equals(interruptedId)) throw new IllegalStateException("Wrong interrupted transfer");
        Map<String, Object> record = new LinkedHashMap<>();
        record.put("type", held == null ? "UPLOAD_CUT" : "STORED_HELD");
        record.put("transfer_id", interruptedId);
        record.put("barrier", interruptBarrier);
        if (held != null) {
            record.put("ref", f.ref);
            record.put("sha256", HexFormat.of().formatHex(f.hash));
            record.put("ttl_seconds", f.ttlSeconds);
            lateDelivery = () -> held.handle(listener);
        }
        Files.writeString(OUT.resolve("break-" + step + ".json"), JSON.toJson(record), StandardOpenOption.CREATE_NEW);
        cut = true;
        ctx.close();
    }

    @Override
    public void channelInactive(ChannelHandlerContext ctx) throws Exception {
        welcomed = false;
        if (connection == 1 && step == 1 && ("R05".equals(SUITE) || ("R03".equals(SUITE) && "B".equals(ROLE)))) {
            event("OFFLINE");
            disconnected = true;
        }
        if (cut) {
            event("DISCONNECTED", "transfer_id", interruptedId);
            disconnected = true;
        }
        super.channelInactive(ctx);
    }

    static synchronized void unlock(int barrier) {
        if (!"R02".equals(SUITE) || releaseAccept == null || barrier <= 0)
            throw new IllegalStateException("No simultaneous transfers to release");
        unlockBarrier = barrier;
        releaseAccept.run();
        releaseAccept = null;
    }

    static synchronized void reconnectPlay(int barrier) {
        if (!disconnected || welcomed || generation != 1 || barrier <= 0)
            throw new IllegalStateException("Expected disconnected play channel");
        disconnected = false;
        resumeBarrier = barrier;
    }

    static synchronized void resume(int barrier) {
        if (barrier <= 0 || interruptedId == null || welcomed || !disconnected) {
            throw new IllegalStateException("Not disconnected");
        }
        disconnected = false;
        interruptBarrier = 0;
        resumeBarrier = barrier;
    }

    static synchronized void releaseHeld() {
        if (interruptedId == null || !welcomed || (step == 2 && lateDelivery == null)) {
            throw new IllegalStateException("Missing reconnection or held frame");
        }
        if (lateDelivery != null) {
            lateDelivery.run();
            lateDelivery = null;
        }
    }

    static synchronized void drained(boolean unchanged) {
        if (interruptedId == null || !welcomed || lateDelivery != null) {
            throw new IllegalStateException("Missing reconnection or retained frame");
        }
        event("DRAINED", "transfer_id", interruptedId, "draft_unchanged", unchanged);
        interruptedId = null;
    }
}
