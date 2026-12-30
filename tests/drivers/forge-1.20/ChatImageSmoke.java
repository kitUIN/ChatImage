package chatimage.tests;

import com.mojang.blaze3d.platform.NativeImage;
import io.github.kituin.ChatImageCode.ChatImageConfig;
import io.github.kituin.ChatImageCode.ClientStorage;
import io.github.kituin.chatimage.ChatImage;
import io.github.kituin.chatimage.KeyBindings;
import io.github.kituin.chatimage.gui.ConfigScreen;
import io.github.kituin.chatimage.gui.ConfirmNsfwScreen;
import io.github.kituin.chatimage.paste.ChatDraft;
import io.github.kituin.chatimage.paste.PasteToolkit;
import io.github.kituin.chatimage.tool.ChatImageStyle;
import io.github.kituin.chatimage.widget.SettingSliderWidget;
import io.netty.channel.ChannelHandlerContext;
import io.netty.channel.ChannelOutboundHandlerAdapter;
import io.netty.channel.ChannelPromise;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.client.Screenshot;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.screens.ChatScreen;
import net.minecraft.client.gui.screens.TitleScreen;
import net.minecraft.client.gui.screens.inventory.BookViewScreen;
import net.minecraft.core.registries.Registries;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.StringTag;
import net.minecraft.network.chat.ClickEvent;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.HoverEvent;
import net.minecraft.network.chat.Style;
import net.minecraft.network.protocol.game.ServerboundChatPacket;
import net.minecraft.network.protocol.game.ServerboundCustomPayloadPacket;
import net.minecraft.world.Difficulty;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.*;
import net.minecraft.world.level.levelgen.WorldOptions;
import net.minecraft.world.level.levelgen.presets.WorldPresets;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.client.event.InputEvent;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;
import org.lwjgl.glfw.GLFW;

import java.io.File;
import java.io.IOException;
import java.io.UncheckedIOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.util.List;
import java.util.Locale;
import java.util.concurrent.CompletableFuture;

// Loaded only by the test init script in a dedicated test instance.
@Mod.EventBusSubscriber(modid = "chatimage", value = Dist.CLIENT)
public final class ChatImageSmoke {
    private static final String ID = System.getProperty("chatimage.test.run");
    private static final String BASE = System.getenv("CHATIMAGE_MEDIA");
    private static final String ROLE = System.getenv("CHATIMAGE_ROLE");
    private static final boolean CHAT_AND_COMMANDS = "smoke-chat-commands".equals(ROLE);
    private static final boolean COMMANDS = CHAT_AND_COMMANDS || "smoke-commands".equals(ROLE);
    private static final Path OUTPUT = Path.of(System.getenv("CHATIMAGE_EVIDENCE"));
    private static final String WORLD = "ChatImage-" + ID;
    private static final String MESSAGE = "chatimage-check-" + ID;
    private static final String SETTINGS_URL = "https://settings.invalid/t.png";
    private static final String BOOK_URL = "https://book.invalid/preview.png";
    private record Preview(String file, String prefix, int count) {}
    private static final Preview[] MEDIA = {
            new Preview("chart.png", "", 1), new Preview("loop.gif", "gif-", 4),
            new Preview("chunks.gif", "chunks-", 16), new Preview("chart.WeBp?case=bare", "webp-", 1),
            new Preview("loop.webp", "webp-loop-", 4)
    };
    // The standalone release driver and command scenarios keep their original three fixtures.
    private static final int MEDIA_COUNT = "smoke-media".equals(ROLE) && System.getenv("CHATIMAGE_DRIVER") != null
            ? MEDIA.length : 3;
    private static int phase, ticks, frames, media;
    private static long nextFrame, firstFrame;
    private static Probe chat;
    private static boolean closed, bootRendered, worldRendered;
    private static long titleStart;
    private static volatile int uploads, messages;
    private static ChatImageConfig originalConfig;
    private static File originalFile;

    private static void stage(int next) {
        System.out.println("CHATIMAGE_TEST " + ID + " stage " + next);
        ticks = 0;
        phase = next;
    }

    private static void finish(Minecraft mc, boolean success) {
        if (closed) return;
        closed = true;
        if (originalConfig != null) {
            ChatImageConfig.configFile = originalFile;
            ChatImage.CONFIG = originalConfig;
            ClientStorage.configure(originalConfig);
        }
        System.out.println("CHATIMAGE_TEST " + ID + (success ? " complete" : " failed"));
        if (mc.level != null && mc.hasSingleplayerServer()) {
            mc.level.disconnect();
            mc.clearLevel();
        }
        mc.stop();
    }

