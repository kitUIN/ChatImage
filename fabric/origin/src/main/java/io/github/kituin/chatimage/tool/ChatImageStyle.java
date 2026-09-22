package io.github.kituin.chatimage.tool;

import io.github.kituin.ChatImageCode.ChatImageCode;
import io.github.kituin.ChatImageCode.exception.InvalidChatImageCodeException;
// IF >= fabric-26.1
//import net.minecraft.network.chat.*;
//import net.minecraft.ChatFormatting;
// ELSE
//import net.minecraft.text.*;
//import net.minecraft.util.Formatting;
// END IF

/**
 * @author kitUIN
 */
public class ChatImageStyle {
// IF >= fabric-1.20.3
//    public static final com.mojang.serialization.MapCodec<ChatImageCode> MAP_CODEC = com.mojang.serialization.codecs.RecordCodecBuilder.mapCodec(obj -> obj.group(
//        com.mojang.serialization.Codec.STRING.fieldOf("url").forGetter(ChatImageCode::getUrl),
//        com.mojang.serialization.Codec.BOOL.optionalFieldOf("nsfw", false).forGetter(ChatImageCode::isNsfw)
//    ).apply(obj, (url, nsfw) -> new ChatImageCode.Builder().setNsfw(nsfw).setUrlForce(url).build()));
//    public static final com.mojang.serialization.Codec<ChatImageCode> CODEC = MAP_CODEC.codec();
//
// END IF
// IF >= fabric-26.1
//    /**
//     * 26.1+ (Mojmap) 中 {@link HoverEvent.Action} 已是 final enum, 无法注册自定义动作
//     * (仅 SHOW_TEXT / SHOW_ITEM / SHOW_ENTITY).
//     * 这里返回 SHOW_TEXT 只是为了让接口成立, 真实语义由 DrawContextMixin 在
//     * {@code GuiGraphicsExtractor#componentHoverEffect} 中抢先识别 ShowImage 并接管渲染来保证;
//     * 该对象仅在客户端本地创建, 不会参与序列化/反序列化.
//     */
//    public static record ShowImage(ChatImageCode value) implements HoverEvent {
//
//        public Action action() {
//            return Action.SHOW_TEXT;
//        }
//    }
// ELSE IF >= fabric-1.21.5
//    public static record ShowImage(ChatImageCode value) implements HoverEvent {
//        public static final com.mojang.serialization.MapCodec<ShowImage> CODEC = com.mojang.serialization.codecs.RecordCodecBuilder.mapCodec(obj -> obj.group(
//                ChatImageStyle.MAP_CODEC.forGetter(ShowImage::value)
//        ).apply(obj, ShowImage::new));
//
//
//        public ShowImage(ChatImageCode value) {
//            this.value = value;
//        }
//
//        public Action getAction() {
//            return Action.valueOf("SHOW_IMAGE");
//        }
//
//        public ChatImageCode value() {
//            return this.value;
//        }
//    }
// ELSE IF >= fabric-1.20.5
//     public static final HoverEvent.Action<ChatImageCode> SHOW_IMAGE = new HoverEvent.Action<>(
//         "show_chatimage",
//         true,
//         CODEC,
//         ChatImageStyle::legacySerializer);
//     private static com.mojang.serialization.DataResult<ChatImageCode> legacySerializer(Text text, @org.jetbrains.annotations.Nullable net.minecraft.registry.RegistryOps<?> ops) {
//         try {
//             return com.mojang.serialization.DataResult.success(new ChatImageCode.Builder().fromCode(text.toString()).build());
//         } catch (InvalidChatImageCodeException e) {
//             return com.mojang.serialization.DataResult.error(() -> "Failed to parse ChatImageCode: " + e.getMessage());
//         }
//     }
// ELSE IF >= fabric-1.20.3
//    public static final HoverEvent.Action<ChatImageCode> SHOW_IMAGE = new HoverEvent.Action<>(
//            "show_chatimage",
//            true,
//            CODEC,
//            ChatImageStyle::legacySerializer);
//    private static com.mojang.serialization.DataResult<ChatImageCode> legacySerializer(Text text) {
//        try {
//            return com.mojang.serialization.DataResult.success(new ChatImageCode.Builder().fromCode(text.toString()).build());
//        } catch (InvalidChatImageCodeException e) {
//            return com.mojang.serialization.DataResult.error(() -> "Failed to parse ChatImageCode: " + e.getMessage());
//        }
//    }
// ELSE
//    public static final HoverEvent.Action<ChatImageCode> SHOW_IMAGE =
//        new HoverEvent.Action<>("show_chatimage", true,
//                ChatImageCode::fromJson,
//                ChatImageCode::toJson,
//                ChatImageStyle::fromJson);
// END IF


    /**
     * 文本 悬浮图片样式
     *
     * @param code {@link ChatImageCode}
     * @return 悬浮图片样式
     */
    public static Style getStyleFromCode(ChatImageCode code) {
// IF >= fabric-26.1
//        return getStyleFromCode(code, ChatFormatting.GREEN);
// ELSE
//        return getStyleFromCode(code, Formatting.GREEN);
// END IF
    }

    /**
     * 文本 悬浮图片样式
     *
     * @param code  {@link ChatImageCode}
     * @param color 颜色
     * @return 悬浮图片样式
     */
    public static Style getStyleFromCode(ChatImageCode code,
// IF >= fabric-26.1
//            ChatFormatting color) {
// ELSE
//            Formatting color) {
// END IF
        Style style = Style.EMPTY.withHoverEvent(
// IF >= fabric-1.21.5
//                new ShowImage(code)
// ELSE
//                 new HoverEvent(SHOW_IMAGE, code)
// END IF
        );
        return style.withColor(color);
    }

    /**
     * 获取悬浮图片样式的Text消息
     *
     * @param code {@link ChatImageCode}
     * @return {@link MutableText}
     */
    public static
// IF >= fabric-26.1
//            MutableComponent
// ELSE
//            MutableText
// END IF
    messageFromCode(ChatImageCode code) {
// IF >= fabric-26.1
//        MutableComponent t = code.messageFromCode(
//                Component::literal,
//                Component::translatable,
//                MutableComponent::append);
// ELSE IF fabric-1.16.5 || fabric-1.18.2
//        MutableText t = code.messageFromCode(
//                LiteralText::new,
//                TranslatableText::new,
//                (obj, s)-> (BaseText) obj.append(s));
// ELSE
//        MutableText t = code.messageFromCode(
//                Text::literal,
//                Text::translatable,
//                MutableText::append);
// END IF
        Style style = ChatImageStyle.getStyleFromCode(code);
// IF >= fabric-26.1
//        return t.withStyle(style);
// ELSE
//        return t.fillStyle(style);
// END IF
    }

// IF < fabric-1.20.3
//    public static ChatImageCode fromJson(Text text) {
//        try {
//            return io.github.kituin.ChatImageCode.ChatImageCodeInstance.createBuilder().fromCode(text.toString()).build();
//        } catch (InvalidChatImageCodeException e) {
//            return io.github.kituin.ChatImageCode.ChatImageCodeInstance.createBuilder().build();
//        }
//    }
// END IF



}
