package io.github.kituin.chatimage.message;

import io.github.kituin.ChatImageCode.ChatImageCode;
import io.github.kituin.ChatImageCode.ChatImageConfig;
import io.github.kituin.chatimage.tool.ChatImageStyle;
import #ClickEvent#;
import #HoverEvent#;

import java.util.List;

import static io.github.kituin.ChatImageCode.ChatImageCodeInstance.LOGGER;
import static io.github.kituin.chatimage.tool.SimpleUtil.createLiteralComponent;
import static io.github.kituin.chatimage.tool.SimpleUtil.createTranslatableComponent;

/** Minecraft component API differences, including the switch from Yarn to Mojang names on Fabric 26.x. */
public final class MinecraftMessages extends ComponentRewriter<#Component#, #MutableComponent#, #Style#> {
    private static final MinecraftMessages INSTANCE = new MinecraftMessages();
// IF >= *-1.19
//    private static final Object EMPTY_CONTENT = contents(#Component#.empty());
// END IF

    private MinecraftMessages() {
        super(#Component#.class);
    }

    public static void clear() {
        INSTANCE.clearCache();
        ChatImageStyle.clearHover();
    }

    /** Rebuild visible lines from the original history after a recognition setting changes. */
    public static void refresh() {
        clear();
// IF < fabric-26.1
//        net.minecraft.client.MinecraftClient.getInstance().inGameHud.getChatHud().reset();
// ELSE IF >= *-26.2
//        net.minecraft.client.Minecraft.getInstance().gui.hud.getChat().rescaleChat();
// ELSE
//        net.minecraft.client.Minecraft.getInstance().gui.getChat().rescaleChat();
// END IF
    }

    public static #Component# replace(#Component# message, ChatImageConfig config) {
        if (config == null) return message;
        try {
            return INSTANCE.rewrite(message, config);
        } catch (RuntimeException failure) {
            if (LOGGER != null) LOGGER.warn("Cannot process chat component", failure);
            return message;
        }
    }

    private static Object contents(#Component# message) {
// IF < *-1.19
//        return message;
// ELSE IF < fabric-26.1
//        return message.getContent();
// ELSE
//        return message.getContents();
// END IF
    }

    @Override
    List<#Component#> siblings(#Component# message) {
        return message.getSiblings();
    }

    @Override
    #Style# imageStyle(#Style# own, #Style# parent) {
        if (parent == null) return own;
        if (own.getColor() == null && parent.getColor() != null) own = own.withColor(parent.getColor());
// IF >= *-26.1 || fabric-1.21.11
//        if (own.getClickEvent() == null && parent.getClickEvent() != null) own = own.withClickEvent(parent.getClickEvent());
// END IF
        return own;
    }

    @Override
    String literalText(#Component# message) {
        Object value = contents(message);
// IF >= *-1.19
//        // A deserialized {"text":"","extra":[...]} can have a dedicated empty content type.
//        if (value == EMPTY_CONTENT) return "";
// END IF
        if (!(value instanceof #PlainTextContents#)) return null;
// IF < fabric-1.19
//        return message.asString();
// ELSE IF < forge-1.19
//        return ((#PlainTextContents#) value).getContents();
// ELSE IF < fabric-26.1
//        return ((#PlainTextContents#) value).string();
// ELSE
//        return ((#PlainTextContents#) value).text();
// END IF
    }

    @Override
    boolean hasAction(#Style# style) {
        return style.getClickEvent() != null || style.getHoverEvent() != null || style.getInsertion() != null;
    }

    @Override
    String linkTarget(#Style# style) {
        ClickEvent click = style.getClickEvent();
        HoverEvent hover = style.getHoverEvent();
// IF >= *-1.21.5
//        if (!(click instanceof ClickEvent.OpenUrl link) || !(hover instanceof HoverEvent.ShowText(#Component# hint))) return null;
//        String url = link.uri().toString();
// ELSE
//        if (click == null || click.getAction() != ClickEvent.Action.OPEN_URL || hover == null) return null;
//        #Component# hint = hover.getValue(HoverEvent.Action.SHOW_TEXT);
//        if (hint == null) return null;
//        String url = click.getValue();
// END IF
        // The plugin must also show the target to the player. Never parse a URL out of tooltip text.
        return showsTarget(hint.getString(), url) ? url : null;
    }

    @Override
    Translation translation(#Component# message) {
        Object value = contents(message);
        if (!(value instanceof #TranslatableContents#)) return null;
        #TranslatableContents# translation = (#TranslatableContents#) value;
// IF >= *-1.19.4
//        return new Translation(translation.getKey(), translation.getArgs(), translation.getFallback());
// ELSE
//        return new Translation(translation.getKey(), translation.getArgs(), null);
// END IF
    }

    @Override
    boolean isLocalPlayer(#Component# sender) {
// IF < fabric-26.1
//        #MinecraftClient# = net.minecraft.client.MinecraftClient.getInstance();
// ELSE
//        net.minecraft.client.Minecraft client = net.minecraft.client.Minecraft.getInstance();
// END IF
        return client.player != null && sender.getString().equals(client.player.getName().getString());
    }

    @Override
    #Style# style(#Component# message) {
        return message.getStyle();
    }

    @Override
    #Style# imageHover(#Style# own, #Style# parent) {
        if (ChatImageStyle.resolveHover(own.getHoverEvent()) == null) return null;
// IF >= *-1.21.11
//        return ChatImageStyle.withPreviewClick(imageStyle(own, parent));
// ELSE
//        return own;
// END IF
    }

    @Override
    #MutableComponent# image(ChatImageCode image, #Style# style) {
        return ChatImageStyle.messageFromCode(image, style);
    }

    @Override
    #MutableComponent# literal(String text, #Style# style) {
        return createLiteralComponent(text).setStyle(style);
    }

    @Override
    #MutableComponent# translated(Translation source, Object[] args, #Style# style) {
// IF >= *-1.19.4
//        if (source.fallback != null) {
//            return #Component#.translatableWithFallback(source.key, source.fallback, args).setStyle(style);
//        }
// END IF
        return createTranslatableComponent(source.key, args).setStyle(style);
    }

    @Override
    #MutableComponent# copy(#Component# message, #Style# style) {
// IF < fabric-1.19
//        // Yarn's old copy() omits siblings. Keep them in a new, mutable list.
//        return message.shallowCopy().setStyle(style);
// ELSE
//        return message.copy().setStyle(style);
// END IF
    }

    @Override
    void append(#MutableComponent# message, #Component# child) {
        message.append(child);
    }
}