    @SubscribeEvent
    public static void tick(TickEvent.ClientTickEvent event) {
        if (closed || event.phase != TickEvent.Phase.END) return;
        Minecraft mc = Minecraft.getInstance();
        if (++ticks > 2400 || Files.exists(OUTPUT.resolve("stop"))) {
            finish(mc, false);
            return;
        }
        if (phase == 0 && bootRendered && mc.screen instanceof TitleScreen && mc.getOverlay() == null) {
            if ("smoke-boot".equals(ROLE)) {
                finish(mc, true);
                return;
            }
            stage(1);
            LevelSettings settings = new LevelSettings(WORLD, GameType.CREATIVE, false,
                    Difficulty.PEACEFUL, true, new GameRules(), WorldDataConfiguration.DEFAULT);
            mc.createWorldOpenFlows().createFreshLevel(WORLD, settings, new WorldOptions(73, false, false),
                    access -> access.registryOrThrow(Registries.WORLD_PRESET)
                            .getHolderOrThrow(WorldPresets.FLAT).value().createWorldDimensions());
            return;
        }
        if (mc.level == null || mc.player == null || mc.getSingleplayerServer() == null
                || !WORLD.equals(mc.getSingleplayerServer().getWorldData().getLevelName())) return;
        if (phase == 1 && mc.screen == null && mc.getOverlay() == null && mc.player.tickCount > 25) {
            require(mc.player.level() == mc.level && mc.player.isCreative(), "Wrong world or game mode");
            stage(16);
            chat = new Probe();
            mc.setScreen(chat);
            chat.edit();
        } else if (phase == 16 && worldRendered) {
            if ("smoke-world".equals(ROLE)) {
                finish(mc, true);
                return;
            }
            watchChat(mc);
            stage(2);
            chat.submitText();
        } else if (phase == 2 && ticks >= 30) {
            require(mc.screen == null && messages == 1 && uploads == 0, "Unexpected plain chat submission");
            chat = new Probe();
            mc.setScreen(chat);
            chat.edit();
            System.out.println("CHATIMAGE_CHAT " + ID + " editable sent=" + messages + " uploads=" + uploads);
            chat.handleChatInput("/chatimage help", false);
            stage(3);
        } else if (phase == 3 && ticks > 28) {
            capture(mc, "chat");
            if (BASE == null || BASE.isEmpty()) {
                stage(10);
                return;
            }
            chat.sendMedia(MEDIA[media].file());
            stage(4);
        } else if (phase == 7 && ticks >= 12) {
            chat.sendMedia(MEDIA[media].file());
            frames = 0;
            nextFrame = 0;
            stage(MEDIA[media].count() == 1 ? 4 : 8);
        } else if (phase == 9) {
            if (CHAT_AND_COMMANDS) {
                // A fresh input must not inherit any in-flight attachment or hover from the command checks.
                require(mc.screen == chat && messages == 1 && uploads == 0
                        && !((ChatDraft) (Object) chat).chatimage$controller().cancelPending(),
                        "Unexpected pending operation after commands");
                mc.setScreen(null);
                chat = new Probe();
                mc.setScreen(chat);
                chat.requireEmptyInput();
                System.out.println("CHATIMAGE_RESET " + ID + " commands complete, input clean");
                stage(10);
            } else {
                finish(mc, true);
            }
        } else if (phase >= 10 && ticks >= 8) {
            try {
                checkChat(mc);
            } catch (RuntimeException failure) {
                failure.printStackTrace();
                finish(mc, false);
            }
        }
    }

    private static void require(boolean ok, String reason) {
        if (!ok) throw new IllegalStateException(reason);
    }

    // Observe outgoing vanilla packets without consuming any payload bytes.
    private static void watchChat(Minecraft mc) {
        mc.getConnection().getConnection().channel().pipeline().addBefore("packet_handler", "chatimage_test",
                new ChannelOutboundHandlerAdapter() {
                    @Override
                    public void write(ChannelHandlerContext ctx, Object value, ChannelPromise promise) throws Exception {
                        if (value instanceof ServerboundChatPacket chat && MESSAGE.equals(chat.message())) messages++;
                        if (value instanceof ServerboundCustomPayloadPacket packet
                                && "chatimage:v2_c2s".equals(packet.getIdentifier().toString())) {
                            var bytes = packet.getData();
                            if (bytes.readableBytes() >= 2 && bytes.getUnsignedByte(bytes.readerIndex() + 1) == 0x10) {
                                uploads++;
                            }
                        }
                        super.write(ctx, value, promise);
                    }
                });
    }

