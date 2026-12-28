package io.github.kituin.chatimage.tool;

import com.mojang.serialization.Codec;
import com.mojang.serialization.DataResult;
import io.github.kituin.ChatImageCode.ChatImageCode;
import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.ClickEvent;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.HoverEvent;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.network.chat.Style;
import net.minecraft.resources.Identifier;

import java.util.Optional;

/**
 * @author kitUIN
 */
public class ChatImageStyle {
    /**
     * 暴露 ChatImageCode 的原始 url（例如本地图片的 file: URI），
     * 避免 getUrl() 返回解码后的 Windows 路径导致悬浮提示失效。
     */
    public interface OriginalUrl {
        String chatimage$originalUrl();
    }

// IF >= fabric-1.20.3
    public static final com.mojang.serialization.MapCodec<ChatImageCode> MAP_CODEC = com.mojang.serialization.codecs.RecordCodecBuilder.mapCodec(obj -> obj.group(
        com.mojang.serialization.Codec.STRING.fieldOf("url").forGetter(ChatImageCode::getUrl),
        com.mojang.serialization.Codec.BOOL.optionalFieldOf("nsfw", false).forGetter(ChatImageCode::isNsfw)
    ).apply(obj, (url, nsfw) -> new ChatImageCode.Builder().setNsfw(nsfw).setUrlForce(url).build()));
    public static final com.mojang.serialization.Codec<ChatImageCode> CODEC = MAP_CODEC.codec();

// END IF


    // Accept the original ActionLib JSON without mutating the vanilla action enum.
    // Decoding a book or a command must never trigger a download.
    public static Codec<HoverEvent> withImageAction(Codec<HoverEvent> vanilla) {
        Codec<String> action = Codec.STRING.validate(name -> "show_chatimage".equals(name)
                ? DataResult.success(name) : DataResult.error(() -> "Expected show_chatimage"));
        return vanilla.withAlternative(Codec.mapPair(action.fieldOf("action"), MAP_CODEC).codec(),
                pair -> new HoverEvent.ShowText(Component.literal(hoverCode(pair.getSecond()))));
    }

    // ChatImageCode 0.12.2 writes the suffix into a second nsfw field for custom
    // prefixes. Keep display decoration on the message, never in the hover payload.
    private static String hoverCode(ChatImageCode code) {
        String url = code.getUrl();
        if (code instanceof OriginalUrl original
                && original.chatimage$originalUrl() != null
                && original.chatimage$originalUrl().startsWith("file:")) {
            url = original.chatimage$originalUrl();
        }
        return "[[CICode,nsfw=" + code.isNsfw() + ",url=" + url + "]]";
    }

    /**
     * NSFW 确认点击标记
     */
    public static final Identifier CONFIRM_NSFW = Identifier.fromNamespaceAndPath("chatimage", "confirm_nsfw");

    /**
     * 在保留原有样式的基础上附加悬浮图片样式
     *
     * @param style 原有样式
     * @param code  {@link ChatImageCode}
     * @return 附加悬浮图片样式后的样式
     */
    public static Style withImage(Style style, ChatImageCode code) {
        if (code == null) return style;
        Style result = style.withHoverEvent(
                new HoverEvent.ShowText(Component.literal(hoverCode(code)))
        );
        if (code.isNsfw() && result.getClickEvent() == null) {
            result = result.withClickEvent(new ClickEvent.Custom(CONFIRM_NSFW, Optional.empty()));
        }
        return result;
    }

    /**
     * 文本 悬浮图片样式
     *
     * @param code {@link ChatImageCode}
     * @return 悬浮图片样式
     */
    public static Style getStyleFromCode(ChatImageCode code) {
        return getStyleFromCode(code, ChatFormatting.GREEN);
    }

    /**
     * 文本 悬浮图片样式
     *
     * @param code  {@link ChatImageCode}
     * @param color 颜色
     * @return 悬浮图片样式
     */
    public static Style getStyleFromCode(ChatImageCode code, ChatFormatting color) {
        return withImage(Style.EMPTY, code).withColor(color);
    }

    /**
     * 获取悬浮图片样式的Text消息
     *
     * @param code {@link ChatImageCode}
     * @return {@link MutableComponent}
     */
    public static MutableComponent messageFromCode(ChatImageCode code) {
        MutableComponent t = code.messageFromCode(
// IF fabric-1.16.5 || fabric-1.18.2
//                LiteralText::new,
//                TranslatableText::new,
//                (obj, s)-> (BaseText) obj.append(s));
// ELSE
                Component::literal,
                Component::translatable,
                MutableComponent::append);
// END IF
        Style style = ChatImageStyle.getStyleFromCode(code);
        return t.withStyle(style);
    }

}
