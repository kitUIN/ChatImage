import com.google.gson.Gson;
import io.github.kituin.ChatImageCode.*;
import io.github.kituin.ChatImageCode.protocol.Frame;
import io.github.kituin.ChatImageCode.protocol.V2;

import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;
import java.util.function.Consumer;

import static io.github.kituin.ChatImageCode.protocol.Frame.*;

/** Faults affect only this JVM's byte-array pipe between the packaged V2 peers. */
final class V2FaultCheck {
    enum Action {
        CONTROL("control", false, 0),
        HOLD("F01", false, STORED), CANCEL_HELD("F01", false, STORED), REJOIN("F01", false, STORED),
        DROP_STORED("F02", false, STORED), REPEAT_FIN("F02", true, FIN), REPEAT_DOWNLOAD_FIN("F02", false, FIN),
        REORDER("F03", true, DATA), DUPLICATE("F03", true, DATA),
        GAP("F03", true, DATA), EXHAUST("F03", true, DATA), CONFLICT("F03", true, DATA),
        CORRUPT("F05", false, DATA), REUSE_ON("F06", true, PUT), REUSE_OFF("F06", true, PUT);

        final String test;
        final boolean c2s;
        final int type;

        Action(String test, boolean c2s, int type) {
            this.test = test;
            this.c2s = c2s;
            this.type = type;
        }
    }

    private static void require(boolean ok, String reason) {
        if (!ok) throw new AssertionError(reason);
    }

    private static <T> T take(BlockingQueue<T> queue, String reason) throws InterruptedException {
        T result = queue.poll(12, TimeUnit.SECONDS);
        require(result != null, reason);
        return result;
    }

    private static final class Pipe implements AutoCloseable {
        final Action action;
        final int generation, occurrence;
        final Object link = new Object();
        final BlockingQueue<byte[]> held = new LinkedBlockingQueue<>();
        final BlockingQueue<Frame> stored = new LinkedBlockingQueue<>();
        final BlockingQueue<Frame> receipts = new LinkedBlockingQueue<>();
        final BlockingQueue<Frame> errors = new LinkedBlockingQueue<>();
        volatile int observed, hits, data, repairs, suppressed, hellos, welcomes, features;
        byte[] reordered;

        Pipe(Action action, int generation) {
            this.action = action;
            this.generation = generation;
            this.occurrence = action.test.equals("F06") ? 2 : 1;
            System.setProperty("chatimage.reuse", Boolean.toString(action == Action.REUSE_ON));
            V2.connect(link, bytes -> relay(true, bytes, request ->
                    V2.serverReceive(link, request, reply -> relay(false, reply, body -> V2.clientReceive(link, body)))));
        }

        // One worker owns the relay. Never block it waiting for its own reply.
        void relay(boolean c2s, byte[] bytes, Consumer<byte[]> forward) {
            Frame f = decode(bytes);
            if (f.type == HELLO) hellos++;
            if (f.type == WELCOME) {
                welcomes++;
                features = f.features;
            }
            if (c2s && f.type == DATA) data++;
            if (f.type == NACK) repairs++;
            if (f.type == STORED) stored.add(f);
            if (f.type == RECEIVED) receipts.add(f);
            if (f.type == ERROR) errors.add(f);
            if (action == Action.EXHAUST && hits == 1 && c2s && f.type == DATA && f.index == 0) {
                suppressed++;
                return;
            }
            if (generation == 1 && c2s == action.c2s && f.type == action.type && ++observed == occurrence) {
                hits++;
                switch (action) {
                    case HOLD: case CANCEL_HELD: case REJOIN:
                        held.add(bytes);
                        return;
                    case GAP: case EXHAUST: case DROP_STORED:
                        return;
                    case REORDER:
                        reordered = bytes;
                        return;
                    case REPEAT_FIN: case REPEAT_DOWNLOAD_FIN: case DUPLICATE:
                        forward.accept(bytes);
                        break;
                    case CONFLICT: case CORRUPT:
                        if (action == Action.CONFLICT) forward.accept(bytes);
                        byte[] changed = f.unpack(features);
                        changed[0] ^= 1;
                        forward.accept(Frame.data(f.id, f.index, changed, RAW).encode());
                        return;
                    default:
                        break;
                }
            }
            forward.accept(bytes);
            if (c2s && f.type == DATA && reordered != null) {
                forward.accept(reordered);
                reordered = null;
            }
        }

