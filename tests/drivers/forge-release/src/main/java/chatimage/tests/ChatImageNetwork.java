package chatimage.tests;

import io.github.kituin.ChatImageCode.ChatImageCode;
import io.github.kituin.ChatImageCode.ClientStorage;
import io.github.kituin.ChatImageCode.ImageAccess;
import io.github.kituin.chatimage.ChatImage;
import io.github.kituin.chatimage.tool.ChatImageStyle;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.screens.ChatScreen;
import net.minecraft.client.gui.screens.ConnectScreen;
import net.minecraft.client.gui.screens.TitleScreen;
import net.minecraft.client.multiplayer.ServerData;
import net.minecraft.client.multiplayer.resolver.ServerAddress;
import net.minecraft.network.Connection;
import net.minecraft.network.ConnectionProtocol;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import org.lwjgl.glfw.GLFW;

import java.io.IOException;
import java.net.InetSocketAddress;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.security.MessageDigest;
import java.util.HexFormat;
import java.util.Locale;
import java.util.Set;
import java.util.stream.Collectors;

import static chatimage.tests.ChatImageWire.*;

/** One real multiplayer client. The coordinator sends only actions, sequence numbers and barriers. */
public final class ChatImageNetwork {
    private static final boolean RECONNECT = "R01".equals(System.getenv("CHATIMAGE_SUITE"));
    private static final boolean DUPLEX = "R02".equals(SUITE);
    private static final boolean RAW = "R03".equals(SUITE);
    private static final boolean RESTART = "R05".equals(SUITE);
    private static int command = 1;
    private static long lastProgress = System.nanoTime();
    private static boolean closed, left, submitted;
    private static Path input;
    private static Probe chat, interruptedChat;
    private static int releasedAt;
    private static Set<Path> before;
    private static ConnectScreen joining;
    private static long loginStart;
    private static boolean checkedRead;

    // On Windows a Netty connection can remain idle during Forge login even
    // though automatic reads are enabled. Request one read on the event loop
    // only if this local login is still pending after five seconds. Never
    // change autoRead, send packets or intervene on the play connection.
    static void checkLogin(ConnectScreen screen) throws ReflectiveOperationException {
        if (joining != screen) {
            joining = screen;
            loginStart = System.nanoTime();
            checkedRead = false;
        }
        if (checkedRead || System.nanoTime() - loginStart < 5_000_000_000L) return;
        for (var field : ConnectScreen.class.getDeclaredFields()) {
            if (field.getType() != Connection.class) continue;
            field.setAccessible(true);
            var connection = (Connection) field.get(screen);
            if (connection == null || !connection.isConnected()) return;
            checkedRead = true;
            var channel = connection.channel();
            channel.eventLoop().execute(() -> {
                if (channel.isActive() && channel.config().isAutoRead()
                        && channel.attr(Connection.ATTRIBUTE_PROTOCOL).get() == ConnectionProtocol.LOGIN
                        && channel.remoteAddress() instanceof InetSocketAddress address
                        && address.getAddress().isLoopbackAddress()) {
                    System.out.println("CHATIMAGE_LOGIN_READ " + ROLE);
                    channel.read();
                }
            });
            return;
        }
    }

    private static void require(boolean ok, String reason) {
        if (!ok) throw new IllegalStateException(reason);
    }

    private static void fail(Minecraft mc, Exception error) {
        closed = true;
        error.printStackTrace();
        try {
            Files.writeString(OUT.resolve("error.txt"), "command " + command + ": " + error,
                    StandardOpenOption.CREATE_NEW);
        } catch (IOException ignored) {
            // The wire observer can already have recorded the first error.
        }
        mc.stop();
    }

    private static void acknowledge() throws IOException {
        Path dir = Files.createDirectories(OUT.resolve("acks"));
        Path tmp = Files.writeString(dir.resolve(command + ".tmp"), "ok\n", StandardOpenOption.CREATE_NEW);
        Files.move(tmp, dir.resolve(command + ".txt"));
        command++;
        submitted = false;
        lastProgress = System.nanoTime();
    }

