import com.google.gson.Gson;
import io.github.kituin.ChatImageCode.ClientStorage;
import io.github.kituin.ChatImageCode.protocol.Frame;
import io.github.kituin.ChatImageCode.protocol.V2;

import java.nio.file.*;
import java.security.MessageDigest;
import java.util.*;
import java.util.concurrent.*;

import static io.github.kituin.ChatImageCode.protocol.Frame.*;

/** One sample in a standalone JVM. Many simulated connections share the packaged server's worker. */
public final class V2LoadCheck {
    private static final String[] FILES = {"chart.png", "loop.gif", "chunks.gif"};
    private final BlockingQueue<Reply> replies = new LinkedBlockingQueue<>();
    private final Map<UUID, Download> active = new HashMap<>();
    private final List<Download> requests = new ArrayList<>();
    private final int window, codec;
    private long sentBytes, receivedBytes;
    private int compressed, raw;

    private V2LoadCheck(int window, int codec) {
        this.window = window;
        this.codec = codec;
    }

    private static void require(boolean ok, String reason) {
        if (!ok) throw new AssertionError(reason);
    }

    private static final class Reply {
        final Object link;
        final byte[] bytes;
        final long at = System.nanoTime();

        Reply(Object link, byte[] bytes) {
            this.link = link;
            this.bytes = bytes;
        }
    }

    private static final class Asset {
        final byte[] bytes, digest;
        final String ref;

        Asset(Path path) throws Exception {
            bytes = Files.readAllBytes(path);
            digest = MessageDigest.getInstance("SHA-256").digest(bytes);
            ref = V2.upload(path).get(15, TimeUnit.SECONDS).ref;
        }
    }

    private static final class Download {
        final transient Asset asset;
        final transient Object link;
        final transient long start = System.nanoTime();
        final int viewer, file;
        final long startNs;
        int chunks, bytes;
        long admissionNs = -1, firstDataNs = -1, durationNs = -1;
        String status = "TIMEOUT";

        Download(Asset asset, Object link, int viewer, int file, long sampleStart) {
            this.asset = asset;
            this.link = link;
            this.viewer = viewer;
            this.file = file;
            startNs = start - sampleStart;
        }
    }

    private void send(Object link, Frame frame) {
        byte[] body = frame.encode();
        sentBytes += body.length;
        V2.serverReceive(link, body, bytes -> replies.add(new Reply(link, bytes)));
    }

    private void ack(Object link, UUID id, int next) {
        Frame response = new Frame(ACK, id);
        response.next = next;
        send(link, response);
    }

    private void accept(Reply reply) {
        receivedBytes += reply.bytes.length;
        Frame frame = decode(reply.bytes);
        Download task = active.get(frame.id);
        require(task != null && reply.link == task.link, "unknown, duplicated or crossed transfer");
        Asset asset = task.asset;
        long elapsed = reply.at - task.start;
        switch (frame.type) {
            case META:
                require(task.admissionNs < 0 && frame.ref.equals(asset.ref) && frame.start == 0
                        && frame.size == asset.bytes.length && Arrays.equals(frame.hash, asset.digest)
                        && frame.chunkSize == MAX_CHUNK, "wrong META or duplicate admission");
                task.admissionNs = elapsed;
                ack(task.link, frame.id, 0);
                break;
            case DATA:
                require(task.admissionNs >= 0 && frame.index == task.chunks
                        && frame.rawLen == Math.min(MAX_CHUNK, asset.bytes.length - task.bytes), "bad slice");
                if (task.firstDataNs < 0) task.firstDataNs = elapsed;
                if (frame.codec == RAW) raw++;
                else compressed++;
                byte[] piece = frame.unpack(codec);
                for (int i = 0; i < piece.length; i++) {
                    require(asset.bytes[task.bytes + i] == piece[i], "wrong viewer content");
                }
                task.bytes += piece.length;
                task.chunks++;
                if (task.bytes == asset.bytes.length || task.chunks % Math.min(4, window) == 0) {
                    ack(task.link, frame.id, task.chunks);
                }
                break;
            case FIN:
                require(task.bytes == asset.bytes.length, "incomplete download");
                send(task.link, new Frame(RECEIVED, frame.id));
                task.status = "RECEIVED";
                task.durationNs = System.nanoTime() - task.start;
                active.remove(frame.id);
                break;
            case ERROR:
                task.status = "ERROR_" + frame.code;
                active.remove(frame.id);
                break;
            default:
                throw new AssertionError("unexpected frame " + frame.type);
        }
    }

    private void sample(int viewers) throws Exception {
        Object publisher = new Object();
        Asset[] assets = new Asset[FILES.length];
        V2.connect(publisher, bytes -> V2.serverReceive(publisher, bytes, reply -> V2.clientReceive(publisher, reply)));
        try {
            for (int i = 0; i < FILES.length; i++) assets[i] = new Asset(Paths.get(FILES[i]));
        } finally {
            V2.disconnect(publisher);
            V2.serverDisconnect(publisher);
            ClientStorage.clear();
        }
        Object[] links = new Object[viewers];
        Set<Object> waiting = new HashSet<>();
        try {
            for (int i = 0; i < viewers; i++) {
                links[i] = new Object();
                waiting.add(links[i]);
                send(links[i], hello(codec, MAX_FILE, MAX_CHUNK, window));
            }
            while (!waiting.isEmpty()) {
                Reply reply = replies.poll(5, TimeUnit.SECONDS);
                require(reply != null && waiting.remove(reply.link), "missing or duplicate handshake");
                Frame f = decode(reply.bytes);
                require(f.type == WELCOME && f.features == codec && f.window == window && f.maxChunk == MAX_CHUNK,
                        "load configuration not negotiated");
            }

            // Timing and byte counts exclude publication and connection setup.
            sentBytes = 0;
            long start = System.nanoTime();
            for (int i = 0; i < viewers; i++) {
                for (int j = 0; j < assets.length; j++) {
                    Frame get = new Frame(GET, UUID.randomUUID());
                    get.ref = assets[j].ref;
                    Download task = new Download(assets[j], links[i], i, j, start);
                    active.put(get.id, task);
                    requests.add(task);
                    send(links[i], get);
                }
            }
            long deadline = start + TimeUnit.SECONDS.toNanos(30);
            while (!active.isEmpty()) {
                long remaining = deadline - System.nanoTime();
                if (remaining <= 0) break;
                Reply reply = replies.poll(remaining, TimeUnit.NANOSECONDS);
                if (reply == null) break;
                accept(reply);
            }
            require(replies.isEmpty() || !active.isEmpty(), "unexpected trailing reply");
            Map<String, Object> result = new LinkedHashMap<>();
            result.put("viewers", viewers);
            result.put("elapsed_ns", System.nanoTime() - start);
            result.put("c2s_bytes", sentBytes);
            result.put("s2c_bytes", receivedBytes);
            result.put("raw_chunks", raw);
            result.put("gzip_chunks", compressed);
            result.put("requests", requests);
            System.out.println(new Gson().toJson(result));
        } finally {
            for (Object link : links) if (link != null) V2.serverDisconnect(link);
        }
    }

    public static void main(String[] args) throws Exception {
        try {
            new V2LoadCheck(Integer.parseInt(args[1]), Integer.parseInt(args[2])).sample(Integer.parseInt(args[0]));
        } finally {
            V2.stopServer();
        }
    }
}