    // Keep the media scenario independent. Wait between actions so evidence shows rendered frames.
    private static void checkChat(Minecraft mc) {
        if (phase == 10) {
            require(mc.screen == chat, "Chat closed before the input checks");
            checkChatLayout(mc);
            chat.replaceSelection();
            stage(11);
        } else if (phase == 11) {
            capture(mc, "selection");
            chat.submitLongCommand();
            stage(12);
        } else if (phase == 12) {
            chat.checkDraft();
            capture(mc, "long-command");
            mc.setScreen(null);
            // Use the actual save and reload paths without modifying the instance's config file.
            originalConfig = ChatImage.CONFIG;
            originalFile = ChatImageConfig.configFile;
            ChatImageConfig.configFile = OUTPUT.resolve("settings.json").toFile();
            ChatImage.CONFIG = new ChatImageConfig();
            ChatImage.CONFIG.timeout = 20;
            ChatImage.CONFIG.save();
            openSettings(mc);
            stage(13);
        } else if (phase == 13) {
            capture(mc, "settings");
            closeSettings(mc, 1.0);
            openSettings(mc);
            require(!ChatImage.CONFIG.autoUseFileName && ChatImage.CONFIG.MaxFileSize == 10240,
                    "File names must be opt-in and the default file limit must be 10 MiB");
            String label = Component.translatable("filename.chatimage.gui").getString();
            mc.screen.children().stream().filter(Button.class::isInstance).map(Button.class::cast)
                    .filter(button -> button.getMessage().getString().contains(label)).findFirst().orElseThrow().onPress();
            changeSlider(mc, "file.size", 5, 1, 16);
            changeSlider(mc, "gif", 2.0, 0.1, 4.0);
            closeSettings(mc, 2.0);
            openSettings(mc);
            stage(14);
        } else if (phase == 14) {
            capture(mc, "settings-edited");
            closeSettings(mc, 2.0);
            require(ChatImage.CONFIG.autoUseFileName && ChatImage.CONFIG.MaxFileSize == 5120,
                    "File name preference or size limit did not persist");
            openSettings(mc);
            changeSlider(mc, "gif", 0.5, 0.1, 4.0);
            closeSettings(mc, 0.5);
            checkRecognitionSettings(mc);
            stage(15);
        } else if (phase == 15) {
            require(ChatImage.CONFIG.checkImageUri, "Reload did not read the new URL setting");
            // The command reply may have pushed the original URL down in chat history.
            var messages = mc.gui.getChat();
            boolean found = false;
            for (int dy = 2; dy < 64; dy += 2) {
                var style = messages.getClickedComponentStyleAt(8.5 * messages.getScale(),
                        mc.getWindow().getGuiScaledHeight() - 40 - dy * messages.getScale());
                if (style == null) continue;
                var image = ChatImageStyle.resolveHover(style.getHoverEvent());
                if (image != null && SETTINGS_URL.equals(image.getUrl())) found = true;
            }
            require(found, "Reload did not refresh the historical image");
            capture(mc, "reloaded");
            System.out.println("CHATIMAGE_TEST " + ID + " selection draft settings passed");
            ChatImage.CONFIG.nsfw = false;
            var tooltip = Component.literal("[[CICode,nsfw=true,url=" + BOOK_URL + "]]");
            var hover = new HoverEvent(HoverEvent.Action.SHOW_TEXT, tooltip);
            var label = Component.literal("Preview").setStyle(Style.EMPTY.withHoverEvent(hover));
            chat.handleChatInput("/tellraw @s " + Component.Serializer.toJson(label), false);
            stage(17);
        } else if (phase == 17) {
            Style style = latestStyle(mc);
            var image = ChatImageStyle.resolveHover(style.getHoverEvent());
            if (image == null || !BOOK_URL.equals(image.getUrl())) {
                require(ticks < 100, "Missing show_text from /tellraw");
                return;
            }
            require(image.isNsfw(), "Confirmation flag lost in /tellraw");
            capture(mc, "tellraw");
            openBook(mc, style);
            stage(18);
        } else if (phase == 18) {
            var book = (BookViewScreen) mc.screen;
            int x = (book.width - 192) / 2 + BookViewScreen.PAGE_TEXT_X_OFFSET + 3;
            int y = BookViewScreen.PAGE_TEXT_Y_OFFSET + 5;
            var style = book.getClickedComponentStyleAt(x, y);
            var image = style == null ? null : ChatImageStyle.resolveHover(style.getHoverEvent());
            require(image != null && BOOK_URL.equals(image.getUrl()), "Missing written book image");
            capture(mc, "book-hover");
            require(book.mouseClicked(x, y, 0) && mc.screen instanceof ConfirmNsfwScreen,
                    "Book did not request confirmation");
            stage(19);
        } else if (phase == 19) {
            capture(mc, "book-confirm");
            String no = Component.translatable("gui.no").getString();
            mc.screen.children().stream().filter(Button.class::isInstance).map(Button.class::cast)
                    .filter(button -> button.getMessage().getString().equals(no)).findFirst().orElseThrow().onPress();
            require(mc.screen instanceof BookViewScreen book && book.setPage(1)
                    && !ClientStorage.ContainNsfw(BOOK_URL), "Book cancellation or page turn failed");
            stage(20);
        } else if (phase == 20) {
            capture(mc, "book-text");
            var book = (BookViewScreen) mc.screen;
            int x = (book.width - 192) / 2 + BookViewScreen.PAGE_TEXT_X_OFFSET + 3;
            int y = BookViewScreen.PAGE_TEXT_Y_OFFSET + 5;
            var style = book.getClickedComponentStyleAt(x, y);
            require(style != null && style.getHoverEvent() != null
                    && ChatImageStyle.resolveHover(style.getHoverEvent()) == null
                    && book.mouseClicked(x, y, 0) && mc.screen == book && !book.setPage(0),
                    "Ordinary book tooltip or change_page was intercepted");
            System.out.println("CHATIMAGE_TEST " + ID + " tellraw book show_text confirmation passed");
            finish(mc, true);
        }
    }

