package chatimage.tests;

import com.google.gson.Gson;
import com.mojang.blaze3d.platform.ClipboardManager;
import com.mojang.blaze3d.platform.NativeImage;
import io.github.kituin.ChatImageCode.ImageAccess;
import io.github.kituin.ChatImageCode.protocol.V2;
import io.github.kituin.chatimage.ChatImage;
import io.github.kituin.chatimage.paste.ChatDraft;
import io.github.kituin.chatimage.paste.DraftController;
import io.github.kituin.chatimage.paste.WindowsPasteCompat;
import net.minecraft.client.GuiMessage;
import net.minecraft.client.Minecraft;
import net.minecraft.client.MouseHandler;
import net.minecraft.client.Screenshot;
import net.minecraft.client.gui.Gui;
import net.minecraft.client.gui.components.ChatComponent;
import net.minecraft.client.gui.screens.ChatScreen;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.gui.screens.TitleScreen;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.contents.TranslatableContents;
import net.minecraft.world.Difficulty;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.LevelSettings;
import net.minecraft.world.level.WorldDataConfiguration;
import net.minecraft.world.level.levelgen.WorldOptions;
import net.minecraft.world.level.levelgen.presets.WorldPresets;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.util.ObfuscationReflectionHelper;
import org.lwjgl.glfw.GLFW;

import javax.imageio.ImageIO;
import java.awt.datatransfer.Clipboard;
import java.awt.datatransfer.DataFlavor;
import java.awt.datatransfer.StringSelection;
import java.awt.datatransfer.Transferable;
import java.awt.datatransfer.UnsupportedFlavorException;
import java.awt.image.BufferedImage;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.HexFormat;
import java.util.List;

/** Isolated release-mode input cases. All interaction is confined to the Minecraft instance. */
public final class ChatImageInput {
    private static final String RUN = System.getProperty("chatimage.test.run");
    private static final String TAG = RUN.substring(RUN.length() - 8);
    private static final String CASE = System.getenv("CHATIMAGE_ROLE").substring("smoke-".length());
    private static final Path OUT = Path.of(System.getenv("CHATIMAGE_EVIDENCE"));
    private static final String WORLD = "Input-" + RUN;
    private static final Path NOTE = OUT.resolve("skip.txt");
    private static final Clipboard CLIP = new Clipboard("ChatImage input fixture");
    private static final List<Event> EVENTS = new ArrayList<>();
    private static final ArrayDeque<Step> STEPS = new ArrayDeque<>();
    private static Minecraft MC;
    private static String plain = "";
    private static int vanillaReads, awtReads;
    private static int ticks, captures;
    private static boolean started, closed;
    private static Probe chat;
    private static ChatImageInputWire wire;
    private static ChatImageInputWire previous;
    private static String submitted;

    public interface Isolated {}
    public static String vanillaSource() { vanillaReads++; return plain; }
    public static Clipboard imageSource() { awtReads++; return CLIP; }

    private record Event(String kind, String value) {}
    private record Evidence(String run, String id, List<Event> events) {}
    private record Step(int minimumTicks, Action action) {}
    @FunctionalInterface private interface Action { boolean perform() throws Exception; }
    @FunctionalInterface private interface Effect { void perform() throws Exception; }

    static synchronized void record(String kind, String value) {
        if (EVENTS.size() >= 128) throw new IllegalStateException("Excess input events");
        check(!value.contains("\\") && !value.toLowerCase(java.util.Locale.ROOT).contains("file:/"),
                "Private input may not be archived");
        EVENTS.add(new Event(kind, value));
    }

    private static synchronized long count(String kind) {
        return EVENTS.stream().filter(e -> e.kind.equals(kind)).count();
    }

    private static void check(boolean valid, String error) {
        if (!valid) throw new IllegalStateException(error);
    }

    private static void later(int delay, Effect effect) {
        STEPS.add(new Step(delay, () -> { effect.perform(); return true; }));
    }

    private static void until(Action action) { STEPS.add(new Step(1, action)); }