        @Override public void close() {
            V2.disconnect(link);
            V2.serverDisconnect(link);
            ClientStorage.clear();
        }
    }

    private final Path source = Paths.get("chunks.gif");
    private final byte[] original;
    private final long seed;
    private final BufferedWriter report;

    private V2FaultCheck(long seed, BufferedWriter report) throws IOException {
        this.seed = seed;
        this.report = report;
        original = Files.readAllBytes(source);
        require(original.length > MAX_CHUNK, "multi-chunk fixture required");
    }

    static void run(long seed, boolean nativeCodecs) throws Exception {
        ChatImageConfig config = new ChatImageConfig();
        config.maxMemoryMB = 0;
        ClientStorage.configure(config);
        String name = nativeCodecs ? "zstd.jsonl" : "faults.jsonl";
        try (BufferedWriter report = Files.newBufferedWriter(Paths.get(name), StandardCharsets.UTF_8,
                StandardOpenOption.CREATE_NEW)) {
            V2FaultCheck check = new V2FaultCheck(seed, report);
            if (nativeCodecs) {
                check.codecChecks();
                require((codecs() & ZSTD) != 0, "explicitly supplied Zstd provider unavailable");
                return;
            }
            check.exercise(Action.CONTROL);
            check.boundaries();
            check.codecChecks();
            for (Action action : Action.values()) {
                if (action != Action.CONTROL) check.exercise(action);
            }
        } finally {
            V2.stopServer();
        }
    }

    private void record(Map<String, Object> row) throws IOException {
        row.put("seed", seed);
        report.write(new Gson().toJson(row));
        report.newLine();
        report.flush();
    }

    private void exercise(Action action) throws Exception {
        Map<String, Object> row = new LinkedHashMap<>();
        row.put("case_id", action.test);
        row.put("action", action.name());
        row.put("frame", action.type);
        row.put("direction", action.c2s ? "C2S" : "S2C");
        row.put("terminal", "FAILED");
        try (Pipe pipe = new Pipe(action, 1)) {
            try {
                if (action.test.equals("F06")) {
                    reuse(pipe);
                } else {
                    submit(pipe);
                }
                require(pipe.hits == (action == Action.CONTROL ? 0 : 1), "missed trigger " + action);
                require(pipe.hellos == 1 && pipe.welcomes == 1, "handshake count");
                if (action == Action.GAP) require(pipe.repairs > 0, "missing NACK");
                if (action == Action.EXHAUST) row.put("terminal", "TIMEOUT");
                else if (action == Action.CONFLICT || action == Action.CORRUPT) row.put("terminal", "INTEGRITY_FAILED");
                else if (action == Action.CANCEL_HELD || action == Action.REJOIN) row.put("terminal", "CANCELLED");
                else row.put("terminal", "RECEIVED");
            } finally {
                row.put("generation", pipe.generation);
                row.put("occurrence", pipe.occurrence);
                row.put("hits", pipe.hits);
                row.put("upload_data", pipe.data);
                row.put("nacks", pipe.repairs);
                row.put("suppressed_retries", pipe.suppressed);
                row.put("features", pipe.features);
                record(row);
            }
        }
    }