    // Use the vanilla signed-book decoder and real screen hit testing. The blocked image never needs HTTP.
    private static void openBook(Minecraft mc, Style style) {
        var book = new ItemStack(Items.WRITTEN_BOOK);
        var tag = book.getOrCreateTag();
        tag.putString("title", "Hover test");
        tag.putString("author", "ChatImage");
        var pages = new ListTag();
        pages.add(StringTag.valueOf(Component.Serializer.toJson(Component.literal("Preview").setStyle(style))));
        var back = Style.EMPTY.withHoverEvent(new HoverEvent(HoverEvent.Action.SHOW_TEXT, Component.literal("Go back")))
                .withClickEvent(new ClickEvent(ClickEvent.Action.CHANGE_PAGE, "1"));
        pages.add(StringTag.valueOf(Component.Serializer.toJson(Component.literal("Back").setStyle(back))));
        tag.put("pages", pages);
        mc.setScreen(new BookViewScreen(BookViewScreen.BookAccess.fromItem(book)) {
            @Override
            public void render(GuiGraphics graphics, int mouseX, int mouseY, float partial) {
                super.render(graphics, (width - 192) / 2 + PAGE_TEXT_X_OFFSET + 3, PAGE_TEXT_Y_OFFSET + 5, partial);
            }
        });
    }

    private static void checkRecognitionSettings(Minecraft mc) {
        chat = new Probe();
        mc.setScreen(chat);
        mc.gui.getChat().addMessage(Component.literal(SETTINGS_URL));
        require(ChatImageStyle.resolveHover(latestStyle(mc).getHoverEvent()) != null,
                "Missing image before changing URL setting");
        ConfigScreen settings = new ConfigScreen(chat);
        mc.setScreen(settings);
        String label = Component.translatable("uri.chatimage.gui").getString();
        settings.children().stream().filter(Button.class::isInstance).map(Button.class::cast)
                .filter(button -> button.getMessage().getString().contains(label)).findFirst().orElseThrow().onPress();
        mc.setScreen(chat);
        require(!ChatImage.CONFIG.checkImageUri && latestStyle(mc).getHoverEvent() == null,
                "Disabled URL stayed decorated after the settings change");
        ChatImageConfig disk = ChatImageConfig.loadConfig();
        require(!disk.checkImageUri, "URL setting was not saved");
        disk.checkImageUri = true;
        disk.save();
        chat.handleChatInput("/chatimage reload", false);
    }

    // Feed the real chat HUD and inspect its rendered lines while the chat screen is open.
    // No pointer movement or tooltip rendering is needed for these synthetic addresses.
    private static void checkChatLayout(Minecraft mc) {
        var messages = mc.gui.getChat();
        var saved = ChatImage.CONFIG;
        ChatImage.CONFIG = new ChatImageConfig();
        try {
            messages.resetChatScroll();
            String url = "https://a.invalid/a.png";
            String label = "https://b.invalid/b.png";
            String open = "[[CICode,url=";
            String end = ",nsfw=true,pre=,suf=,name=" + label + "]]";
            Component source = Component.literal(open).append(Component.literal(url).append(end));
            messages.addMessage(source);
            for (int pass = 0; pass < 2; pass++) {
                if (pass == 1) messages.rescaleChat();
                var hover = latestStyle(mc).getHoverEvent();
                require(hover != null && hover.getValue(HoverEvent.Action.SHOW_TEXT) != null,
                        "An image must use a vanilla text tooltip");
                if (pass == 1) {
                    var caption = Component.literal("Preview").setStyle(Style.EMPTY.withHoverEvent(hover));
                    var json = Component.Serializer.toJsonTree(caption).getAsJsonObject();
                    require("show_text".equals(json.getAsJsonObject("hoverEvent").get("action").getAsString()),
                            "Image tooltip did not serialize as show_text");
                    var decoded = Component.Serializer.fromJson(json);
                    require(decoded != null, "Vanilla could not decode the image component");
                    hover = decoded.getStyle().getHoverEvent();
                }
                var image = ChatImageStyle.resolveHover(hover);
                require(image != null && url.equals(image.getUrl()) && label.equals(image.getName()) && image.isNsfw(),
                        "Nested image lost its target, name or confirmation flag on layout pass " + pass);
                require(source.getString().equals(open + url + end), "Chat layout mutated the source component");
            }

            // With recognition disabled, reflow must recover the original clickable URL from history.
            var click = new ClickEvent(ClickEvent.Action.OPEN_URL, url);
            checkPluginLinks(mc, click);
            messages.addMessage(Component.literal(url).setStyle(Style.EMPTY.withClickEvent(click)));
            for (boolean enabled : new boolean[]{true, false, true}) {
                ChatImage.CONFIG.checkImageUri = enabled;
                messages.rescaleChat();
                var style = latestStyle(mc);
                require(click.equals(style.getClickEvent()), "Reflow lost the original link action");
                var hover = style.getHoverEvent();
                if (enabled) {
                    var image = ChatImageStyle.resolveHover(hover);
                    require(image != null && url.equals(image.getUrl()), "Reflow lost the image link");
                } else {
                    require(hover == null, "Decorated link persisted in chat history");
                }
            }

            // An external text component can already carry an image. Its caption is not a second target.
            String tag = open + url + "]]";
            var incoming = new HoverEvent(HoverEvent.Action.SHOW_TEXT, Component.literal(tag));
            messages.addMessage(Component.literal(label).setStyle(Style.EMPTY.withHoverEvent(incoming)));
            messages.rescaleChat();
            var target = ChatImageStyle.resolveHover(latestStyle(mc).getHoverEvent());
            require(target != null && url.equals(target.getUrl()), "Caption replaced the incoming show_text target");

            var tip = new HoverEvent(HoverEvent.Action.SHOW_TEXT, Component.literal("Example " + tag));
            messages.addMessage(Component.literal("Help").setStyle(Style.EMPTY.withHoverEvent(tip)));
            messages.rescaleChat();
            require(tip.equals(latestStyle(mc).getHoverEvent()) && ChatImageStyle.resolveHover(tip) == null,
                    "An example replaced its surrounding tooltip");
            for (String text : List.of("Help", tag + " note", tag + tag, open + url + ",broken]]")) {
                var ordinary = new HoverEvent(HoverEvent.Action.SHOW_TEXT, Component.literal(text));
                require(ChatImageStyle.resolveHover(ordinary) == null, "Ordinary tooltip treated as an image");
            }
            var link = Component.literal(url).setStyle(Style.EMPTY.withClickEvent(click));
            var cq = Component.literal("[CQ:image,url=").append(link).append("]");
            messages.addMessage(cq);
            var bridge = latestStyle(mc).getHoverEvent();
            var cqImage = ChatImageStyle.resolveHover(bridge);
            require(cqImage != null && url.equals(cqImage.getUrl()), "Split CQ tag lost the original URL");
            ChatImage.CONFIG.cqCode = false;
            messages.rescaleChat();
            checkPlainLink(mc, click, cq);
            var invalid = Component.literal(open).append(link).append(",broken]]");
            messages.addMessage(invalid);
            checkPlainLink(mc, click, invalid);
            ChatImage.CONFIG.experimentalTextComponentCompatibility = false;
            var disabled = Component.literal(open).append(link).append(",nsfw=true]]");
            messages.addMessage(disabled);
            checkPlainLink(mc, click, disabled);
            System.out.println("CHATIMAGE_TEST " + ID + " nested nsfw reflow history tooltip passed");
        } finally {
            ChatImage.CONFIG = saved;
            messages.rescaleChat();
        }
    }

