package chatimage.tests;

import com.mojang.blaze3d.platform.NativeImage;
import io.github.kituin.ChatImageCode.ChatImageFrame;
import io.github.kituin.ChatImageCode.ClientStorage;
import io.github.kituin.ChatImageCode.ImageAccess;
import io.github.kituin.ChatImageCode.ChatImageCodeInstance;
import io.github.kituin.chatimage.integration.ChatImageLogger;
import io.github.kituin.chatimage.ChatImage;
import io.github.kituin.chatimage.tool.ChatImageStyle;
import net.minecraft.client.Minecraft;
import net.minecraft.client.Screenshot;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.screens.ChatScreen;
import net.minecraft.client.gui.screens.TitleScreen;
import net.minecraft.client.renderer.texture.DynamicTexture;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.HoverEvent;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.Difficulty;
import net.minecraft.world.level.*;
import net.minecraft.world.level.levelgen.WorldOptions;
import net.minecraft.world.level.levelgen.presets.WorldPresets;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HexFormat;
import java.util.Locale;

/** Test-only Forge 1.20.1 subscriber. Never shipped or loaded by normal clients. */
@Mod.EventBusSubscriber(modid = "chatimage", value = Dist.CLIENT)
public final class ChatImageCacheSmoke {
    private enum Step { TITLE, WORLD, SERVER, FIRST, SECOND, CLEARED, RETURN }
    private static final String ROLE = System.getenv("CHATIMAGE_ROLE");
    private static final boolean HISTORY = "smoke-history".equals(ROLE);
    private static final String PREFIX = HISTORY ? "HISTORY" : "ATTACHMENT";
    private static final String BASE = System.getenv("CHATIMAGE_MEDIA");
    private static final String RUN = System.getProperty("chatimage.test.run");
    private static final String WORLD = PREFIX + "-" + RUN;
    private static final Path OUT = Path.of(System.getenv("CHATIMAGE_EVIDENCE"));
    private static final String TAG = RUN.substring(RUN.length() - 8);
    private static final String NAME = "Attachment-" + TAG;
    private static final Path INPUT = OUT.resolve("input " + TAG + ", upload.png");
    private static final Path SAVED = OUT.resolve("preserved-source.png");
    private static String expectedSha;
    private static String key;
    private static int previousMessages;
    private static final int[] COLORS = {0xec3030, 0x2ad74b, 0x325ef0, 0xfacd20};
    private static final int W = 120, H = 60;
    private static Probe chat;
    private static Step step = Step.TITLE;
    private static int ticks, lastSample;
    private static boolean captured, closed;
    private static ResourceLocation firstId;
    private static ChatImageFrame<?> firstFrame;
    // The chat line retains the vanilla event. Its decoded CICode can change identity after hovering B.
    private static HoverEvent firstMessage;
    private static String firstUrl;

    private static void stage(Step next) {
        step = next;
        ticks = 0;
        lastSample = 0;
        captured = false;
        System.out.println(PREFIX + "_STAGE " + RUN + " " + step);
    }

    private static boolean inWorld(Minecraft mc) {
        return mc.level != null && mc.player != null && mc.hasSingleplayerServer()
                && mc.getSingleplayerServer() != null
                && WORLD.equals(mc.getSingleplayerServer().getWorldData().getLevelName());
    }

    private static void finish(Minecraft mc, String reason) {
        if (closed) return;
        closed = true;
        System.out.println(PREFIX + "_END " + RUN + " " + reason);
        if (inWorld(mc)) {
            mc.level.disconnect();
            mc.clearLevel();
        }
        mc.stop();
    }