    private void submit(Pipe pipe) throws Exception {
        Action action = pipe.action;
        ImageAccess.Draft draft = new ImageAccess.Draft();
        BlockingQueue<Runnable> game = new LinkedBlockingQueue<>();
        List<String> sent = new ArrayList<>();
        String input = "[[CICode,url=" + ImageAccess.fileUri(source) + "]]";
        String text = draft.select(input, "", "");
        require(!text.isEmpty() && draft.intercept(text, true, game::add, sent::add), "draft not held");
        if (action.test.equals("F01")) {
            byte[] held = take(pipe.held, "missing STORED");
            require(game.isEmpty() && sent.isEmpty(), "submitted before STORED");
            if (action == Action.CANCEL_HELD) require(draft.cancelPending(), "nothing to cancel");
            if (action == Action.REJOIN) {
                V2.disconnect(pipe.link);
                V2.serverDisconnect(pipe.link);
                try (Pipe fresh = new Pipe(action, 2)) {
                    V2.clientReceive(pipe.link, held);
                    take(game, "old session callback").run();
                    require(sent.isEmpty(), "old chat after rejoin");
                    String message = "new " + draft.select(input, "", "");
                    require(draft.intercept(message, true, game::add, sent::add), "replacement not held");
                    take(game, "new session callback").run();
                    require(fresh.hellos == 1 && fresh.welcomes == 1 && sent.size() == 1
                            && sent.get(0).startsWith("new ") && sent.get(0).contains(take(fresh.stored, "new ref").ref),
                            "replacement draft damaged");
                }
                return;
            }
            V2.clientReceive(pipe.link, held);
        }
        if (action == Action.EXHAUST) {
            // Two repair attempts, then bounded FIN retries at five-second intervals.
            Runnable callback = game.poll(30, TimeUnit.SECONDS);
            require(callback != null, "missing timeout callback");
            callback.run();
            require(pipe.repairs == 2 && pipe.suppressed == 2 && sent.isEmpty() && pipe.stored.isEmpty()
                    && take(pipe.errors, "no timeout error").code == TIMEOUT, "unbounded repair or false commit");
            return;
        }
        take(game, "draft completion " + action).run();
        if (action == Action.CANCEL_HELD || action == Action.CONFLICT) {
            require(sent.isEmpty(), "invalid chat after cancellation or corruption");
            if (action == Action.CONFLICT) {
                require(take(pipe.errors, "no conflict error").code == INTEGRITY_FAILED && pipe.stored.isEmpty(),
                        "conflicting duplicate committed");
            } else {
                String replacement = "new " + draft.select(input, "", "");
                require(draft.intercept(replacement, true, game::add, sent::add), "replacement not held");
                take(game, "new draft completion").run();
                require(sent.size() == 1 && sent.get(0).startsWith("new "), "late callback rewrote draft");
            }
            return;
        }
        Frame first = take(pipe.stored, "missing STORED");
        if (action == Action.DROP_STORED || action == Action.REPEAT_FIN) {
            Frame repeat = take(pipe.stored, "no terminal replay");
            require(Arrays.equals(first.encode(), repeat.encode()), "replay issued another attachment");
        }
        require(pipe.stored.isEmpty() && sent.size() == 1 && sent.get(0).contains(first.ref)
                && !ImageAccess.containsLocalUri(sent.get(0)), "incorrect chat");
        download(pipe, first.ref);
        require(game.isEmpty(), "duplicate chat callback");
    }

    private void download(Pipe pipe, String ref) throws Exception {
        ClientStorage.clear();
        V2.request(ref);
        if (pipe.action == Action.CORRUPT) {
            require(take(pipe.errors, "no integrity error").code == INTEGRITY_FAILED
                    && pipe.receipts.isEmpty() && !ClientStorage.ContainImageAndCheck(ref), "corrupt cache hit");
        } else {
            Frame receipt = take(pipe.receipts, "no RECEIVED");
            if (pipe.action == Action.REPEAT_DOWNLOAD_FIN) {
                require(Arrays.equals(receipt.encode(), take(pipe.receipts, "no receipt replay").encode()),
                        "receipt replay changed");
            }
            require(pipe.receipts.isEmpty(), "extra RECEIVED");
        }
        try (DirectoryStream<Path> files = Files.newDirectoryStream(Paths.get("ChatImageCache/history"), "*.bin")) {
            int count = 0;
            for (Path file : files) {
                require(Arrays.equals(original, Files.readAllBytes(file)), "cache content mismatch");
                count++;
            }
            require(count == (pipe.action == Action.CORRUPT ? 0 : 1), "cache commit count");
        }
    }