    private static void checkPluginLinks(Minecraft mc, ClickEvent click) {
        var messages = mc.gui.getChat();
        String url = click.getValue();
        String id = "ci://0123456789abcdef0123456789abcdef";
        String filtered = "[[CICode,url=" + id + " gif,name=loop,nsfw=true]]";
        // A vanilla tooltip carries the filtered reference without writing a fictitious upload to chat.
        var tooltip = new HoverEvent(HoverEvent.Action.SHOW_TEXT, Component.literal(filtered));
        var attachment = Component.literal("loop").setStyle(Style.EMPTY.withHoverEvent(tooltip));
        messages.addMessage(attachment);
        messages.rescaleChat();
        var restored = ChatImageStyle.resolveHover(latestStyle(mc).getHoverEvent());
        require(restored != null && (id + ".gif").equals(restored.getUrl()) && restored.isNsfw()
                        && "loop".equals(restored.getName()) && attachment.getStyle().getHoverEvent() == tooltip,
                "Filtered attachment lost its target or changed history during reflow");

        // TrChat puts the address in its own clickable node and nests the path under an empty wrapper.
        var address = Component.literal("a.invalid").setStyle(Style.EMPTY.withClickEvent(
                new ClickEvent(ClickEvent.Action.COPY_TO_CLIPBOARD, "a.invalid")));
        var split = Component.literal("https://").append(address).append(Component.empty().append("/a.png"));
        messages.addMessage(split);
        var match = ChatImageStyle.resolveHover(latestStyle(mc).getHoverEvent());
        require(match != null && url.equals(match.getUrl()) && url.equals(split.getString()),
                "Empty plugin wrapper split the image URL or changed chat history");

        // SweetChat replaces the url field with a button whose tooltip discloses its target.
        var hint = new HoverEvent(HoverEvent.Action.SHOW_TEXT, Component.literal("Open: " + url));
        var button = Component.empty().setStyle(Style.EMPTY.withClickEvent(click).withHoverEvent(hint))
                .append("[").append(Component.empty().append("link")).append("]");
        var tag = Component.literal("[[CICode,url=").append(button).append(",nsfw=true]]");
        messages.addMessage(tag);
        messages.rescaleChat();
        var style = latestStyle(mc);
        var image = ChatImageStyle.resolveHover(style.getHoverEvent());
        require(image != null && url.equals(image.getUrl()) && image.isNsfw() && click.equals(style.getClickEvent()),
                "Plugin button lost its URL, confirmation flag or click action");
        require(button.getStyle().getHoverEvent() == hint, "Plugin button mutated in chat history");
        var mismatch = new HoverEvent(HoverEvent.Action.SHOW_TEXT, Component.literal(url + ".evil"));
        messages.addMessage(button.copy().setStyle(button.getStyle().withHoverEvent(mismatch)));
        require(mismatch.equals(latestStyle(mc).getHoverEvent()), "A URL prefix replaced the plugin tooltip");
    }

