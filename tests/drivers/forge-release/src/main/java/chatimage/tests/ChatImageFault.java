package chatimage.tests;

import io.github.kituin.ChatImageCode.ChatImageCode;
import io.github.kituin.ChatImageCode.ChatImageFrame;
import io.github.kituin.ChatImageCode.ClientStorage;
import io.github.kituin.ChatImageCode.ImageAccess;
import io.github.kituin.chatimage.ChatImage;
import io.github.kituin.chatimage.paste.ChatDraft;
import io.github.kituin.chatimage.tool.ChatImageStyle;
import net.minecraft.client.GuiMessage;
import net.minecraft.client.Minecraft;
import net.minecraft.client.Screenshot;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.screens.ChatScreen;
import net.minecraft.client.gui.screens.ConnectScreen;
import net.minecraft.client.gui.screens.TitleScreen;
import net.minecraft.client.renderer.texture.DynamicTexture;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import org.lwjgl.glfw.GLFW;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.security.MessageDigest;
import java.util.HexFormat;
import java.util.List;
import java.util.Map;

import static chatimage.tests.ChatImageWire.*;

/** Real chat input, play-channel observations, hover frames and cache transitions for R04/06/07. */
public final class ChatImageFault {
    private static final boolean EMPTY = "R04".equals(SUITE);
    private static final boolean DISK = "R07".equals(SUITE);
    private static final boolean SENDER = "A".equals(ROLE);
    private static final String HTTP = System.getenv("CHATIMAGE_MEDIA");
    private static final String[] refs = new String[4];
    private static final ChatImageFrame<?>[] frames = new ChatImageFrame<?>[4];
    private static final ResourceLocation[] ids = new ResourceLocation[4];
    private static int command = 1, started;
    private static long lastProgress = System.nanoTime();
    private static boolean closed, issued;
    private static Probe chat;
    private static String draft;
    private static int notices;

    private static void require(boolean ok, String error) {
        if (!ok) throw new IllegalStateException(error);
    }

    private static void fail(Minecraft mc, Exception e) {
        closed = true;
        e.printStackTrace();
        try {
            Files.writeString(OUT.resolve("error.txt"), "command " + command + ": " + e, StandardOpenOption.CREATE_NEW);
        } catch (IOException ignored) { }
        mc.stop();
    }

    private static void ack() throws IOException {
        Path dir = Files.createDirectories(OUT.resolve("acks"));
        Path tmp = Files.writeString(dir.resolve(command + ".tmp"), "ok\n", StandardOpenOption.CREATE_NEW);
        Files.move(tmp, dir.resolve(command + ".txt"));
        command++;
        issued = false;
        lastProgress = System.nanoTime();
    }

    private static void screen(Minecraft mc) {
        chat = new Probe();
        mc.setScreen(chat);
    }

