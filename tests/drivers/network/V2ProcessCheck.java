import io.github.kituin.ChatImageCode.*;
import io.github.kituin.ChatImageCode.protocol.Frame;
import io.github.kituin.ChatImageCode.protocol.V2;

import java.io.*;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicInteger;

import static io.github.kituin.ChatImageCode.protocol.Frame.*;

/** Test transport only. The parent runs a server, each child owns a separate client and cache.
 * Process pipes delimit payloads with a length. Zero marks the test's simulated chat submission. */
public final class V2ProcessCheck {
    private static final String[] FILES = {"loop.gif", "chunks.gif", "sea.1, ].webp"};
    private static final DataOutputStream OUT = new DataOutputStream(System.out);
    private static final AtomicInteger gets = new AtomicInteger();
    private static final CountDownLatch receipts = new CountDownLatch(FILES.length);

    private static void require(boolean success, String reason) {
        if (!success) throw new AssertionError(reason);
    }

    private static void write(DataOutputStream out, byte[] bytes) {
        try {
            synchronized (out) {
                out.writeInt(bytes.length);
                out.write(bytes);
                out.flush();
            }
        } catch (IOException failure) {
            throw new UncheckedIOException(failure);
        }
    }

    private static byte[] read(DataInputStream in) throws IOException {
        int size = in.readInt();
        require(size == 0 || size >= 18 && size <= MAX_FRAME, "invalid payload size");
        byte[] bytes = new byte[size];
        in.readFully(bytes);
        return bytes;
    }

    private static void connect(V2Trace trace, boolean viewer) {
        Object link = new Object();
        ChatImageConfig config = new ChatImageConfig();
        config.maxMemoryMB = config.maxTextureMemoryMB = 0;
        ClientStorage.configure(config);
        ChatImageCodeInstance.CLIENT_ADAPTER = new Textures();
        V2.connect(link, bytes -> {
            Frame frame = Frame.decode(bytes);
            int type = frame.type;
            // Advertise a smaller viewer limit to exercise asymmetric transfers.
            if (viewer && type == HELLO) {
                frame.maxChunk = MAX_CHUNK / 2;
                bytes = frame.encode();
            }
            trace.frame(frame);
            if (type == GET) gets.incrementAndGet();
            write(OUT, bytes);
            if (type == RECEIVED) receipts.countDown();
        });
        Thread reader = new Thread(() -> {
            DataInputStream in = new DataInputStream(System.in);
            try {
                while (true) {
                    byte[] bytes = read(in);
                    trace.frame(Frame.decode(bytes));
                    V2.clientReceive(link, bytes);
                }
            } catch (IOException closed) {
                V2.disconnect(link);
            }
        });
        reader.setDaemon(true);
        reader.start();
    }

    private static String send(V2Trace trace) throws Exception {
        ImageAccess.Draft draft = new ImageAccess.Draft();
        StringBuilder selected = new StringBuilder();
        for (String name : FILES) {
            selected.append("[[CICode,url=").append(ImageAccess.fileUri(Paths.get(name))).append("]]");
        }
        String text = draft.select(selected.toString(), "", "", 0, true).replace("]]", ",nsfw=true]]");
        require(!text.contains("file:") && !text.isEmpty(), "path leaked into field");
        CompletableFuture<String> chat = new CompletableFuture<>();
        require(draft.intercept(text, true, Runnable::run, message -> {
            trace.event("CHAT_SENT", "message", message);
            chat.complete(message);
        }), "vanilla send not held");
        String message = chat.get(15, TimeUnit.SECONDS);
        require(!ImageAccess.containsLocalUri(message), "path or draft marker leaked into chat");
        return message;
    }

    private static void receive(String chat, V2Trace trace) throws Exception {
        trace.event("CHAT_RECEIVED", "message", chat);
        List<ChatImageCode> images = new ArrayList<>();
        java.util.regex.Matcher tags = ChatImageCode.pattern.matcher(chat);
        while (tags.find()) {
            ChatImageCode image = ChatImageCode.lazy(tags.group());
            String file = FILES[images.size()];
            require(file.substring(0, file.lastIndexOf('.')).equals(image.getName()), "wrong attachment name");
            trace.event("HOVER", "ref", image.getUrl());
            require(!image.load(false), "confirmation was bypassed");
            images.add(image);
        }
        require(images.size() == FILES.length && gets.get() == 0, "premature request");
        Set<String> loaded = new HashSet<>();
        for (int i : new int[]{0, 1, 2, 0}) {
            ChatImageCode image = images.get(i);
            ClientStorage.AddNsfw(image.getUrl(), 1);
            trace.event("CONFIRM", "ref", image.getUrl());
            long deadline = System.nanoTime() + TimeUnit.SECONDS.toNanos(10);
            while (true) {
                require(image.load(false), "confirmed image blocked");
                ChatImageFrame<?> frame = image.getFrame();
                if (frame.checkLoad()) {
                    int frames = i == 1 ? 16 : 4;
                    require(frame.estimatedBytes() == (long) frames * 128 * 96 * 4, "animation frames lost");
                    if (loaded.add(image.getUrl())) trace.cache(image.getUrl());
                    break;
                }
                require(System.nanoTime() < deadline, "preview failed " + frame.getError());
                Thread.sleep(5);
            }
        }
        require(receipts.await(5, TimeUnit.SECONDS) && gets.get() == FILES.length, "history fetched again");
    }