    private static void checkPlainLink(Minecraft mc, ClickEvent click, Component source) {
        var messages = mc.gui.getChat();
        double scale = messages.getScale();
        boolean found = false;
        int height = mc.font.wordWrapHeight(source, (int) (messages.getWidth() / scale));
        for (int y = 2; y < height; y += mc.font.lineHeight) {
            for (int x = 5; x < messages.getWidth() / scale; x += 3) {
                var style = messages.getClickedComponentStyleAt(x * scale,
                        mc.getWindow().getGuiScaledHeight() - 40 - y * scale);
                if (style != null && click.equals(style.getClickEvent())) {
                    require(style.getHoverEvent() == null, "Protected URL became a separate preview");
                    found = true;
                }
            }
            if (found) return;
        }
        throw new IllegalStateException("Missing original link in protected tag");
    }

    private static Style latestStyle(Minecraft mc) {
        var messages = mc.gui.getChat();
        // Vanilla anchors the chat four scaled pixels from the left and 40 pixels above the bottom.
        // Sample past the four-pixel continuation indent even if the label wraps.
        double scale = messages.getScale();
        var style = messages.getClickedComponentStyleAt(8.5 * scale,
                mc.getWindow().getGuiScaledHeight() - 40 - 2 * scale);
        require(style != null, "Missing rendered chat line");
        return style;
    }

    private static void openSettings(Minecraft mc) {
        var key = KeyBindings.gatherManaKeyMapping.getKey();
        KeyMapping.click(key);
        MinecraftForge.EVENT_BUS.post(new InputEvent.Key(key.getValue(), 0, GLFW.GLFW_PRESS, 0));
        require(mc.screen instanceof ConfigScreen, "Settings binding did not open the config screen");
    }

    private static void changeSlider(Minecraft mc, String option, double value, double minimum, double maximum) {
        ConfigScreen screen = (ConfigScreen) mc.screen;
        String title = Component.translatable(option + ".chatimage.gui").getString();
        var slider = screen.children().stream().filter(SettingSliderWidget.class::isInstance)
                .map(SettingSliderWidget.class::cast)
                .filter(widget -> widget.getMessage().getString().contains(title)).findFirst().orElseThrow();
        // The vanilla handle is eight pixels wide.
        double x = slider.getX() + 4 + (slider.getWidth() - 8) * (value - minimum) / (maximum - minimum);
        double y = slider.getY() + 10;
        require(screen.mouseClicked(x, y, 0), option + " slider missed the click");
        screen.mouseReleased(x, y, 0);
        if (option.equals("gif")) {
            require(slider.getMessage().getString().contains(String.format(Locale.ROOT, "%.2f×", value)),
                    "Expected a visible playback multiplier");
        }
    }

    private static void closeSettings(Minecraft mc, double rate) {
        require(mc.screen instanceof ConfigScreen, "Settings closed unexpectedly");
        mc.screen.onClose();
        require(mc.screen == null, "Settings did not close");
        require(ChatImage.CONFIG.gifRate == rate && ChatImage.CONFIG.timeout == 20,
                "Unexpected slider values in memory, expected rate " + rate + " and timeout 20");
        ChatImage.CONFIG = ChatImageConfig.loadConfig();
        require(ChatImage.CONFIG.gifRate == rate && ChatImage.CONFIG.timeout == 20,
                "Unexpected slider values on disk, expected rate " + rate + " and timeout 20");
    }

    private static void capture(Minecraft mc, String name) {
        try (NativeImage image = Screenshot.takeScreenshot(mc.getMainRenderTarget())) {
            image.writeToFile(OUTPUT.resolve(name + ".png"));
        } catch (IOException e) {
            throw new IllegalStateException(e);
        }
    }

    /** Shared by the single-player and network probes. Each probe owns its capture sequence. */
    static final class FrameWriter {
        private CompletableFuture<Void> pendingWrite = CompletableFuture.completedFuture(null);

