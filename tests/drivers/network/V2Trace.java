import com.google.gson.Gson;
import io.github.kituin.ChatImageCode.protocol.Frame;

import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.*;

import static io.github.kituin.ChatImageCode.protocol.Frame.*;

/** Local observations only. No attachment body is written to the trace. */
final class V2Trace implements Closeable {
    private final String endpoint;
    private final Gson gson = new Gson();
    private final BufferedWriter out;
    private final long epoch = System.nanoTime();
    private final Set<String> history = new HashSet<>();
    private int sequence;

    V2Trace(String endpoint) throws IOException {
        this.endpoint = endpoint;
        out = Files.newBufferedWriter(Paths.get("events.jsonl"), StandardCharsets.UTF_8, StandardOpenOption.CREATE_NEW);
    }

    synchronized void event(String type, Object... fields) {
        Map<String, Object> row = new LinkedHashMap<>();
        row.put("endpoint", endpoint);
        row.put("generation", 1);
        row.put("case_id", "pipe");
        row.put("seq", ++sequence);
        row.put("monotonic_ns", System.nanoTime() - epoch);
        row.put("type", type);
        for (int i = 0; i < fields.length; i += 2) row.put((String) fields[i], fields[i + 1]);
        try {
            out.write(gson.toJson(row));
            out.newLine();
            out.flush();
        } catch (IOException failure) {
            throw new UncheckedIOException(failure);
        }
    }

    // Snapshot the actual bytes before the viewer's shutdown hook removes its cache.
    // The Python checker compares these copies independently of the protocol digest.
    void cache(String ref) throws IOException {
        List<Path> fresh = new ArrayList<>();
        try (DirectoryStream<Path> files = Files.newDirectoryStream(Paths.get("ChatImageCache/history"), "*.bin")) {
            for (Path path : files) {
                String name = path.getFileName().toString();
                if (history.add(name)) fresh.add(path);
            }
        }
        if (fresh.size() != 1) throw new AssertionError("expected exactly one new cache entry");
        Path source = fresh.get(0);
        Path evidence = Files.createDirectories(Paths.get("cache-evidence"));
        Files.copy(source, evidence.resolve(source.getFileName()));
        event("CACHE", "ref", ref, "file", source.getFileName().toString());
    }

    private static String hex(byte[] bytes) {
        StringBuilder text = new StringBuilder();
        for (byte b : bytes) text.append(Integer.toHexString(256 + (b & 255)).substring(1));
        return text.toString();
    }

    private static String digest(byte[] bytes) {
        try {
            return hex(MessageDigest.getInstance("SHA-256").digest(bytes));
        } catch (NoSuchAlgorithmException impossible) {
            throw new AssertionError(impossible);
        }
    }

    void frame(Frame frame) {
        String id = frame.id.toString().replace("-", "");
        switch (frame.type) {
            case HELLO: case WELCOME:
                event(frame.type == HELLO ? "HELLO" : "WELCOME", "features", frame.features,
                        "max_chunk", frame.maxChunk, "max_file", frame.maxFile);
                break;
            case PUT:
                event("PUT", "transfer_id", id, "size", frame.size, "sha256", hex(frame.hash));
                break;
            case ACCEPT:
                event("ACCEPT", "transfer_id", id, "chunk_size", frame.chunkSize, "start", frame.start);
                break;
            case STORED:
                event("STORED", "transfer_id", id, "ref", frame.ref, "size", frame.size,
                        "sha256", hex(frame.hash), "ttl_seconds", frame.ttlSeconds);
                break;
            case GET:
                event("GET", "transfer_id", id, "ref", frame.ref);
                break;
            case META:
                event("META", "transfer_id", id, "ref", frame.ref, "size", frame.size, "sha256", hex(frame.hash),
                        "chunk_size", frame.chunkSize, "start", frame.start);
                break;
            case DATA:
                event("DATA", "transfer_id", id, "index", frame.index, "codec", frame.codec,
                        "wire_len", frame.payload.length, "raw_len", frame.rawLen,
                        "sha256", digest(frame.unpack(frame.codec)));
                break;
            case ACK:
                event("ACK", "transfer_id", id, "next", frame.next);
                break;
            case NACK:
                event("NACK", "transfer_id", id, "missing", frame.missing);
                break;
            case FIN: case RECEIVED:
                event(frame.type == FIN ? "FIN" : "RECEIVED", "transfer_id", id);
                break;
            default:
                event("UNEXPECTED", "transfer_id", id, "frame", frame.type);
        }
    }

    @Override public synchronized void close() throws IOException {
        out.close();
    }
}