    private static void leave(Minecraft mc) {
        left = true;
        mc.level.disconnect();
        mc.clearLevel();
        mc.setScreen(new TitleScreen());
    }

    private static String hash(Path path) throws Exception {
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(Files.readAllBytes(path)));
    }

    private static Set<Path> history() throws IOException {
        Path dir = Path.of(ChatImage.CONFIG.cachePath, "history");
        if (!Files.isDirectory(dir)) return Set.of();
        try (var files = Files.list(dir)) {
            return files.filter(p -> Files.isRegularFile(p) && !Files.isSymbolicLink(p)
                    && p.getFileName().toString().endsWith(".bin")).collect(Collectors.toSet());
        }
    }

    private static int frameCount(int n) {
        if (RECONNECT || DUPLEX || RAW || RESTART || n == 7 || n == 3 || n == 6) return 16;
        return n == 1 || n == 4 ? 1 : 4;
    }

    private static void send(Minecraft mc, String value) {
        chat = new Probe();
        mc.setScreen(chat);
        chat.submit(value);
        submitted = true;
    }

    private static void upload(Minecraft mc, int n, int barrier) throws IOException {
        input = OUT.resolve("input").resolve(DUPLEX ? "shared.gif" : n + (frameCount(n) == 1 ? ".png" : ".gif"));
        require(Files.isRegularFile(input) && input.toRealPath().equals(input), "Invalid upload fixture");
        if (!RECONNECT) step(n);
        if (DUPLEX) event("DUPLEX_BEGIN", "barrier", barrier, "file_name", input.getFileName().toString());
        else event("BEGIN", "barrier", barrier);
        send(mc, "[[CICode,url=" + ImageAccess.fileUri(input) + ",name=Probe-" + n + "]]");
    }

    private static void reconnectClient(Minecraft mc, int barrier) throws Exception {
        require(RESTART || RAW && "B".equals(ROLE), "Unexpected play reconnect");
        if (!submitted) {
            if (!disconnected || mc.getConnection() != null || mc.level != null || mc.getOverlay() != null) return;
            String host = System.getenv("CHATIMAGE_JOIN");
            require(host.matches("127\\.0\\.0\\.1:[0-9]{1,5}"), "Expected a loopback server");
            if (RAW) {
                System.setProperty("chatimage.raw", "true");
                event("RAW_ONLY", "barrier", barrier);
            }
            reconnectPlay(barrier);
            submitted = true;
            ConnectScreen.startConnecting(new TitleScreen(), mc, ServerAddress.parseString(host),
                    new ServerData("ChatImage", host, false), true);
            return;
        }
        if (!welcomed || mc.player == null || mc.level == null || mc.getOverlay() != null
                || mc.player.tickCount < 25) return;
        if (RESTART && "B".equals(ROLE)) {
            require(downloadPaused && !chat.visible && chat.samples == 0 && chat.hit != 0 &&
                    chat.ref.equals(receivedRef) && !ClientStorage.ContainImage(receivedRef)
                    && history().equals(before), "Interrupted download leaked an image or a cache entry");
            event("DISCARDED", "ref", chat.ref, "samples", chat.samples, "disk_delta", history().size() - before.size());
        }
        acknowledge();
    }

    private static void interruptUpload(Minecraft mc, int n, int barrier) throws IOException {
        require(RECONNECT && "A".equals(ROLE) && (n == 1 || n == 2), "Invalid disconnect command");
        if (!submitted) {
            Path file = OUT.resolve("input").resolve(n + "-cut.gif");
            require(Files.isRegularFile(file) && file.toRealPath().equals(file), "Invalid disconnection fixture");
            step(n);
            interrupt(barrier);
            send(mc, "[[CICode,url=" + ImageAccess.fileUri(file) + ",name=Cut-" + n + "]]");
            interruptedChat = chat;
            interruptedChat.edit("old-" + n);
        }
        if (disconnected && !welcomed && mc.getConnection() == null && mc.level == null) acknowledge();
    }

    private static void rejoin(Minecraft mc, int n, int barrier) throws IOException {
        require(RECONNECT && interruptedChat != null && !chatSent, "Unexpected reconnect or late chat submission");
        if (!submitted) {
            String host = System.getenv("CHATIMAGE_JOIN");
            require(host.matches("127\\.0\\.0\\.1:[0-9]{1,5}"), "Expected a loopback server");
            resume(barrier);
            releasedAt = 0;
            submitted = true;
            ConnectScreen.startConnecting(new TitleScreen(), mc, ServerAddress.parseString(host),
                    new ServerData("ChatImage", host, false), true);
            return;
        }
        if (!welcomed || mc.player == null || mc.level == null || mc.getOverlay() != null
                || mc.player.tickCount < 25) return;
        String draft = "new-" + n;
        if (releasedAt == 0) {
            chat = new Probe();
            mc.setScreen(chat);
            chat.edit(draft);
            releasedAt = mc.player.tickCount;
            releaseHeld();
        } else if (mc.player.tickCount - releasedAt >= 20) {
            boolean unchanged = mc.screen == chat && chat.contains(draft) && interruptedChat.contains("old-" + n);
            drained(unchanged);
            require(unchanged, "Late upload callback changed a draft");
            interruptedChat = null;
            acknowledge();
        }
    }

    private static void release(Minecraft mc, int n, int barrier) throws Exception {
        require(chatSent && input != null, "Source release before publication");
        Path saved = Files.createDirectories(OUT.resolve("moved")).resolve(n + ".bin");
        Files.move(input, saved);
        require(Files.notExists(input), "Original upload path still exists");
        event("SOURCE_MOVED", "barrier", barrier, "original_missing", true, "sha256", hash(saved));
        input = null;
        if (n == 7 && !RECONNECT) {
            leave(mc);
            event("LEFT", "barrier", barrier);
        }
    }

    private static void open(Minecraft mc, int n, int barrier) throws Exception {
        require(chat != null && mc.screen == chat, "Lost receiving chat screen");
        if (!submitted) {
            String key = receivedRef;
            require(key != null && ImageAccess.isAttachment(key) && !ClientStorage.ContainImage(key),
                    "Missing chat reference or unexpected warm cache");
            before = history();
            event("PERMITTED", "barrier", barrier);
            chat.start(key, n);
            submitted = true;
        }
        if (chat.phase != Phase.COMPLETE) return;
        var copies = history().stream().filter(path -> !before.contains(path)).toList();
        require(copies.size() == 1, "Expected one new original in the receiver's disk cache");
        Path copy = Files.createDirectories(OUT.resolve("cache")).resolve(n + ".bin");
        Files.copy(copies.get(0), copy);
        event("CACHE", "ref", chat.ref, "sha256", hash(copy));
        event("PREVIEW_DONE", "ref", chat.ref);
        acknowledge();
    }

    @SubscribeEvent
    public static void tick(TickEvent.ClientTickEvent tick) {
        if (closed || tick.phase != TickEvent.Phase.END) return;
        Minecraft mc = Minecraft.getInstance();
        try {
            if (Files.exists(OUT.resolve("stop"))) {
                closed = true;
                mc.stop();
                return;
            }
            if (mc.screen instanceof ConnectScreen screen) checkLogin(screen);
            else joining = null;
            require(System.nanoTime() - lastProgress < (RESTART ? 420L : command == 1 ? 240L : 90L) * 1_000_000_000,
                    "Timed out waiting for client action");
            Path path = OUT.resolve("commands").resolve(command + ".txt");
            if (!Files.isRegularFile(path)) return;
            String[] fields = Files.readString(path).trim().split(" ");
            require(fields.length == 3, "Invalid controller command");
            String action = fields[0];
            int n = Integer.parseInt(fields[1]);
            int barrier = Integer.parseInt(fields[2]);
            if ("STOP".equals(action)) {
                closed = true;
                if (!left && mc.level != null) leave(mc);
                acknowledge();
                mc.stop();
                return;
            }
            if ("REJOIN".equals(action)) {
                reconnectClient(mc, barrier);
                return;
            }
            require(!left, "Unexpected action after disconnect");
            if ("RESUME".equals(action)) {
                rejoin(mc, n, barrier);
                return;
            }
            if ("INTERRUPT".equals(action) && submitted) {
                interruptUpload(mc, n, barrier);
                return;
            }
            if (mc.player == null || mc.level == null || mc.getConnection() == null || mc.getOverlay() != null
                    || mc.player.tickCount < 25 || !welcomed) return;
            require(!mc.hasSingleplayerServer(), "Expected remote connection");
            if ("TEXT".equals(action)) {
                if (!submitted) {
                    require(ChatImage.CONFIG.diskCacheEnabled && ChatImage.CONFIG.maxMemoryMB == 0,
                            "Expected disk-backed image originals");
                    send(mc, "ci-" + RUN + "-" + ROLE);
                }
                if (textSent) acknowledge();
                return;
            }
            require(n >= 1 && n <= 7 && textSent && textReceived, "Missing plain chat barrier");
            switch (action) {
                case "INTERRUPT" -> interruptUpload(mc, n, barrier);
                case "ARM" -> {
                    if (!(RAW && n == 1)) step(n);
                    chat = new Probe();
                    mc.setScreen(chat);
                    acknowledge();
                }
                case "RAW_LEAVE" -> {
                    require(RAW && "B".equals(ROLE) && !Boolean.getBoolean("chatimage.raw"), "Invalid RAW transition");
                    step(n);
                    event("RAW_LEAVE", "barrier", barrier);
                    mc.level.disconnect();
                    mc.clearLevel();
                    mc.setScreen(new TitleScreen());
                    acknowledge();
                }
                case "DUAL" -> {
                    require(DUPLEX && n == 1, "Invalid duplex upload");
                    upload(mc, n, barrier);
                    acknowledge();
                }
                case "UNLOCK" -> {
                    require(DUPLEX, "Unexpected unlock");
                    unlock(barrier);
                    acknowledge();
                }
                case "SEND" -> {
                    if (!submitted) upload(mc, n, barrier);
                    if (chatSent) acknowledge();
                }
                case "MOVE" -> {
                    release(mc, n, barrier);
                    if (DUPLEX) {
                        chat = new Probe();
                        mc.setScreen(chat);
                    }
                    acknowledge();
                }
                case "CUT_DOWNLOAD" -> {
                    require(RESTART && n == 1 && "B".equals(ROLE), "Invalid download cut");
                    if (!submitted) {
                        open(mc, n, barrier);
                    } else if (downloadPaused && firstChunkAcknowledged) {
                        require(!chat.visible && chat.samples == 0, "Partial download became visible");
                        acknowledge();
                    }
                }
                case "OPEN" -> open(mc, n, barrier);
                default -> throw new IllegalArgumentException("Unexpected action " + action);
            }
        } catch (Exception error) {
            fail(mc, error);
        }
    }

    @SubscribeEvent
    public static void render(TickEvent.RenderTickEvent tick) {
        if (closed || tick.phase != TickEvent.Phase.END || chat == null) return;
        Minecraft mc = Minecraft.getInstance();
        if (mc.screen != chat || mc.getOverlay() != null) return;
        try {
            chat.sample(mc);
        } catch (Exception error) {
            fail(mc, error);
        }
    }

    private enum Phase { IDLE, HOVER, AWAY, RETURN, COMPLETE }

    /** The attachment must be found in the game's chat HUD, even when we know the wire ID. */
    private static final class Probe extends ChatScreen {
        private Phase phase = Phase.IDLE;
        private String ref, label, prefix;
        private int x, y, left, top, w, h, count, samples, ticks;
        private boolean visible;
        private long hit, first, next;
        private Path frames;
        private final ChatImageSmoke.FrameWriter writer = new ChatImageSmoke.FrameWriter();

        Probe() { super(""); }

        boolean contains(String value) {
            return input.getValue().equals(value);
        }

        void edit(String value) {
            input.setValue(value);
            require(contains(value), "Truncated test input");
        }

        void submit(String value) {
            edit(value);
            require(keyPressed(GLFW.GLFW_KEY_ENTER, 0, 0), "Chat submission was not handled");
        }

        void start(String key, int n) throws IOException {
            ref = key;
            label = "Probe-" + n;
            count = frameCount(n);
            prefix = count == 1 ? "" : count == 4 ? "gif-" : "chunks-";
            frames = Files.createDirectories(OUT.resolve("frames").resolve(Integer.toString(n)));
            phase = Phase.HOVER;
            ticks = 0;
        }

        @Override
        public void tick() {
            super.tick();
            ticks++;
        }

        private ChatImageCode at(int col, int row) {
            var style = minecraft.gui.getChat().getClickedComponentStyleAt(col, row);
            if (style == null) return null;
            var code = ChatImageStyle.resolveHover(style.getHoverEvent());
            return code != null && ref.equals(code.getUrl()) && label.equals(code.getName()) ? code : null;
        }

        private boolean locate() {
            for (int row = height - 30; row > Math.max(0, height - 120); row -= 2) {
                for (int col = 3; col < Math.min(width, 320); col += 3) {
                    if (at(col, row) == null) continue;
                    x = col;
                    y = row;
                    return true;
                }
            }
            return false;
        }

        @Override
        public void render(GuiGraphics gui, int mouseX, int mouseY, float partial) {
            boolean hover = phase == Phase.HOVER || phase == Phase.RETURN;
            if (hover && hit == 0 && ticks >= 5 && (x == 0 ? locate() : at(x, y) != null)) {
                hit = System.nanoTime();
                eventAt(hit, "HOVER", "ref", ref);
            }
            hover &= hit != 0;
            super.render(gui, hover ? x : 0, hover ? y : 0, partial);
            if (!hover || visible) return;
            var code = at(x, y);
            if (code == null) return;
            var frame = code.getFrame();
            if (frame.getId() == null || frame.getWidth() <= 0 || frame.getHeight() <= 0) return;
            w = frame.getWidth();
            h = frame.getHeight();
            var cfg = ChatImage.CONFIG;
            left = Math.min(x + 6, width - w - cfg.paddingLeft - cfg.paddingRight - 6) + cfg.paddingLeft;
            top = Math.min(y - 6, height - h - cfg.paddingTop - cfg.paddingBottom - 6) + cfg.paddingTop;
            visible = true;
        }

        void sample(Minecraft mc) throws IOException {
            long now = System.nanoTime();
            if (phase == Phase.AWAY && ticks >= 5) {
                capture(mc, prefix + "away", now, false);
                phase = Phase.RETURN;
                visible = false;
                hit = 0;
            } else if (phase == Phase.RETURN && visible) {
                capture(mc, prefix + "return", now, false);
                phase = Phase.COMPLETE;
            } else if (phase == Phase.HOVER && visible && now >= next) {
                if (samples == 0) first = now;
                String name = count == 1 ? "chart" : prefix + String.format(Locale.ROOT, "%03d", samples);
                capture(mc, name, now, samples++ > 0);
                next = now + 75_000_000L;
                if (count == 1 || now - first >= (2L * count * 300 + 1800) * 1_000_000) {
                    ticks = 0;
                    phase = Phase.AWAY;
                }
            }
        }

        private void capture(Minecraft mc, String name, long now, boolean crop) throws IOException {
            writer.capture(mc, frames, name, crop, now, hit, left, top, w, h,
                    phase == Phase.AWAY ? 0 : x, phase == Phase.AWAY ? 0 : y);
        }
    }
}
