package chatimage.tests;

import com.mojang.blaze3d.platform.NativeImage;
import io.github.kituin.ChatImageCode.ChatImageCode;
import io.github.kituin.ChatImageCode.ChatImageConfig;
import io.github.kituin.ChatImageCode.ClientStorage;
import io.github.kituin.chatimage.ChatImage;
import io.github.kituin.chatimage.KeyBindings;
import io.github.kituin.chatimage.gui.ConfigScreen;
import io.github.kituin.chatimage.gui.ConfirmNsfwScreen;
import io.github.kituin.chatimage.gui.LimitPaddingScreen;
import io.github.kituin.chatimage.paste.ChatDraft;
import io.github.kituin.chatimage.tool.ChatImageStyle;
import io.github.kituin.chatimage.widget.SettingSliderWidget;
import net.minecraft.ChatFormatting;
import net.minecraft.client.GuiMessage;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.client.Screenshot;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.components.ChatComponent;
import net.minecraft.client.gui.screens.ChatScreen;
import net.minecraft.client.gui.screens.TitleScreen;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.ClickEvent;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.HoverEvent;
import net.minecraft.network.chat.Style;
import net.minecraft.world.Difficulty;
import net.minecraft.world.level.*;
import net.minecraft.world.level.levelgen.WorldOptions;
import net.minecraft.world.level.levelgen.presets.WorldPresets;
import net.minecraftforge.client.event.InputEvent;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import org.lwjgl.glfw.GLFW;

import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.util.ArrayDeque;
import java.util.List;
import java.util.Queue;

/** Runs only inside the isolated release-test mod. All image requests originate from the chat HUD. */
public final class ChatImageVisual {
    private static final String RUN = System.getProperty("chatimage.test.run");
    private static final String CASE = System.getenv("CHATIMAGE_ROLE").substring(6);
    private static final String BASE = System.getenv("CHATIMAGE_MEDIA");
    private static final Path OUTPUT = Path.of(System.getenv("CHATIMAGE_EVIDENCE"));
    private static final String WORLD = "Visual-" + RUN;
    private static final Queue<Step> steps = new ArrayDeque<>();
    private static Minecraft mc;
    private static Probe chat;
    private static int ticks, session;
    private static boolean started, closed;
    private static Object connection;
    private static String world;
    private static int settingOpens;

    @FunctionalInterface
    private interface Step { boolean run() throws Exception; }

    private static void check(boolean value, String detail) {
        if (!value) throw new IllegalStateException(detail);
    }

    private static void act(Runnable action) {
        steps.add(() -> { action.run(); return true; });
    }

    private static void launch(int index, boolean reopen) {
        act(() -> {
            session++;
            world = WORLD + "-" + index;
            if (reopen) {
                mc.createWorldOpenFlows().loadLevel(new TitleScreen(), world);
            } else {
                var settings = new LevelSettings(world, GameType.CREATIVE, false, Difficulty.PEACEFUL,
                        true, new GameRules(), WorldDataConfiguration.DEFAULT);
                mc.createWorldOpenFlows().createFreshLevel(world, settings, new WorldOptions(73 + index, false, false),
                        access -> access.registryOrThrow(Registries.WORLD_PRESET)
                                .getHolderOrThrow(WorldPresets.FLAT).value().createWorldDimensions());
            }
        });
        steps.add(() -> {
            if (mc.player == null || mc.level == null || mc.getSingleplayerServer() == null ||
                    mc.screen != null || mc.getOverlay() != null || mc.player.tickCount < 25) return false;
            check(world.equals(mc.getSingleplayerServer().getWorldData().getLevelName())
                    && mc.getConnection() != null && mc.getConnection() != connection, "World or connection mismatch");
            connection = mc.getConnection();
            if (session > 1) {
                check(!ClientStorage.ContainNsfw(url("a")) && ClientStorage.getImage(url("a")) == null,
                        "Prior preview or confirmation survived disconnect");
                check(!((ChatDraft) (Object) chat).chatimage$controller().cancelPending(), "Old draft still active");
            }
            openChat();
            return true;
        });
    }