    private void reuse(Pipe pipe) throws Exception {
        boolean enabled = pipe.action == Action.REUSE_ON;
        String first = V2.upload(source).get(10, TimeUnit.SECONDS).ref;
        int count = pipe.data;
        require(count == chunks(original.length, MAX_CHUNK) && enabled == ((pipe.features & REUSE) != 0),
                "initial upload or negotiation missing");
        String next = V2.upload(source).get(10, TimeUnit.SECONDS).ref;
        require(!next.equals(first) && pipe.data == (enabled ? count : 2 * count), "wrong reuse decision");
        download(pipe, next);
        if (enabled) {
            V2.disconnect(pipe.link);
            V2.serverDisconnect(pipe.link);
            try (Pipe fresh = new Pipe(pipe.action, 2)) {
                String other = V2.upload(source).get(10, TimeUnit.SECONDS).ref;
                require(!other.equals(next) && !other.equals(first) && fresh.data == count, "cross-session reuse");
            }
        }
    }

    private void boundaries() throws Exception {
        Map<String, Object> row = new LinkedHashMap<>();
        row.put("case_id", "F04");
        row.put("action", "BOUNDARIES");
        row.put("terminal", "FAILED");
        try {
            int[] lengths = {1, MAX_CHUNK - 1, MAX_CHUNK, MAX_CHUNK + 1, 2 * MAX_CHUNK};
            int[] expected = {1, 1, 1, 2, 2};
            UUID id = new UUID(1, seed);
            for (int k = 0; k < lengths.length; k++) {
                int size = lengths[k];
                int count = chunks(size, MAX_CHUNK);
                require(count == expected[k], "bad chunk count");
                int total = 0;
                for (int i = 0; i < count; i++) {
                    byte[] raw = new byte[Math.min(MAX_CHUNK, size - total)];
                    Frame f = decode(Frame.data(id, i, raw, RAW).encode());
                    require(f.index == i && f.rawLen > 0 && Arrays.equals(raw, f.unpack(RAW)), "invalid slice");
                    total += f.rawLen;
                }
                require(total == size, "boundary bytes");
            }
            for (int invalid : new int[]{0, MAX_FILE + 1}) {
                try {
                    chunks(invalid, MAX_CHUNK);
                    throw new AssertionError("accepted illegal length");
                } catch (Invalid expectedFailure) {
                    require(expectedFailure.code == LIMIT_EXCEEDED, "wrong size failure");
                }
            }
            row.put("lengths", lengths);
            row.put("chunks", expected);
            row.put("terminal", "VERIFIED");
        } finally {
            record(row);
        }
    }

    private void codecChecks() throws IOException {
        Map<String, Object> row = new LinkedHashMap<>();
        row.put("case_id", "F05");
        row.put("action", "CODECS");
        row.put("terminal", "FAILED");
        try {
            byte[] compressible = new byte[MAX_CHUNK];
            for (int codec : new int[]{RAW, GZIP, ZSTD}) {
                Frame f = decode(Frame.data(new UUID(1, seed), 0, compressible, codec).encode());
                require(f.codec == (codec & codecs()) && Arrays.equals(compressible, f.unpack(codec)), "codec");
                if (f.codec != RAW) {
                    try {
                        f.unpack(RAW);
                        throw new AssertionError("accepted unnegotiated codec");
                    } catch (Invalid expectedFailure) {
                        require(expectedFailure.code == UNSUPPORTED_CODEC, "unexpected codec failure");
                    }
                }
            }
            row.put("available", codecs());
            row.put("terminal", "VERIFIED");
        } finally {
            record(row);
        }
    }
}
