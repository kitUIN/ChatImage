// ONLY >= fabric-26.1
package io.github.kituin.chatimage.tool;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import io.github.kituin.ChatImageCode.ChatImageBoolean;
import io.github.kituin.ChatImageCode.ChatImageCode;
import io.github.kituin.ChatImageCode.ChatImageCodeTool;
import io.github.kituin.chatimage.ChatImage;
import net.fabricmc.loader.api.FabricLoader;
import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.ClickEvent;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.ComponentContents;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.network.chat.Style;
import net.minecraft.network.chat.contents.PlainTextContents;
import net.minecraft.server.level.ServerPlayer;

import java.net.URI;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.Locale;

/**
 * 服务端侧: 把聊天内容里的 CICode 改写成对「未安装 ChatImage 的客户端」可读的提示。
 * <p>
 * 背景: CICode 只是一段普通文本(形如 {@code [[CICode,url=...,nsfw=false,name=]]}),
 * 装了模组的客户端在 {@code ChatComponentMixin} 里把它换成可悬浮的组件;
 * 原版客户端则会把原始代码原样显示出来, 玩家既看不懂也不知道该装什么。
 * 这里在服务端按收件人分别投递: 装了模组的不动, 没装的换成
 * <pre>[图片名](安装 ChatImage 模组以查看)</pre>
 * 图片 URL 若是 http(s), 还会附上可点击打开的超链接, 让原版玩家至少能点开看原图。
 * <p>
 * 服务端配置文件(可选, 不存在则用默认值) {@code config/chatimage-server.json}:
 * <pre>
 * {
 *   "vanillaHint": true,
 *   "hintZh": "(安装 ChatImage 模组以查看)",
 *   "hintEn": "(Install ChatImage to view)"
 * }
 * </pre>
 *
 * @author MinCiallo
 */
public final class ChatImageVanillaHint {

    /**
     * 服务端配置文件(相对 config 目录), 可选。
     */
    private static final String CONFIG_FILE_NAME = "chatimage-server.json";

    private static final String DEFAULT_NAME_ZH = "图片";
    private static final String DEFAULT_NAME_EN = "Image";
    private static final String DEFAULT_HINT_ZH = "(安装 ChatImage 模组以查看)";
    private static final String DEFAULT_HINT_EN = "(Install ChatImage to view)";

    private static boolean loaded = false;
    private static boolean enabled = true;
    private static String hintZh = DEFAULT_HINT_ZH;
    private static String hintEn = DEFAULT_HINT_EN;

    private ChatImageVanillaHint() {
    }

    /**
     * 该功能是否启用。
     *
     * @return 是否启用
     */
    public static boolean isEnabled() {
        ensureLoaded();
        return enabled;
    }

    /**
     * 取收件人客户端的语言代码(如 {@code zh_cn} / {@code en_us}), 用于选择提示文案。
     *
     * @param player 收件人
     * @return 语言代码, 取不到时返回 {@code null}
     */
    public static String language(ServerPlayer player) {
        try {
            return player.clientInformation().language();
        } catch (Exception e) {
            return null;
        }
    }

    /**
     * 把组件中含有的 CICode 替换成提示。
     *
     * @param message  原始消息正文(不含发言人前缀)
     * @param language 收件人客户端语言
     * @return 改写后的组件; 若原文不含 CICode 则返回 {@code null}
     */
    public static Component replace(Component message, String language) {
        ensureLoaded();
        boolean[] changed = {false};
        Component result = replaceNode(message, language, changed);
        return changed[0] ? result : null;
    }

    /**
     * 递归改写组件树, 保留原有样式与兄弟节点。
     */
    private static Component replaceNode(Component node, String language, boolean[] changed) {
        ComponentContents contents = node.getContents();
        Component replaced = contents instanceof PlainTextContents plain
                ? replaceInText(plain.text(), node.getStyle(), language, changed)
                : null;
        MutableComponent result;
        if (replaced instanceof MutableComponent mutable) {
            result = mutable;
        } else {
            result = node.copy();
            result.getSiblings().clear();
        }
        for (Component sibling : node.getSiblings()) {
            result.append(replaceNode(sibling, language, changed));
        }
        return result;
    }