    private static String digest(Path file) throws IOException {
        try {
            return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(Files.readAllBytes(file)));
        } catch (NoSuchAlgorithmException impossible) {
            throw new AssertionError(impossible);
        }
    }

    private static void capture() throws IOException {
        String name = "input-" + ++captures + ".png";
        var path = OUT.resolve(name);
        try (NativeImage screen = Screenshot.takeScreenshot(MC.getMainRenderTarget())) {
            screen.writeToFile(path);
        }
        record("frame", name + " " + digest(path));
    }

    private static void finish(boolean success) {
        if (closed) return;
        closed = true;
        try {
            List<Event> trace;
            synchronized (ChatImageInput.class) { trace = List.copyOf(EVENTS); }
            Files.writeString(OUT.resolve("input.json"), new Gson().toJson(new Evidence(RUN, CASE, trace)),
                    StandardOpenOption.CREATE_NEW);
        } catch (IOException error) {
            success = false;
        }
        System.out.println("CHATIMAGE_TEST " + RUN + (success ? " complete" : " failed"));
        if (MC.level != null && MC.hasSingleplayerServer()) {
            MC.level.disconnect();
            MC.clearLevel();
        }
        MC.stop();
    }

    @SubscribeEvent
    public static void tick(TickEvent.ClientTickEvent event) {
        if (closed || event.phase != TickEvent.Phase.END) return;
        MC = Minecraft.getInstance();
        try {
            check(++ticks < 2400 && !Files.exists(OUT.resolve("stop")), "Timeout or stop");
            if (!started) {
                if (!(MC.screen instanceof TitleScreen) || MC.getOverlay() != null) return;
                started = true;
                Files.writeString(NOTE, "not an image", StandardOpenOption.CREATE_NEW);
                world(1);
                switch (CASE) {
                    case "drop" -> dropCase();
                    case "paste-text" -> textCase();
                    case "paste-image" -> pasteCase();
                    case "draft" -> draftCase();
                    case "multi" -> multiCase();
                    case "cancel" -> cancelCase();
                    default -> throw new IllegalArgumentException("Unexpected input case");
                }
                later(10, () -> finish(true));
            }
            Step step = STEPS.element();
            if (ticks >= step.minimumTicks && step.action.perform()) {
                STEPS.remove();
                ticks = 0;
            }
        } catch (Exception failure) {
            failure.printStackTrace();
            finish(false);
        }
    }

    private static void world(int number) {
        String name = WORLD + "-" + number;
        until(() -> {
            if (!(MC.screen instanceof TitleScreen) || MC.getOverlay() != null) return false;
            LevelSettings settings = new LevelSettings(name, GameType.CREATIVE, false, Difficulty.PEACEFUL,
                    true, new GameRules(), WorldDataConfiguration.DEFAULT);
            MC.createWorldOpenFlows().createFreshLevel(name, settings, new WorldOptions(73, false, false),
                    access -> access.registryOrThrow(Registries.WORLD_PRESET)
                            .getHolderOrThrow(WorldPresets.FLAT).value().createWorldDimensions());
            return true;
        });
        until(() -> {
            if (MC.screen != null || MC.getOverlay() != null || MC.player == null || MC.player.tickCount < 25
                    || MC.level == null || MC.getSingleplayerServer() == null || V2.session() == null) return false;
            check(MC.player.isCreative() && MC.player.level() == MC.level
                    && name.equals(MC.getSingleplayerServer().getWorldData().getLevelName()), "Unexpected world");
            wire = new ChatImageInputWire(MC.getConnection());
            ChatImage.CONFIG.dragImage = true;
            ChatImage.CONFIG.dragUseCicode = true;
            ChatImage.CONFIG.autoUseFileName = false;
            record("world", name);
            open();
            return true;
        });
        until(() -> wire.installed);
    }

    private static void open() {
        chat = new Probe();
        MC.setScreen(chat);
        check(chat.value().isEmpty(), "Stale draft");
    }

    private static Path asset(int n) { return OUT.resolve("图 " + n + ",样本.png"); }
    private static Path preserved(int n) { return OUT.resolve("source-" + n + ".png"); }

    // A deterministic per-run pixel pattern makes the two uploads distinguishable in replay.
    private static BufferedImage generate(int n) throws IOException {
        var image = new BufferedImage(32, 16, BufferedImage.TYPE_INT_ARGB);
        int seed = Integer.parseUnsignedInt(TAG, 16) ^ (n * 0x1f137b);
        for (int y = 0; y < 16; y++) {
            for (int x = 0; x < 32; x++) {
                int rgb = Integer.rotateLeft(seed, x) ^ y * 0x35a987;
                image.setRGB(x, y, 0xff000000 | rgb);
            }
        }
        check(ImageIO.write(image, "png", preserved(n).toFile()), "No PNG encoder");
        Files.copy(preserved(n), asset(n));
        return image;
    }

    private static void drop(List<Path> paths) throws Exception {
        for (Path path : paths) check(Files.isRegularFile(path), "Missing drop fixture");
        String names = String.join("|", paths.stream().map(p -> p.getFileName().toString()).toList());
        record("drop", names);
        ObfuscationReflectionHelper.findMethod(MouseHandler.class, "m_91539_", long.class, List.class)
                .invoke(MC.mouseHandler, MC.getWindow().getWindow(), paths);
    }

    private static String token(int n) throws Exception {
        var field = DraftController.class.getDeclaredField("draft");
        field.setAccessible(true);
        var draft = (ImageAccess.Draft) field.get(((ChatDraft) (Object) chat).chatimage$controller());
        String token = draft.selectedToken(ImageAccess.fileUri(asset(n)));
        check(token != null, "File was not registered by drop");
        return token;
    }

    private static boolean notice(String key) throws ReflectiveOperationException {
        for (var field : ChatComponent.class.getDeclaredFields()) {
            if (field.getType() != List.class) continue;
            field.setAccessible(true);
            var messages = (List<?>) field.get(MC.gui.getChat());
            if (messages == null) continue;
            for (Object raw : messages) {
                if (raw instanceof GuiMessage row && row.content().getContents() instanceof TranslatableContents text
                        && text.getKey().equals(key)) {
                    record("notice", key);
                    return true;
                }
            }
        }
        return false;
    }

    private static Object hudField(String named, String srg) throws ReflectiveOperationException {
        java.lang.reflect.Field field;
        try {
            field = Gui.class.getDeclaredField(named);
        } catch (NoSuchFieldException production) {
            field = Gui.class.getDeclaredField(srg);
        }
        field.setAccessible(true);
        return field.get(MC.gui);
    }

    private static void checkUploadBar(boolean expected) throws ReflectiveOperationException {
        String key = "upload_started.chatimage.message";
        Component message = (Component) hudField("overlayMessageString", "f_92990_");
        int remaining = (int) hudField("overlayMessageTime", "f_92991_");
        boolean visible = remaining > 0 && message != null
                && message.getContents() instanceof TranslatableContents text && key.equals(text.getKey());
        check(visible == expected, "Unexpected upload action bar state");
        check(!notice(key), "Upload progress entered chat history");
    }

    private static void dropCase() {
        later(1, () -> {
            generate(1);
            generate(2);
            ChatImage.CONFIG.dragUseCicode = false;
            chat.set("leftright");
            chat.select(4, 4);
            record("cursor-before", chat.value() + "|" + chat.cursor());
            drop(List.of(asset(1), NOTE, asset(2)));
            record("cursor", token(1) + "|" + token(2) + "|" + chat.value() + "|" + chat.cursor());
        });
        later(6, () -> {
            capture();
            ChatImage.CONFIG.dragUseCicode = true;
            chat.set("leftSLOTright");
            chat.select(8, 4);
            record("selection-before", chat.value() + "|" + chat.selection());
            drop(List.of(asset(2), NOTE, asset(1)));
            record("selection", token(2) + "|" + token(1) + "|" + chat.value() + "|" + chat.cursor());
        });
        later(6, ChatImageInput::capture);
    }

    private record Synthetic(DataFlavor flavor, Object value) implements Transferable {
        public DataFlavor[] getTransferDataFlavors() { return new DataFlavor[]{flavor}; }
        public boolean isDataFlavorSupported(DataFlavor candidate) { return flavor.equals(candidate); }
        public Object getTransferData(DataFlavor candidate) throws UnsupportedFlavorException {
            if (!isDataFlavorSupported(candidate)) throw new UnsupportedFlavorException(candidate);
            return value;
        }
    }

    private static void paste(String kind, String fallback, Transferable content, boolean inside) {
        check(new ClipboardManager() instanceof Isolated && new WindowsPasteCompat() instanceof Isolated,
                "Synthetic clipboard not installed");
        CLIP.setContents(content, null);
        plain = fallback;
        int v = vanillaReads, a = awtReads;
        String result = MC.keyboardHandler.getClipboard();
        check(vanillaReads == v + 1 && awtReads == a + (inside ? 1 : 0), "Incorrect clipboard source");
        if (inside) chat.insert(result);
        record(kind, (vanillaReads - v) + "|" + (awtReads - a) + "|" + (inside ? chat.value() : result));
    }

    private static void textCase() {
        later(1, () -> {
            chat.set("prefix-");
            String text = "text-" + TAG;
            paste("text", text, new StringSelection(text), true);
            paste("unsupported", "", new Synthetic(new DataFlavor(Integer.class, "number"), 7), true);
            chat.edit();
            record("edited", chat.value());
        });
        later(6, () -> {
            capture();
            MC.setScreen(new Screen(Component.literal("Control")) {});
            paste("other-screen", "plain-" + TAG, new Synthetic(DataFlavor.imageFlavor, generate(1)), false);
        });
    }

    private static void pasteCase() {
        for (int index : List.of(1, 2)) {
            later(2, () -> {
                if (index == 2) open();
                var image = generate(index);
                ChatImage.CONFIG.pasteImageUseCicode = index == 1;
                chat.set("paste-" + index + " ");
                if (index == 1) paste("files", "wrong", new Synthetic(DataFlavor.javaFileListFlavor,
                        List.of(NOTE.toFile(), asset(1).toFile())), true);
                else {
                    paste("bitmap", "wrong", new Synthetic(DataFlavor.imageFlavor, image), true);
                    chat.insert(" ");
                }
                chat.edit();
                record("edited", chat.value());
            });
            later(5, () -> {
                capture();
                submit();
            });
            until(() -> count("echo") >= index && MC.screen == null);
            later(8, () -> {
                record("history", history());
                capture();
            });
        }
    }

    private static String history() {
        var recent = MC.gui.getChat().getRecentChat();
        return recent.get(recent.size() - 1);
    }

    private static void submit() {
        submitted = chat.value();
        record("submit", submitted);
        chat.enter();
    }

    private static void suggest(String command) {
        var connection = MC.getConnection();
        var provider = connection.getSuggestionsProvider();
        var context = connection.getCommands().parse(command, provider).getContext().build(command);
        provider.customSuggestion(context);
    }

    private static void draftCase() {
        later(1, () -> {
            generate(1);
            suggest("/ci_control_" + TAG);
        });
        until(() -> count("suggest") == 1);
        later(1, () -> {
            String uri = ImageAccess.fileUri(asset(1));
            String command = "/chatimage url " + uri;
            chat.set(command);
            check(command.equals(chat.value()), "Typed URI truncated");
            chat.tab();
            suggest(command);
            record("uri-tab", digest(asset(1)));
            chat.set("");
            drop(List.of(asset(1)));
            String draft = chat.value();
            record("draft", draft);
            chat.set("/chatimage url " + token(1));
            chat.tab();
            suggest(chat.value());
            record("token-tab", chat.value());
            chat.set("x".repeat(256 - draft.length()));
            drop(List.of(asset(1)));
            record("limit", chat.value());
            chat.set("x".repeat(257 - draft.length()));
            drop(List.of(asset(1)));
            record("over-limit", chat.value());
            check(notice("draft_too_long.chatimage.exception"), "Missing length warning");
            String overlong = "/chatimage send \"" + ",".repeat(50) + "\" https://example.invalid/preview.png";
            chat.set(overlong);
            chat.enter();
            check(MC.screen == chat && overlong.equals(chat.value()), "Long command was submitted");
            record("rejected-command", chat.value());
        });
        later(6, () -> {
            capture();
            chat.set("draft-" + TAG);
            drop(List.of(asset(1)));
            record("delete-before", chat.value());
            chat.select(chat.value().length(), 14);
            chat.insert("");
            record("deleted", chat.value());
            submit();
        });
        until(() -> count("echo") == 1 && MC.screen == null);
        later(5, () -> record("history", history()));
    }

    private static void multiCase() {
        later(1, () -> {
            for (int i = 1; i <= 4; i++) generate(i);
            wire.delay(digest(asset(2)));
            chat.set("pair ");
            drop(List.of(asset(1), asset(2)));
            chat.edit();
            submit();
        });
        until(() -> wire.waiting() && count("stored") == 1);
        later(2, () -> checkUploadBar(true));
        // Hold the second confirmation beyond vanilla's 60-tick overlay lifetime.
        later(65, () -> {
            checkUploadBar(true);
            try (NativeImage screen = Screenshot.takeScreenshot(MC.getMainRenderTarget())) {
                screen.writeToFile(OUT.resolve("upload-actionbar.png"));
            }
            check(submitted.equals(chat.value()), "Draft changed during upload");
            chat.edit();
            record("pending-edit", chat.value());
            wire.deliver();
        });
        until(() -> count("echo") == 1);
        later(8, () -> {
            checkUploadBar(false);
            check(MC.screen == chat, "Closed over a later edit");
            record("preserved", chat.value());
            record("history", history());
            capture();
            open();
            chat.set("failed ");
            drop(List.of(asset(3), asset(4)));
            Files.delete(asset(4));
            record("removed", Files.notExists(asset(4)) ? digest(preserved(4)) : "");
            submit();
        });
        until(() -> notice("attachment_unavailable.chatimage.exception"));
        later(12, () -> {
            checkUploadBar(false);
            check(MC.screen == chat && chat.value().equals(submitted), "Lost failed draft");
            record("failed-draft", chat.value());
            record("history", history());
            capture();
        });
    }

    private static void cancelCase() {
        for (int index : List.of(1, 2, 3)) {
            later(2, () -> {
                if (index > 1) open();
                generate(index);
                wire.delay(digest(asset(index)));
                chat.set("stop-" + index + " ");
                drop(List.of(asset(index)));
                submit();
            });
            until(() -> wire.waiting());
            later(2, () -> {
                checkUploadBar(true);
                check(MC.screen == chat && submitted.equals(chat.value()), "Missing pending draft");
                if (index == 1) {
                    chat.escape();
                    check(MC.screen == chat, "Escape closed the editor");
                    chat.edit();
                    record("escape", chat.value());
                    check(notice("upload_cancelled.chatimage.message"), "Missing cancellation");
                } else {
                    MC.setScreen(null);
                    check(MC.screen == null, "Unexpected active screen");
                    record("close", Integer.toString(index));
                }
                if (index == 3) {
                    previous = wire;
                    MC.level.disconnect();
                    MC.clearLevel();
                    MC.setScreen(new TitleScreen());
                    check(MC.getConnection() == null && MC.level == null, "World not closed");
                    record("left", WORLD + "-1");
                } else wire.deliver();
            });
            if (index == 3) {
                world(2);
                later(1, () -> {
                    check(wire != previous, "Old observer reused");
                    chat.set("new-" + TAG);
                    previous.deliver();
                });
            }
            later(10, () -> {
                checkUploadBar(false);
                if (index == 1) {
                    record("preserved", chat.value());
                    capture();
                } else if (index == 2) {
                    check(MC.screen == null, "Late delivery reopened chat");
                    record("closed", Integer.toString(MC.gui.getChat().getRecentChat().size()));
                } else record("new-world", chat.value());
            });
        }
        later(1, () -> {
            generate(4);
            chat.set("ok ");
            drop(List.of(asset(4)));
            submit();
        });
        until(() -> count("echo") == 1 && MC.screen == null);
        later(8, () -> {
            record("history", history());
            capture();
        });
    }

    private static final class Probe extends ChatScreen {
        Probe() { super(""); }
        String value() { return input.getValue(); }
        int cursor() { return input.getCursorPosition(); }
        String selection() { return input.getHighlighted(); }
        void set(String text) { input.setValue(text); }
        void select(int cursor, int anchor) { input.setCursorPosition(cursor); input.setHighlightPos(anchor); }
        void insert(String text) { input.insertText(text); }
        void edit() { check(charTyped('!', 0), "Editor rejected input"); }
        void enter() { check(keyPressed(GLFW.GLFW_KEY_ENTER, 0, 0), "Enter ignored"); }
        void escape() { check(keyPressed(GLFW.GLFW_KEY_ESCAPE, 0, 0), "Escape ignored"); }
        void tab() { keyPressed(GLFW.GLFW_KEY_TAB, 0, 0); }
    }
}