    private static void leave() {
        act(() -> {
            mc.level.disconnect();
            mc.clearLevel(new TitleScreen());
        });
        steps.add(() -> mc.screen instanceof TitleScreen && mc.getOverlay() == null && mc.getConnection() == null);
    }

    private static void openChat() {
        chat = new Probe();
        mc.setScreen(chat);
        chat.edit();
        mc.gui.getChat().clearMessages(false);
    }

    private static String url(String key) {
        return BASE + key + ".png" + (CASE.equals("parse") && key.equals("a") ? "?x=1&y=2" : "");
    }

    private static String tag(String key, boolean gated) {
        return "[[CICode,url=" + url(key) + ",name=" + key + (gated ? ",nsfw=true" : "") + "]]";
    }

    private static void display(Component message, String key) {
        var hud = mc.gui.getChat();
        chat.point(key);
        hud.clearMessages(false);
        hud.addMessage(message);
        hud.resetChatScroll();
    }

    private static void show(String key, boolean gated) {
        act(() -> display(Component.literal(tag(key, gated)), key));
    }

    private static void image(String name, String key) {
        steps.add(() -> {
            if (ticks > 300) {
                var frame = chat.image == null ? null : chat.image.getFrame();
                String reason = "Image timeout " + name + " target=" + key + " hit=" + chat.x + "," + chat.y
                        + " text=" + chat.hasText + " stable=" + chat.stable + " active=" + (mc.screen == chat)
                        + " error=" + (frame == null ? "no matching image" : frame.getError());
                capture(name, 0, 0, "timeout");
                throw new IllegalStateException(reason);
            }
            if (!key.equals(chat.key) || chat.image == null || chat.stable < 4) return false;
            var frame = chat.image.getFrame();
            if (frame.getId() == null || frame.getWidth() < 1 || frame.getHeight() < 1) return false;
            capture(name, frame.getWidth(), frame.getHeight(), "texture");
            return true;
        });
    }

    private static void control(String name, String state) {
        steps.add(() -> {
            if (ticks < 9) return false;
            if (state.equals("blocked")) {
                check(chat.image != null && !chat.image.canPreview(ChatImage.CONFIG.nsfw)
                        && chat.stable >= 2, "Missing confirmation gate");
            }
            if (state.equals("plain")) check(chat.ordinary, "Ordinary link or tooltip was replaced");
            if (state.equals("disabled")) check(chat.image == null && chat.hasText, "Recognition still active");
            capture(name, 0, 0, state);
            return true;
        });
    }

    private static void capture(String name, int w, int h, String state) throws Exception {
        var cfg = ChatImage.CONFIG;
        var window = mc.getWindow();
        int gw = window.getGuiScaledWidth(), gh = window.getGuiScaledHeight();
        int left = w == 0 ? 0 : Math.max(6, Math.min(chat.x + 6, gw - w - cfg.paddingLeft - cfg.paddingRight - 6)) + cfg.paddingLeft;
        int top = h == 0 ? 0 : Math.max(6, Math.min(chat.y - 6, gh - h - cfg.paddingTop - cfg.paddingBottom - 6)) + cfg.paddingTop;
        try (NativeImage image = Screenshot.takeScreenshot(mc.getMainRenderTarget())) {
            image.writeToFile(OUTPUT.resolve(name + ".png"));
        }
        int count = Files.readAllLines(OUTPUT.resolve("requests.txt")).size() - 1;
        String row = String.join(",", RUN, name, state, chat.key, world, "" + session,
                "" + ProcessHandle.current().pid(), "" + gw, "" + gh, "" + chat.x, "" + chat.y,
                "" + left, "" + top, "" + w, "" + h, "" + cfg.limitWidth, "" + count,
                "" + cfg.checkImageUri, "" + cfg.cqCode, "" + cfg.nsfw, "" + ClientStorage.ContainNsfw(url("a")),
                "" + settingOpens, "" + System.nanoTime());
        Files.writeString(OUTPUT.resolve("visual.csv"), row + "\n", StandardOpenOption.CREATE, StandardOpenOption.APPEND);
    }

