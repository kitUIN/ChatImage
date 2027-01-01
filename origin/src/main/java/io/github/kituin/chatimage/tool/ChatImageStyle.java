package io.github.kituin.chatimage.tool;

import io.github.kituin.ChatImageCode.ChatImageCode;
import io.github.kituin.chatimage.message.AttachmentReferences;
import #HoverEvent#;
import #Style#;
// IF >= *-1.21.11
//import #ClickEvent#;
//import #ResourceLocation#;
//import java.util.Optional;
// END IF

/** Images use a vanilla text tooltip containing one complete CICode. */
public final class ChatImageStyle {
    private static final ChatImageCode.Hover HOVER = new ChatImageCode.Hover();

    private ChatImageStyle() {}

    /** Ordinary tooltips and invalid tags stay with vanilla. Parsing never loads an image. */
    public static ChatImageCode resolveHover(HoverEvent hover) {
// IF >= *-1.21.5
//        if (!(hover instanceof HoverEvent.ShowText(#Component# text))) return null;
// ELSE
//        if (hover == null) return null;
//        #Component# text = hover.getValue(HoverEvent.Action.SHOW_TEXT);
//        if (text == null) return null;
// END IF
        String encoded = text.getString();
        return HOVER.resolve(encoded.startsWith("[[CICode,") ? AttachmentReferences.forParsing(encoded) : encoded);
    }

    public static void clearHover() {
        HOVER.clear();
    }

// IF >= *-1.21.11
//    // The chat hit tester skips styles without a click event. PreviewClicks consumes this marker locally.
//    public static final ClickEvent.Custom PREVIEW_CLICK = new ClickEvent.Custom(
//            #ResourceLocationfromNamespaceAndPath#("chatimage", "preview_click"), Optional.empty());
//
//    public static Style withPreviewClick(Style style) {
//        return style.getClickEvent() == null ? style.withClickEvent(PREVIEW_CLICK) : style;
//    }
//
// END IF
    public static Style withImage(Style style, ChatImageCode code) {
        if (code == null) return style;
        #Component# text = SimpleUtil.createLiteralComponent(code.toString());
// IF >= *-1.21.11
//        style = withPreviewClick(style);
// END IF
// IF >= *-1.21.5
//        return style.withHoverEvent(new HoverEvent.ShowText(text));
// ELSE
//        return style.withHoverEvent(new HoverEvent(HoverEvent.Action.SHOW_TEXT, text));
// END IF
    }

    public static Style getStyleFromCode(ChatImageCode code) {
        return getStyleFromCode(code, #ChatFormatting#.GREEN);
    }

    public static Style getStyleFromCode(ChatImageCode code, #ChatFormatting# color) {
        return withImage(Style.EMPTY, code).withColor(color);
    }

    public static #MutableComponent# messageFromCode(ChatImageCode code) {
        return messageFromCode(code, Style.EMPTY);
    }

    public static #MutableComponent# messageFromCode(ChatImageCode code, Style base) {
        #MutableComponent# caption = code.messageFromCode(
                SimpleUtil::createLiteralComponent,
                SimpleUtil::createTranslatableComponent,
                #MutableComponent#::append);
        Style style = withImage(base, code);
        if (style.getColor() == null) style = style.withColor(#ChatFormatting#.GREEN);
        return caption.setStyle(style);
    }
}