    private static String sha256(byte[] bytes) throws NoSuchAlgorithmException {
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(bytes));
    }

    private static boolean validSource() throws IOException, NoSuchAlgorithmException {
        return Files.isRegularFile(INPUT) && !Files.isSymbolicLink(INPUT) && !Files.exists(SAVED)
                && INPUT.toRealPath().getParent().equals(OUT) && Files.size(INPUT) > 30000
                && sha256(Files.readAllBytes(INPUT)).equals(expectedSha);
    }

    private static boolean ready() throws IOException, NoSuchAlgorithmException {
        var cfg = ChatImage.CONFIG;
        if (!OUT.toRealPath().equals(OUT) || !RUN.equals(OUT.getFileName().toString())
                || !RUN.matches("[0-9]{8}-[0-9]{6}-[0-9a-f]{8}") || cfg == null
                || cfg.limitWidth != W || cfg.limitHeight != H) return false;
        if (HISTORY) {
            if (BASE == null || !BASE.matches("http://127\\.0\\.0\\.1:[0-9]+/[a-f0-9]{8}-")
                    || cfg.maxMemoryMB != 0 || cfg.maxTextureMemoryMB != 0
                    || !cfg.diskCacheEnabled || cfg.maxDiskCacheMB != 8) return false;
            System.out.println("HISTORY_CONFIG texture=0 memory=0 disk=" + cfg.maxDiskCacheMB);
            return true;
        }
        if (!"smoke-attachment".equals(ROLE) || !cfg.diskCacheEnabled || cfg.maxMemoryMB != 0) return false;
        ChatImageCodeInstance.LOGGER = new ChatImageLogger() {
            @Override public void debug(String message) {
                if (message.startsWith("[V2 ")) System.out.println(message);
                else super.debug(message);
            }
        };
        expectedSha = Files.readString(OUT.resolve("source.sha256")).trim();
        return validSource();
    }

    @SubscribeEvent
    public static void tick(TickEvent.ClientTickEvent event) throws IOException, NoSuchAlgorithmException {
        if (closed || event.phase != TickEvent.Phase.END) return;
        Minecraft mc = Minecraft.getInstance();
        if (++ticks > (chat == null ? 2400 : 700) || Files.exists(OUT.resolve("stop"))) {
            finish(mc, "timeout-or-stop-" + step);
            return;
        }
        if (step == Step.TITLE && mc.screen instanceof TitleScreen && mc.getOverlay() == null) {
            if (!ready()) {
                finish(mc, "invalid-fixture-or-config");
                return;
            }
            stage(Step.WORLD);
            var settings = new LevelSettings(WORLD, GameType.CREATIVE, false, Difficulty.PEACEFUL,
                    true, new GameRules(), WorldDataConfiguration.DEFAULT);
            mc.createWorldOpenFlows().createFreshLevel(WORLD, settings, new WorldOptions(73, false, false),
                    access -> access.registryOrThrow(Registries.WORLD_PRESET)
                            .getHolderOrThrow(WorldPresets.FLAT).value().createWorldDimensions());
            return;
        }
        if (!inWorld(mc)) return;
        if (step == Step.WORLD && mc.screen == null && mc.getOverlay() == null && mc.player.tickCount > 25) {
            chat = new Probe();
            mc.setScreen(chat);
            if (HISTORY) sendChart("A", Step.FIRST);
            else submitAttachment(mc);
        } else if (step == Step.SERVER && ticks >= 6) {
            if (mc.gui.getChat().getRecentChat().size() == previousMessages) return;
            if (!chat.editsPreserved() || !readSubmission(mc)) {
                finish(mc, "draft-or-submission-mismatch");
                return;
            }
            chat.target(key);
            stage(Step.FIRST);
        } else if (captured) {
            switch (step) {
                case FIRST -> {
                    if (HISTORY) sendChart("B", Step.SECOND);
                    else {
                        stage(Step.CLEARED);
                        chat.target(null);
                        ClientStorage.clear();
                        if (!validSource()) {
                            finish(mc, "source-replaced");
                            return;
                        }
                        // Preserve this run's generated source at a new path outside the game.
                        Files.move(INPUT, SAVED);
                        System.out.println("ATTACHMENT_CLEARED " + key);
                    }
                }
                case SECOND, CLEARED -> {
                    if (!HISTORY) {
                        if (Files.exists(INPUT)
                                || !sha256(Files.readAllBytes(SAVED)).equals(expectedSha)
                                || ClientStorage.ContainImage(key)) {
                            finish(mc, "isolation-failed");
                            return;
                        }
                        System.out.println("ATTACHMENT_REHOVER " + key);
                    }
                    // Locate the original entry. No second send, explicit load or packet request.
                    chat.target(firstUrl);
                    stage(Step.RETURN);
                }
                case RETURN -> {
                    if (!HISTORY) {
                        try (var files = Files.list(Path.of(ChatImage.CONFIG.cachePath, "history"))) {
                            var copies = files.filter(Files::isRegularFile).toList();
                            if (copies.size() != 1 || !sha256(Files.readAllBytes(copies.get(0))).equals(expectedSha)) {
                                finish(mc, "download-bytes-mismatch");
                                return;
                            }
                        }
                        System.out.println("ATTACHMENT_VERIFIED " + key + " " + Files.size(SAVED));
                    }
                    finish(mc, "complete");
                }
            }
        }
    }

    private static void sendChart(String name, Step next) {
        String url = BASE + name + ".png";
        chat.target(url);
        stage(next);
        chat.handleChatInput("[[CICode,url=" + url + ",name=History-" + name + "]]", false);
    }

    private static void submitAttachment(Minecraft mc) {
        stage(Step.SERVER);
        String uri = ImageAccess.fileUri(INPUT);
        String draft = "[[CICode,url=" + uri + ",name=" + NAME + "]]";
        if (draft.length() > 256 || !uri.contains("%20") || !uri.contains("%2C")) {
            finish(mc, "invalid-draft");
            return;
        }
        // Only the production ChatScreen submit hook is allowed to rewrite this draft.
        previousMessages = mc.gui.getChat().getRecentChat().size();
        chat.submit(draft);
        if (mc.screen != chat || mc.gui.getChat().getRecentChat().size() != previousMessages) {
            finish(mc, "premature-submit");
        }
    }

    private static boolean readSubmission(Minecraft mc) {
        var history = mc.gui.getChat().getRecentChat();
        if (history.isEmpty()) {
            return false;
        }
        String submitted = history.get(history.size() - 1);
        String prefix = "[[CICode,url=", suffix = ",name=" + NAME + "]]";
        if (!submitted.startsWith(prefix) || !submitted.endsWith(suffix)
                || submitted.length() <= prefix.length() + suffix.length()) {
            return false;
        }
        key = submitted.substring(prefix.length(), submitted.length() - suffix.length());
        if (!ImageAccess.isAttachment(key) || !key.matches("ci://[a-f0-9]{32}\\.png")) {
            return false;
        }
        System.out.println("ATTACHMENT_SUBMITTED " + key);
        return true;
    }

    @SubscribeEvent
    public static void render(TickEvent.RenderTickEvent event) throws IOException {
        if (closed || event.phase != TickEvent.Phase.END || chat == null || step == Step.SERVER || captured
                || ticks < 12 || ticks - lastSample < 5) return;
        Minecraft mc = Minecraft.getInstance();
        if (mc.screen != chat || mc.getOverlay() != null || !inWorld(mc)) return;
        lastSample = ticks;
        var manager = mc.getTextureManager();
        boolean evicted = firstFrame != null && firstFrame.getId() == null && manager.getTexture(firstId, null) == null;
        if (step == Step.CLEARED) {
            if (!evicted) return;
            try (NativeImage screen = Screenshot.takeScreenshot(mc.getMainRenderTarget())) {
                screen.writeToFile(OUT.resolve("cleared.png"));
            }
            captured = true;
            return;
        }
        if (chat.hit == null) return;
        var cfg = ChatImage.CONFIG;
        int left = Math.min(chat.x + 6, chat.width - W - cfg.paddingLeft - cfg.paddingRight - 6) + cfg.paddingLeft;
        int top = Math.min(chat.y - 6, chat.height - H - cfg.paddingTop - cfg.paddingBottom - 6) + cfg.paddingTop;
        try (NativeImage screen = Screenshot.takeScreenshot(mc.getMainRenderTarget())) {
            if (!matches(screen, left, top) || (step != Step.FIRST && !evicted)) {
                if (ticks > 300) {
                    screen.writeToFile(OUT.resolve("failed-" + step + ".png"));
                    finish(mc, step != Step.FIRST && !evicted ? "texture-not-evicted" : "preview-mismatch");
                }
                return;
            }
            // Read the frame object only after the on-screen pixels already match.
            var image = ChatImageStyle.resolveHover(chat.hit);
            ChatImageFrame<?> frame = image.getFrame();
            if (!(frame.getId() instanceof ResourceLocation id) || frame.getWidth() != W || frame.getHeight() != H
                    || !(manager.getTexture(id, null) instanceof DynamicTexture texture)) {
                finish(mc, "texture-unregistered");
                return;
            }
            if (step == Step.FIRST) {
                firstFrame = frame;
                firstMessage = chat.hit;
                firstUrl = image.getUrl();
                firstId = id;
            } else if (id.equals(firstId) || frame == firstFrame) {
                finish(mc, "texture-not-recreated");
                return;
            } else if (step == Step.RETURN && (chat.hit != firstMessage || !firstUrl.equals(image.getUrl())
                    || (!HISTORY && (Files.exists(INPUT) || !key.equals(image.getUrl()))))) {
                finish(mc, "not-original-history-entry");
                return;
            }
            if (HISTORY) {
                long originals;
                try (var files = Files.list(Path.of(cfg.cachePath, "history"))) {
                    originals = files.filter(Files::isRegularFile).count();
                }
                String label = step == Step.FIRST ? "first" : step == Step.SECOND ? "second" : "restored";
                screen.writeToFile(OUT.resolve(label + ".png"));
                System.out.printf(Locale.ROOT,
                        "HISTORY_FRAME %s %s %d %b %d %d %d %d %d %d %d%n",
                        label, id, texture.getId(), evicted, originals, left, top, W, H, chat.width, chat.height);
            } else {
                String label = step == Step.FIRST ? "uploaded" : "downloaded";
                screen.writeToFile(OUT.resolve(label + ".png"));
                System.out.printf(Locale.ROOT, "ATTACHMENT_FRAME %s %s %d %d %d %d %d %d %d%n",
                        label, id, texture.getId(), left, top, W, H, chat.width, chat.height);
            }
            captured = true;
        }
    }

    private static boolean matches(NativeImage image, int left, int top) {
        for (int index = 0; index < 4; index++) {
            int x = (left + (1 + 2 * (index % 2)) * W / 4) * image.getWidth() / chat.width;
            int y = (top + (1 + 2 * (index / 2)) * H / 4) * image.getHeight() / chat.height;
            if (x < 0 || y < 0 || x >= image.getWidth() || y >= image.getHeight()) return false;
            int abgr = image.getPixelRGBA(x, y);
            int rgb = COLORS[step == Step.SECOND ? 3 - index : index];
            for (int shift = 0; shift < 24; shift += 8) {
                if (Math.abs(((abgr >>> shift) & 255) - ((rgb >>> (16 - shift)) & 255)) > 44) return false;
            }
        }
        return true;
    }

    private static final class Probe extends ChatScreen {
        String url;
        int x, y;
        HoverEvent hit;

        Probe() { super(""); }

        void submit(String draft) {
            input.setValue(draft);
            keyPressed(257, 0, 0);
            input.setValue("Editing-" + TAG);
        }

        boolean editsPreserved() {
            return input.getValue().equals("Editing-" + TAG);
        }

        void target(String next) {
            url = next;
            hit = null;
            x = y = 0;
        }

        private HoverEvent find(int col, int row) {
            var style = minecraft.gui.getChat().getClickedComponentStyleAt(col, row);
            if (style == null) return null;
            var code = ChatImageStyle.resolveHover(style.getHoverEvent());
            return code != null && url.equals(code.getUrl()) && (HISTORY || NAME.equals(code.getName()))
                    ? style.getHoverEvent() : null;
        }

        @Override
        public void render(GuiGraphics gui, int mouseX, int mouseY, float partial) {
            if (url != null && ticks >= 6 && (hit == null || find(x, y) != hit)) {
                x = y = 0;
                search: for (int row = height - 30; row > Math.max(0, height - 120); row -= 2) {
                    for (int col = 3; col < Math.min(width, 320); col += 3) {
                        hit = find(col, row);
                        if (hit != null) {
                            x = col;
                            y = row;
                            break search;
                        }
                    }
                }
            }
            super.render(gui, x, y, partial);
        }
    }
}