    private static void parse() {
        act(() -> {
            ChatImage.CONFIG.checkImageUri = false;
            display(Component.literal(url("a")), "a");
        });
        control("bare-off", "disabled");
        act(() -> {
            ChatImage.CONFIG.checkImageUri = true;
            mc.gui.getChat().rescaleChat();
            chat.point("a");
        });
        image("bare", "a");
        act(() -> {
            ChatImage.CONFIG.cqCode = false;
            display(Component.literal("[CQ:image,url=" + url("b") + "]"), "b");
        });
        control("cq-off", "disabled");
        act(() -> {
            ChatImage.CONFIG.cqCode = true;
            mc.gui.getChat().rescaleChat();
            chat.point("b");
        });
        image("cq", "b");
        act(() -> display(Component.literal("prefix ").withStyle(ChatFormatting.RED)
                .append(Component.literal(tag("c", false) + " " + tag("d", false)))
                .append(Component.literal(" suffix").withStyle(ChatFormatting.BLUE)), "c"));
        image("first", "c");
        act(() -> {
            check(chat.colors(), "Surrounding colored text was lost");
            chat.point("d");
        });
        image("second", "d");
    }

    private static void gate(boolean cancel) {
        show("a", true);
        control("gated", "blocked");
        act(() -> chat.clickGate());
        control("prompt", "dialog");
        if (cancel) {
            act(() -> button("gui.no"));
            control("cancelled", "blocked");
            act(() -> chat.clickGate());
            control("reprompt", "dialog");
        }
        act(() -> button("gui.yes"));
        image("approved", "a");
    }

    private static void button(String key) {
        var text = Component.translatable(key).getString();
        mc.screen.children().stream().filter(Button.class::isInstance).map(Button.class::cast)
                .filter(b -> b.getMessage().getString().equals(text)).findFirst().orElseThrow().onPress();
    }

    private static void layout() {
        for (int scale : new int[]{2, 1}) {
            act(() -> {
                mc.options.guiScale().set(scale);
                mc.resizeDisplay();
                openChat();
                display(Component.literal(tag("a", false)), "a");
            });
            image("edge-" + scale, "a");
            act(() -> display(Component.literal("Ordinary link").withStyle(Style.EMPTY
                    .withClickEvent(new ClickEvent(ClickEvent.Action.OPEN_URL, "https://plain.invalid/"))
                    .withHoverEvent(new HoverEvent(HoverEvent.Action.SHOW_TEXT, Component.literal("ordinary tooltip")))), "link"));
            control("link-" + scale, "plain");
        }
    }

    private static void settings() {
        if (CASE.equals("settings-restart")) {
            act(() -> check(ChatImage.CONFIG.limitWidth == 96 && ChatImageConfig.loadConfig().limitWidth == 96,
                    "Size did not survive restart"));
            show("b", false);
            image("restarted", "b");
            return;
        }
        show("a", false);
        image("original", "a");
        act(() -> {
            mc.setScreen(null);
            openSettings();
            button("padding.chatimage.gui");
            check(mc.screen instanceof LimitPaddingScreen, "Missing size controls");
        });
        control("controls", "ui");
        act(() -> {
            var title = Component.translatable("width.limit.chatimage.gui").getString();
            var slider = mc.screen.children().stream().filter(SettingSliderWidget.class::isInstance)
                    .map(SettingSliderWidget.class::cast).filter(w -> w.getMessage().getString().contains(title))
                    .findFirst().orElseThrow();
            for (int expected : new int[]{1, mc.screen.width, 96}) {
                double x = slider.getX() + 4 + (slider.getWidth() - 8) * ((expected - 1.0) / (mc.screen.width - 1));
                double y = slider.getY() + 10;
                check(mc.screen.mouseClicked(x, y, 0), "Slider click missed");
                mc.screen.mouseReleased(x, y, 0);
                check(ChatImage.CONFIG.limitWidth == expected && ChatImageConfig.loadConfig().limitWidth == expected,
                        "Width control or persisted value differs");
            }
        });
        control("saved", "ui");
    }