    private static String hash(Path path) throws Exception {
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(Files.readAllBytes(path)));
    }

    private static Path history() {
        require("ChatImageCache".equals(ChatImage.CONFIG.cachePath), "Expected isolated history directory");
        return Path.of("ChatImageCache", "history");
    }

    private static Path source(int n) {
        return OUT.resolve("input").resolve(n + ".png");
    }

    private static void blockHistory() throws Exception {
        var cfg = ChatImage.CONFIG;
        cfg.maxTextureMemoryMB = 0;
        ClientStorage.configure(cfg);
        Path path = history();
        Files.createDirectories(path.getParent());
        if (Files.isDirectory(path) && !Files.isSymbolicLink(path)) Files.delete(path); // Only an empty test directory.
        Files.writeString(path, RUN, StandardOpenOption.CREATE_NEW);
        try {
            Files.createDirectories(path);
            throw new IllegalStateException("Disk fault not active");
        } catch (java.nio.file.FileAlreadyExistsException expected) {
            event("WRITE_BLOCKED", "memory", cfg.maxMemoryMB, "texture", cfg.maxTextureMemoryMB,
                    "disk", cfg.maxDiskCacheMB, "marker", hash(path));
        }
    }

    // Read the production cache entry without requesting a restore or installing a mock adapter.
    private static boolean hasOriginal(String ref) throws Exception {
        var active = ClientStorage.class.getDeclaredField("current");
        active.setAccessible(true);
        Object cache = active.get(null);
        synchronized (cache) {
            var entries = cache.getClass().getDeclaredField("entries");
            entries.setAccessible(true);
            Object entry = ((Map<?, ?>) entries.get(cache)).get(ref);
            var source = entry.getClass().getDeclaredField("source");
            source.setAccessible(true);
            return source.get(entry) != null;
        }
    }

    private static void verifyCache(int n) throws Exception {
        Path directory = history();
        if (DISK && n == 1) {
            require(Files.isRegularFile(directory) && !Files.isSymbolicLink(directory)
                    && RUN.equals(Files.readString(directory)) && !hasOriginal(refs[n]),
                    "Expected pinned texture with no backing copy");
            Files.move(directory, OUT.resolve("blocked.bin"));
            Files.createDirectory(directory);
            event("WRITE_RESTORED", "original", false, "marker", hash(OUT.resolve("blocked.bin")));
            return;
        }
        require(hasOriginal(refs[n]), "No backing copy for this image");
        try (var files = Files.list(directory)) {
            List<Path> copies = files.toList();
            int expected = DISK ? n - 1 : n == 3 ? 2 : 1;
            require(copies.size() == expected, "Broken or missing disk cache entries");
            String previous = n == 3 ? hash(OUT.resolve("cache-" + (DISK ? 2 : 1) + ".bin")) : "";
            int found = 0;
            for (Path copy : copies) {
                require(Files.isRegularFile(copy) && !Files.isSymbolicLink(copy)
                        && copy.getFileName().toString().endsWith(".bin"), "Unexpected cache file");
                if (previous.equals(hash(copy))) continue;
                Files.copy(copy, OUT.resolve("cache-" + n + ".bin"));
                found++;
            }
            require(found == 1, "Expected exactly one new cache entry");
            event("CACHE", "ref", refs[n], "sha256", hash(OUT.resolve("cache-" + n + ".bin")), "files", expected);
        }
    }

    private static int countNotices(Minecraft mc) throws Exception {
        var hud = mc.gui.getChat();
        String message = Component.translatable("no_attachment_channel.chatimage.exception").getString();
        int found = 0;
        for (var field : hud.getClass().getDeclaredFields()) {
            if (!List.class.isAssignableFrom(field.getType())) continue;
            field.setAccessible(true);
            if (field.get(hud) instanceof List<?> rows) {
                for (Object row : rows)
                    if (row instanceof GuiMessage msg && message.equals(msg.content().getString())) found++;
            }
        }
        return found;
    }

    private static void local(Minecraft mc) throws Exception {
        if (!issued) {
            screen(mc);
            notices = countNotices(mc);
            ((ChatDraft)(Object)chat).chatimage$insert("[[CICode,url=" + ImageAccess.fileUri(source(1)) + "]]");
            draft = chat.text();
            require(draft.startsWith("[[CICode,url=ci-draft://") && draft.endsWith("]]"), "Missing draft token");
            event("LOCAL_SUBMIT", "bytes", Files.size(source(1)), "sha256", hash(source(1)), "length", draft.length());
            chat.enter();
            started = mc.player.tickCount;
            issued = true;
        } else if (mc.player.tickCount - started >= 15) {
            require(!welcomed && mc.screen == chat && draft.equals(chat.text()), "Lost draft without channel");
            int added = countNotices(mc) - notices;
            require(added == 1, "Missing unsupported-channel notice");
            snapshot(mc, "notice");
            chat.edit(draft + "!");
            event("LOCAL_REFUSED", "length", chat.text().length(), "notices", added, "sha256", hash(OUT.resolve("notice.png")));
            ack();
        }
    }

    private static void snapshot(Minecraft mc, String name) throws IOException {
        try (var image = Screenshot.takeScreenshot(mc.getMainRenderTarget())) {
            image.writeToFile(OUT.resolve(name + ".png"));
        }
    }

    @SubscribeEvent
    public static void tick(TickEvent.ClientTickEvent tick) {
        if (closed || tick.phase != TickEvent.Phase.END) return;
        Minecraft mc = Minecraft.getInstance();
        try {
            if (mc.screen instanceof ConnectScreen login) ChatImageNetwork.checkLogin(login);
            require(System.nanoTime() - lastProgress < 240_000_000_000L, "Controller timeout");
            Path path = OUT.resolve("commands").resolve(command + ".txt");
            if (!Files.isRegularFile(path)) return;
            String[] fields = Files.readString(path).trim().split(" ");
            String action = fields[0];
            int n = Integer.parseInt(fields[1]);
            int barrier = Integer.parseInt(fields[2]);
            if (mc.player == null || mc.level == null || mc.getConnection() == null || mc.getOverlay() != null
                    || mc.player.tickCount < 25 || (!EMPTY && !welcomed)) return;
            require(!mc.hasSingleplayerServer() && (!EMPTY || !welcomed), "Unexpected connection state");
            if ("STOP".equals(action)) {
                event("STOP", "barrier", barrier);
                closed = true;
                mc.level.disconnect();
                mc.clearLevel();
                mc.setScreen(new TitleScreen());
                ack();
                mc.stop();
                return;
            }
            if ("TEXT".equals(action)) {
                if (!issued) {
                    require(ChatImage.CONFIG.diskCacheEnabled && ChatImage.CONFIG.maxMemoryMB == 0,
                            "Expected disk-backed originals");
                    screen(mc);
                    chat.edit("ci-" + RUN + "-" + ROLE);
                    chat.enter();
                    issued = true;
                }
                if (textSent) ack();
                return;
            }
            require(textSent && textReceived && n >= 1 && n <= 3, "Wait for both players");
            switch (action) {
                case "ARM" -> {
                    require(!SENDER, "Wrong receiver");
                    step(n);
                    if (DISK && n == 1) blockHistory();
                    screen(mc);
                    ack();
                }
                case "SEND" -> {
                    require(SENDER && Files.isRegularFile(source(n)), "No test source");
                    if (!issued) {
                        step(n);
                        event("BEGIN", "barrier", barrier);
                        screen(mc);
                        String url = EMPTY ? HTTP : ImageAccess.fileUri(source(n));
                        chat.edit("[[CICode,url=" + url + ",name=Probe-" + n + "]]");
                        chat.enter();
                        issued = true;
                    }
                    if (chatSent) ack();
                }
                case "MOVE" -> {
                    require(!EMPTY && SENDER && chatSent, "Source still in use");
                    Path saved = OUT.resolve("moved-" + n + ".bin");
                    Files.move(source(n), saved);
                    event("SOURCE_MOVED", "sha256", hash(saved), "original_missing", Files.notExists(source(n)));
                    ack();
                }
                case "RECEIVE" -> {
                    refs[n] = EMPTY ? HTTP : receivedRef;
                    require(!SENDER && refs[n] != null && !ClientStorage.ContainImage(refs[n]), "Missing or warm reference");
                    event("COLD", "ref", refs[n]);
                    ack();
                }
                case "LOCAL" -> local(mc);
                case "OPEN", "HOT", "EXPIRED", "RESTORE" -> {
                    int index = "HOT".equals(action) ? 1 : "RESTORE".equals(action) ? 2 : n;
                    require(!SENDER && mc.screen == chat, "Receiving chat closed");
                    if (!issued) {
                        event("PERMITTED", "operation", action, "barrier", barrier, "ref", refs[index]);
                        chat.start(index, action);
                        issued = true;
                    } else if (chat.complete) {
                        if ("EXPIRED".equals(action)) {
                            event("UNAVAILABLE", "sha256", hash(OUT.resolve("expired.png")), "ref", refs[index]);
                        } else {
                            var current = chat.frame;
                            require(current.getId() instanceof ResourceLocation, "Missing texture");
                            var id = (ResourceLocation) current.getId();
                            var textures = mc.getTextureManager();
                            require(textures.getTexture(id, null) instanceof DynamicTexture, "Texture not registered");
                            if ("OPEN".equals(action)) {
                                frames[index] = current;
                                ids[index] = id;
                                if (DISK && index == 3) {
                                    if (frames[2].getId() != null || textures.getTexture(ids[2], null) != null) return;
                                    require(frames[1].getId() != null && textures.getTexture(ids[1], null) != null
                                            && !hasOriginal(refs[1]), "Last copy was evicted");
                                    event("EVICTED", "ref", refs[2], "retained", refs[1]);
                                }
                                verifyCache(index);
                            } else if ("HOT".equals(action)) {
                                require(current == frames[1] && id.equals(ids[1]), "Hot copy unexpectedly replaced");
                            } else {
                                require(current != frames[2] && !id.equals(ids[2]), "Disk restore kept stale texture");
                            }
                            event("PREVIEW", "ref", refs[index], "texture", id.toString());
                        }
                        ack();
                    }
                }
                default -> throw new IllegalArgumentException("Invalid command");
            }
        } catch (Exception e) {
            fail(mc, e);
        }
    }

    @SubscribeEvent
    public static void render(TickEvent.RenderTickEvent tick) {
        Minecraft mc = Minecraft.getInstance();
        if (closed || tick.phase != TickEvent.Phase.END || chat == null || mc.screen != chat || mc.getOverlay() != null) return;
        try { chat.sample(mc); }
        catch (Exception error) { fail(mc, error); }
    }

    private static final class Probe extends ChatScreen {
        private final ChatImageSmoke.FrameWriter writer = new ChatImageSmoke.FrameWriter();
        private int index, x, y, ticks, phase;
        private String action;
        private long hit;
        private Path folder;
        private boolean complete;
        private ChatImageFrame<?> frame;

        Probe() { super(""); }
        String text() { return input.getValue(); }
        void edit(String value) {
            input.setValue(value);
            require(value.equals(text()), "Draft truncated");
        }
        void enter() { require(keyPressed(GLFW.GLFW_KEY_ENTER, 0, 0), "Enter ignored"); }

        void start(int index, String action) throws IOException {
            this.index = index;
            this.action = action;
            folder = Files.createDirectories(OUT.resolve(action + "-" + index));
            x = y = ticks = 0;
            hit = 0;
            phase = 1;
            frame = null;
            complete = false;
        }

        private ChatImageCode at(int col, int row) {
            var style = minecraft.gui.getChat().getClickedComponentStyleAt(col, row);
            if (style == null) return null;
            var code = ChatImageStyle.resolveHover(style.getHoverEvent());
            return code != null && refs[index].equals(code.getUrl()) && ("Probe-" + index).equals(code.getName()) ? code : null;
        }

        private boolean locate() {
            for (int row = height - 30; row > Math.max(0, height - 130); row -= 2)
                for (int col = 3; col < Math.min(width, 320); col += 3) {
                    if (at(col, row) == null) continue;
                    x = col;
                    y = row;
                    return true;
                }
            return false;
        }

        @Override public void tick() {
            super.tick();
            ticks++;
        }

        @Override public void render(GuiGraphics graphics, int mouseX, int mouseY, float partial) {
            boolean hover = phase == 1 || phase == 3;
            if (hover && hit == 0 && ticks >= 5 && (x == 0 ? locate() : at(x, y) != null)) {
                hit = System.nanoTime();
                eventAt(hit, "HOVER", "ref", refs[index]);
            }
            hover &= hit != 0;
            super.render(graphics, hover ? x : 0, hover ? y : 0, partial);
            if (hover && at(x, y) != null) frame = at(x, y).getFrame();
        }

        void sample(Minecraft mc) throws IOException {
            if (phase == 0 || hit == 0 || frame == null) return;
            if ("EXPIRED".equals(action)) {
                if (frame.getError() != ChatImageFrame.FrameError.ATTACHMENT_UNAVAILABLE || frame.getId() != null) return;
                if (ticks < 12) return;
                snapshot(mc, "expired");
                phase = 0;
                complete = true;
                return;
            }
            int w = frame.getWidth(), h = frame.getHeight();
            if (frame.getId() == null || w <= 0 || h <= 0 || phase == 2 && ticks < 5) return;
            var cfg = ChatImage.CONFIG;
            int left = Math.min(x + 6, width - w - cfg.paddingLeft - cfg.paddingRight - 6) + cfg.paddingLeft;
            int top = Math.min(y - 6, height - h - cfg.paddingTop - cfg.paddingBottom - 6) + cfg.paddingTop;
            writer.capture(mc, folder, phase == 1 ? "chart" : phase == 2 ? "away" : "return", false,
                    System.nanoTime(), hit, left, top, w, h, phase == 2 ? 0 : x, phase == 2 ? 0 : y);
            if (phase == 2) hit = 0;
            ticks = 0;
            if (++phase == 4) {
                phase = 0;
                complete = true;
            }
        }
    }
}