        void capture(Minecraft mc, Path frames, String name, boolean crop, long now, long hit,
                     int left, int top, int w, int h, int x, int y) throws IOException {
            // Keep at most one crop in flight. The full away/return frames also flush the
            // last write and propagate any failure before the driver reports success.
            pendingWrite.join();
            var window = mc.getWindow();
            int gw = window.getGuiScaledWidth(), gh = window.getGuiScaledHeight();
            try (NativeImage screen = Screenshot.takeScreenshot(mc.getMainRenderTarget())) {
                int sw = screen.getWidth(), sh = screen.getHeight();
                Path output = frames.resolve(name + ".png");
                String line = String.format(Locale.ROOT, "%s,%d,%d,%d,%d,%f,%d,%d,%d,%d,%d,%d,%d,%d%n",
                        name, now, hit, sw, sh, window.getGuiScale(), left, top, w, h, gw, gh, x, y);
                if (crop) {
                    int col = Math.round((float) left * sw / gw);
                    int row = Math.round((float) top * sh / gh);
                    int cw = Math.round((float) (left + w) * sw / gw) - col;
                    int ch = Math.round((float) (top + h) * sh / gh) - row;
                    // Only the render thread reads the framebuffer. The worker owns an independent copy.
                    NativeImage part = new NativeImage(cw, ch, false);
                    try {
                        screen.copyRect(part, col, row, 0, 0, cw, ch, false, false);
                        pendingWrite = CompletableFuture.runAsync(() -> {
                            try (part) {
                                save(part, output, line);
                            } catch (IOException error) {
                                throw new UncheckedIOException(error);
                            }
                        });
                    } catch (RuntimeException | Error error) {
                        part.close();
                        throw error;
                    }
                } else {
                    save(screen, output, line);
                }
            }
        }

        private static void save(NativeImage image, Path output, String line) throws IOException {
            image.writeToFile(output);
            Files.writeString(output.resolveSibling("frames.csv"), line, StandardOpenOption.CREATE,
                    StandardOpenOption.APPEND);
        }
    }