    private static void openSettings() {
        var key = KeyBindings.gatherManaKeyMapping.getKey();
        KeyMapping.click(key);
        MinecraftForge.EVENT_BUS.post(new InputEvent.Key(key.getValue(), 0, GLFW.GLFW_PRESS, 0));
        check(mc.screen instanceof ConfigScreen && !KeyBindings.gatherManaKeyMapping.consumeClick(),
                "Settings key was not handled exactly once");
        settingOpens++;
    }

    private static void reload() {
        show("a", false);
        image("before", "a");
        // Move away for at least two actual renders. Reacquire the old line only after
        // the command echo pushed it up and the client's reflow has completed.
        act(() -> chat.point(""));
        steps.add(() -> chat.awayFrames >= 2);
        act(() -> {
            var disk = ChatImageConfig.loadConfig();
            disk.limitWidth = 96;
            disk.save();
            check(ChatImage.CONFIG.limitWidth != 96, "Configuration already changed before the command");
            chat.handleChatInput("/chatimage reload", false);
        });
        steps.add(() -> {
            check(ticks <= 240, "Reload reply missing, active width=" + ChatImage.CONFIG.limitWidth);
            if (ChatImage.CONFIG.limitWidth != 96) return false;
            String reply = Component.translatable("success.reload.chatimage.command").getString();
            for (var field : ChatComponent.class.getDeclaredFields()) {
                if (field.getType() != List.class) continue;
                field.setAccessible(true);
                if (field.get(mc.gui.getChat()) instanceof List<?> lines) {
                    for (var row : lines) if (row instanceof GuiMessage m && m.content().getString().contains(reply)) {
                        check(mc.screen == chat, "Chat changed during reload");
                        chat.point("a");
                        return true;
                    }
                }
            }
            return false;
        });
        image("after", "a");
    }

    private static void recovery() {
        for (String key : new String[]{"broken", "missing"}) {
            show(key, false);
            steps.add(() -> {
                if (chat.image == null || chat.stable < 8) return false;
                var frame = chat.image.getFrame();
                var error = frame.getError();
                if (error == null || error.name().startsWith("LOADING")) return false;
                check(frame.getId() == null, "Invalid response produced a texture");
                capture(key, 0, 0, error.name());
                return true;
            });
        }
        show("c", false);
        image("recovered", "c");
    }

    private static void schedule() {
        boolean restart = CASE.equals("settings-restart");
        launch(restart ? 2 : 1, false);
        switch (CASE) {
            case "parse" -> parse();
            case "confirm" -> {
                gate(true);
                show("b", true);
                control("unrelated", "blocked");
            }
            case "layout" -> layout();
            case "settings", "settings-restart" -> settings();
            case "reload" -> reload();
            case "recovery" -> recovery();
            case "rejoin" -> {
                gate(false);
                for (int i : new int[]{1, 2}) {
                    leave();
                    launch(i, i == 1);
                    act(() -> {
                        mc.setScreen(null);
                        openSettings();
                        mc.screen.onClose();
                        openChat();
                    });
                    show("a", true);
                    control("closed-" + i, "blocked");
                    String key = i == 1 ? "b" : "c";
                    act(() -> {
                        chat.point(key);
                        chat.handleChatInput(tag(key, false), false);
                    });
                    image("fresh-" + i, key);
                }
            }
            default -> throw new IllegalArgumentException(CASE);
        }
    }

    @SubscribeEvent
    public static void tick(TickEvent.ClientTickEvent event) {
        if (closed || event.phase != TickEvent.Phase.END) return;
        mc = Minecraft.getInstance();
        try {
            if (!started) {
                if (!(mc.screen instanceof TitleScreen) || mc.getOverlay() != null) return;
                started = true;
                schedule();
            }
            if (++ticks > 1800) throw new IllegalStateException("Visual step timed out: " + steps.size());
            if (ticks >= 3 && steps.element().run()) {
                steps.remove();
                ticks = 0;
                if (steps.isEmpty()) finish(true);
            }
        } catch (Throwable failure) {
            System.err.printf("VISUAL_FAILURE %s %s %d %d %d %d %d %b %s%n", RUN, CASE, steps.size(), ticks,
                    chat == null ? 0 : chat.x, chat == null ? 0 : chat.y, chat == null ? 0 : chat.stable,
                    chat != null && chat.hasText, failure.getClass().getSimpleName());
            failure.printStackTrace();
            finish(false);
        }
    }