    // Use real GIF and WebP decoding and eviction. Texture IDs here need no game.
    private static final class Textures implements IClientAdapter {
        public <T> ChatImageFrame.TextureReader<T> loadTexture(InputStream data) {
            throw new AssertionError("unexpected PNG conversion");
        }
        @SuppressWarnings("unchecked")
        public <T> ChatImageFrame.TextureReader<T> loadTexture(java.awt.image.BufferedImage image) {
            return new ChatImageFrame.TextureReader<>((T) new Object(), image.getWidth(), image.getHeight());
        }
        public boolean supportsTextureRelease() { return true; }
        public int getTimeOut() { return 10; }
        public int getMaxFileSize() { return 10240; }
        public void checkCachePath() {}
        public <T> T getProcessMessage(int progress) { return null; }
    }

    private static String runClient(String java, String role, String message) throws Exception {
        boolean upload = role.equals("sender");
        Process child = new ProcessBuilder(java, "-Dchatimage.raw=" + !upload, "-Djava.io.tmpdir=.",
                "-cp", System.getProperty("java.class.path"), "V2ProcessCheck", role, message)
                .directory(new File(role)).redirectError(ProcessBuilder.Redirect.INHERIT).start();
        Object link = new Object();
        Set<String> stored = ConcurrentHashMap.newKeySet();
        AtomicInteger compressed = new AtomicInteger();
        int hellos = 0, requests = 0, received = 0;
        try (DataInputStream in = new DataInputStream(child.getInputStream());
             DataOutputStream out = new DataOutputStream(child.getOutputStream())) {
            while (true) {
                byte[] bytes = read(in);
                if (bytes.length == 0) break;
                Frame request = Frame.decode(bytes);
                if (request.type == HELLO) hellos++;
                if (request.type == (upload ? PUT : GET)) requests++;
                if (request.type == RECEIVED) received++;
                if (request.type == DATA && request.codec != RAW) compressed.incrementAndGet();
                V2.serverReceive(link, bytes, reply -> {
                    Frame response = Frame.decode(reply);
                    if (response.type == STORED) stored.add(response.ref);
                    if (response.type == DATA && response.codec != RAW) compressed.incrementAndGet();
                    write(out, reply);
                });
            }
            String chat = in.readUTF();
            require(child.waitFor(5, TimeUnit.SECONDS) && child.exitValue() == 0, role + " failed");
            require(hellos == 1 && requests == FILES.length, "wrong handshake or request count");
            if (upload) {
                require(stored.size() == FILES.length && stored.stream().allMatch(chat::contains), "chat before STORED");
                require(compressed.get() > 0, "expected compressed upload");
            } else {
                require(received == FILES.length && compressed.get() == 0, "viewer must receive RAW");
            }
            return chat;
        } finally {
            V2.serverDisconnect(link);
            if (child.isAlive()) child.destroyForcibly();
        }
    }

    public static void main(String[] args) throws Exception {
        if (args.length == 2 && (args[0].equals("--faults") || args[0].equals("--zstd"))) {
            ChatImageCodeInstance.CLIENT_ADAPTER = new Textures();
            V2FaultCheck.run(Long.parseLong(args[1]), args[0].equals("--zstd"));
            return;
        }
        if (args.length == 2) {
            try (V2Trace trace = new V2Trace(args[0])) {
                connect(trace, args[0].equals("viewer"));
                String chat = "";
                if (args[0].equals("sender")) chat = send(trace);
                else receive(args[1], trace);
                synchronized (OUT) {
                    OUT.writeInt(0);
                    OUT.writeUTF(chat);
                    OUT.flush();
                }
                if (args[0].equals("sender")) ClientStorage.clear();
            }
            return;
        }
        try {
            V2.startServer(Paths.get("config"));
            String chat = runClient(args[0], "sender", "");
            for (String name : FILES) Files.delete(Paths.get("sender", name));
            runClient(args[0], "viewer", chat);
        } finally {
            V2.stopServer();
        }
    }
}