    private static void capturePreview(Minecraft mc, String name, long now, boolean crop) {
        try {
            chat.writer.capture(mc, OUTPUT, name, crop, now, chat.hitNanos, chat.left, chat.top, chat.w, chat.h,
                    chat.hover ? chat.x : 0, chat.hover ? chat.y : 0);
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
    }

    @SubscribeEvent
    public static void render(TickEvent.RenderTickEvent event) {
        if (closed || event.phase != TickEvent.Phase.END) return;
        Minecraft mc = Minecraft.getInstance();
        if (mc.getOverlay() != null) return;
        long now = System.nanoTime();
        if (phase == 0 && mc.screen instanceof TitleScreen && !bootRendered) {
            if (titleStart == 0) titleStart = now;
            if (now - titleStart < 2_100_000_000L) return; // Allow the vanilla menu fade to finish.
            capture(mc, "boot");
            System.out.println("CHATIMAGE_BOOT " + ID + " rendered");
            bootRendered = true;
            return;
        }
        if (chat == null || mc.screen != chat) return;
        if (phase == 16 && ticks >= 5 && !worldRendered) {
            require(chat.edited(), "Chat input did not survive rendering");
            capture(mc, "world");
            System.out.println("CHATIMAGE_WORLD " + ID + " editable");
            worldRendered = true;
            return;
        }
        if (!chat.loaded || media >= MEDIA_COUNT) return;
        String prefix = MEDIA[media].prefix();
        if (phase == 4) {
            capturePreview(mc, prefix + "chart", now, false);
        } else if (phase == 8) {
            if (frames > 0 && now < nextFrame) return;
            if (frames == 0) firstFrame = now;
            // Two full cycles plus time to detect a stall after the last cycle.
            long duration = (2L * MEDIA[media].count() * 300 + 1800) * 1_000_000;
            capturePreview(mc, prefix + String.format(Locale.ROOT, "%03d", frames), now, frames != 0);
            frames++;
            nextFrame = now + 75_000_000L;
            if (now - firstFrame < duration) return;
        } else if (phase == 5 && ticks >= 5) {
            capturePreview(mc, prefix + "away", now, false);
            chat.hover = true;
            chat.loaded = false;
            chat.x = 0;
            stage(6);
            return;
        } else if (phase == 6) {
            capturePreview(mc, prefix + "return", now, false);
            stage(++media == MEDIA_COUNT ? 9 : 7);
            return;
        } else {
            return;
        }
        chat.hover = false;
        stage(5);
    }

    // Delegate hit testing and drawing to the real ChatScreen. Coordinates are
    // passed to this screen only. The OS pointer and keyboard are never used.
    private static final class Probe extends ChatScreen {
        // Fits in the edit box. Escaping the name to CICode exceeds 256 characters.
        private static final String LONG_COMMAND = "/chatimage send \"" + ",".repeat(50)
                + "\" https://example.invalid/preview.png";
        private final FrameWriter writer = new FrameWriter();
        boolean hover, loaded;
        String url;
        int x, y, left, top, w, h;
        long hitNanos;

        Probe() { super(""); }

        void requireEmptyInput() {
            require(input.getValue().isEmpty() && input.getHighlighted().isEmpty(), "Stale chat draft");
        }

        void edit() {
            input.setValue("typing-" + ID);
            require(charTyped('x', 0) && edited(), "Chat input is not editable");
        }

        boolean edited() {
            return input.getValue().equals("typing-" + ID + "x");
        }

        void submitText() {
            input.setValue(MESSAGE);
            require(keyPressed(GLFW.GLFW_KEY_ENTER, 0, 0), "Plain chat was not handled");
        }

        void replaceSelection() {
            List<Path> files = List.of(OUTPUT.resolve("chat.png"));
            ChatDraft draft = (ChatDraft) (Object) this;
            String code = PasteToolkit.format(files, true);
            boolean previous = ChatImage.CONFIG.autoUseFileName;
            try {
                ChatImage.CONFIG.autoUseFileName = false;
                input.setValue("");
                draft.chatimage$insert(code);
                String unnamed = input.getValue();
                require(unnamed.startsWith("[[CICode,url=ci-draft://"), "Unexpected name with opt-in disabled");
                ChatImage.CONFIG.autoUseFileName = true;
                input.setValue("");
                draft.chatimage$insert(code);
                require(input.getValue().startsWith("[[CICode,name=chat,url=ci-draft://"),
                        "Drop did not add the editable filename");
                String prefix = "x".repeat(256 - unnamed.length());
                input.setValue(prefix);
                draft.chatimage$insert(code);
                require(input.getValue().length() == 256 && input.getValue().startsWith(prefix + "[[CICode,url=")
                                && input.getValue().endsWith(".png]]"),
                        "Optional name displaced existing text or truncated the attachment");
            } finally {
                ChatImage.CONFIG.autoUseFileName = previous;
            }
            String bare = PasteToolkit.format(files, false);
            require(bare.startsWith("file:///"), "Missing bare test attachment");
            String source = "slot leftslotright";
            int start = source.lastIndexOf("slot");
            for (boolean reverse : new boolean[]{false, true}) {
                input.setValue(source);
                input.setCursorPosition(reverse ? start : start + 4);
                input.setHighlightPos(reverse ? start + 4 : start);
                require(input.getHighlighted().equals("slot"), "Could not prepare the selection");
                draft.chatimage$insert(bare);
                String edited = input.getValue();
                require(edited.matches("slot left ci-draft://[a-f0-9]{26}\\.png right"),
                        "Selection replacement changed surrounding text or spacing");
                require(input.getHighlighted().isEmpty() && input.getCursorPosition() == edited.indexOf("right"),
                        "Cursor not at the end of the insertion");
            }
        }

        void submitLongCommand() {
            input.setValue(LONG_COMMAND);
            require(input.getValue().equals(LONG_COMMAND), "Command truncated before submission");
            require(keyPressed(GLFW.GLFW_KEY_ENTER, 0, 0), "Enter was not handled");
            checkDraft();
        }

        void checkDraft() {
            require(minecraft.screen == this && input.getValue().equals(LONG_COMMAND), "Lost the overlong draft");
            require(!minecraft.gui.getChat().getRecentChat().contains(LONG_COMMAND), "Rejected command entered history");
        }

        void sendMedia(String name) {
            url = BASE + name;
            hover = true;
            loaded = false;
            x = 0;
            if (COMMANDS && media < 2) {
                String action = media == 0 ? "send Demo " : "url ";
                System.out.println("CHATIMAGE_COMMAND " + ID + " " + action.trim());
                handleChatInput("/chatimage " + action + url, false);
            } else if (name.endsWith("?case=bare")) {
                handleChatInput(url, false);
            } else {
                handleChatInput("[[CICode,url=" + url + ",name=" + name + "]]", false);
            }
        }

        @Override
        public void render(GuiGraphics gui, int mouseX, int mouseY, float partial) {
            var messages = minecraft.gui.getChat();
            if (hover && x == 0) {
                find: for (int row = height - 30; row > Math.max(0, height - 85); row -= 2) {
                    for (int col = 3; col < Math.min(width, 315); col += 3) {
                        var style = messages.getClickedComponentStyleAt(col, row);
                        if (style == null) continue;
                        var code = ChatImageStyle.resolveHover(style.getHoverEvent());
                        if (code != null && url.equals(code.getUrl())) {
                            x = col;
                            y = row;
                            hitNanos = System.nanoTime();
                            break find;
                        }
                    }
                }
            }
            super.render(gui, hover ? x : 0, hover ? y : 0, partial);
            if (!hover || x == 0 || loaded) return;
            var style = messages.getClickedComponentStyleAt(x, y);
            if (style == null) return;
            var code = ChatImageStyle.resolveHover(style.getHoverEvent());
            if (code == null || !url.equals(code.getUrl())) { x = 0; return; }
            if (COMMANDS && media < 2) {
                String name = media == 0 ? "Demo" : "codename.chatimage.default";
                require(name.equals(code.getName()), "Wrong image command display name");
            }
            var frame = code.getFrame();
            if (frame.getId() == null || frame.getWidth() <= 0 || frame.getHeight() <= 0) return;
            w = frame.getWidth();
            h = frame.getHeight();
            var cfg = ChatImage.CONFIG;
            left = Math.min(x + 6, width - w - cfg.paddingLeft - cfg.paddingRight - 6) + cfg.paddingLeft;
            top = Math.min(y - 6, height - h - cfg.paddingTop - cfg.paddingBottom - 6) + cfg.paddingTop;
            System.out.printf("CHATIMAGE_BOX %d %d %d %d %d %d %d%n", phase, left, top, w, h, width, height);
            loaded = true;
        }
    }
}