    private static void finish(boolean success) {
        closed = true;
        System.out.println("CHATIMAGE_TEST " + RUN + (success ? " complete" : " failed"));
        if (mc.level != null) {
            mc.level.disconnect();
            mc.clearLevel();
        }
        mc.stop();
    }

    private static final class Probe extends ChatScreen {
        int x, y, stable, awayFrames;
        boolean hasText, ordinary;
        String key = "";
        ChatImageCode image;

        Probe() { super(""); }

        void edit() {
            check(input.getValue().isEmpty() && charTyped('x', 0) && input.getValue().equals("x"),
                    "Chat field is not editable");
            input.setValue("");
        }

        void point(String target) {
            key = target;
            x = y = stable = awayFrames = 0;
            hasText = ordinary = false;
            image = null;
        }

        void clickGate() {
            check(image != null && mouseClicked(x, y, 0) && mc.screen instanceof ConfirmNsfwScreen,
                    "Expected image confirmation dialog");
        }

        boolean colors() {
            boolean red = false, blue = false;
            var hud = mc.gui.getChat();
            for (int j = height - 32; j > height - 72; j -= 2)
                for (int i = firstGlyph(hud); i < Math.min(width, 320); i += 2) {
                    var style = hitStyle(hud, i, j);
                    if (style == null || style.getColor() == null) continue;
                    red |= style.getColor().getValue() == ChatFormatting.RED.getColor();
                    blue |= style.getColor().getValue() == ChatFormatting.BLUE.getColor();
                }
            return red && blue;
        }

        @Override
        public void render(GuiGraphics graphics, int mouseX, int mouseY, float partial) {
            if (!key.isEmpty()) {
                var hud = minecraft.gui.getChat();
                // Re-resolve after a reflow, chat reply, settings change or screen reinitialization.
                if (x != 0 && !matches(hitStyle(hud, x, y))) {
                    x = y = stable = 0;
                    image = null;
                }
                if (x == 0) {
                    int firstGlyph = firstGlyph(hud);
                    find: for (int row = height - 30; row > height - 80; row -= 2)
                        for (int col = firstGlyph; col < Math.min(width, 322); col += 3) {
                            var style = hitStyle(hud, col, row);
                            if (style == null) continue;
                            hasText = true;
                            if (matches(style)) {
                                x = col;
                                y = row;
                                break find;
                            }
                        }
                }
            }
            super.render(graphics, x, y, partial);
            if (x != 0) stable++;
            else if (key.isEmpty()) awayFrames++;
        }

        // ChatScreen renders the message-tag tooltip instead of the component
        // tooltip in the left gutter, even when the style lookup returns a glyph.
        private static int firstGlyph(ChatComponent hud) {
            return (int) Math.ceil(4 * hud.getScale()) + 1;
        }

        private static Style hitStyle(ChatComponent hud, int col, int row) {
            var tag = hud.getMessageTagAt(col, row);
            return tag != null && tag.text() != null ? null : hud.getClickedComponentStyleAt(col, row);
        }

        private boolean matches(Style style) {
            if (style == null) return false;
            var hover = style.getHoverEvent();
            var code = ChatImageStyle.resolveHover(hover);
            if (key.equals("link")) {
                var click = style.getClickEvent();
                var tip = hover == null ? null : hover.getValue(HoverEvent.Action.SHOW_TEXT);
                return ordinary = code == null && click != null && click.getAction() == ClickEvent.Action.OPEN_URL
                        && click.getValue().equals("https://plain.invalid/") && tip != null
                        && tip.getString().equals("ordinary tooltip");
            }
            if (code == null || !url(key).equals(code.getUrl())) return false;
            image = code;
            return true;
        }
    }
}