    /**
     * 对一段纯文本做 CICode 识别与替换。没有命中时返回 {@code null}。
     * <p>
     * 识别逻辑直接复用模组自身的 {@link ChatImageCodeTool#sliceMsg}, 与客户端渲染
     * 走同一套解析, 避免服务端与客户端对「什么才算 CICode」的理解出现偏差。
     */
    private static Component replaceInText(String text, Style style, String language, boolean[] changed) {
        if (text == null || text.isEmpty()) {
            return null;
        }
        ChatImageBoolean allString = new ChatImageBoolean(true);
        List<Object> parts;
        try {
            parts = ChatImageCodeTool.sliceMsg(text, false, allString,
                    e -> ChatImage.LOGGER.error("slice msg error: {}", e.getMessage()));
        } catch (Exception e) {
            ChatImage.LOGGER.warn("解析 CICode 失败: {}", e.getMessage());
            return null;
        }
        if (parts == null || allString.isValue()) {
            return null;
        }
        MutableComponent result = Component.literal("");
        try {
            ChatImageCodeTool.buildMsg(parts,
                    part -> result.append(Component.literal(part).setStyle(style)),
                    code -> result.append(hintOf(code, language)));
        } catch (Exception e) {
            ChatImage.LOGGER.warn("构建提示失败: {}", e.getMessage());
            return null;
        }
        changed[0] = true;
        return result;
    }

    /**
     * 为单个 CICode 生成提示: {@code [图片名] + 灰色斜体的安装提示}。
     * 图片名优先取 CICode 自带的 {@code name}; 没有则用与客户端一致的中英文默认名。
     */
    private static Component hintOf(ChatImageCode code, String language) {
        boolean zh = isChinese(language);
        String name = code.getName();
        if (name == null || name.isBlank()) {
            name = zh ? DEFAULT_NAME_ZH : DEFAULT_NAME_EN;
        }
        Style nameStyle = Style.EMPTY.withColor(ChatFormatting.GREEN);
        URI uri = httpUri(code.getUrl());
        if (uri != null) {
            nameStyle = nameStyle.withClickEvent(new ClickEvent.OpenUrl(uri));
        }
        MutableComponent result = Component.literal("[" + name + "]").setStyle(nameStyle);
        result.append(Component.literal(zh ? hintZh : hintEn)
                .setStyle(Style.EMPTY.withColor(ChatFormatting.DARK_GRAY).withItalic(true)));
        return result;
    }

    private static boolean isChinese(String language) {
        return language != null && language.toLowerCase(Locale.ROOT).startsWith("zh");
    }

    /**
     * 只有 http(s) 的地址才能作为 {@link ClickEvent.OpenUrl} 下发给原版客户端;
     * file:/// 之类的本地路径对收件人没有意义。
     */
    private static URI httpUri(String url) {
        if (url == null || url.isEmpty()) {
            return null;
        }
        String lower = url.toLowerCase(Locale.ROOT);
        if (!lower.startsWith("http://") && !lower.startsWith("https://")) {
            return null;
        }
        try {
            return URI.create(url);
        } catch (Exception e) {
            return null;
        }
    }

    /**
     * 惰性读取服务端配置。文件不存在或解析失败时保持默认值(启用 + 内置文案)。
     * <p>
     * 整个读取过程(含 {@link FabricLoader} 取配置目录)都包在 try 里:
     * 本方法是在聊天广播路径上被调用的, 这里抛异常会直接炸掉整条聊天消息,
     * 配置读取失败必须只降级为「用默认值」。
     */
    private static synchronized void ensureLoaded() {
        if (loaded) {
            return;
        }
        loaded = true;
        try {
            Path path = FabricLoader.getInstance().getConfigDir().resolve(CONFIG_FILE_NAME);
            if (!Files.isRegularFile(path)) {
                return;
            }
            JsonElement root = JsonParser.parseString(Files.readString(path, StandardCharsets.UTF_8));
            if (!root.isJsonObject()) {
                return;
            }
            JsonObject json = root.getAsJsonObject();
            if (json.has("vanillaHint") && !json.get("vanillaHint").isJsonNull()) {
                enabled = json.get("vanillaHint").getAsBoolean();
            }
            hintZh = optString(json, "hintZh", DEFAULT_HINT_ZH);
            hintEn = optString(json, "hintEn", DEFAULT_HINT_EN);
        } catch (Throwable e) {
            ChatImage.LOGGER.warn("读取 {} 失败, 使用默认配置: {}", CONFIG_FILE_NAME, e.toString());
        }
    }

    private static String optString(JsonObject json, String key, String fallback) {
        if (!json.has(key) || json.get(key).isJsonNull()) {
            return fallback;
        }
        String value = json.get(key).getAsString();
        return value.isEmpty() ? fallback : value;
    }
}
