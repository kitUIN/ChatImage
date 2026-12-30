package io.github.kituin.chatimage.command;

import com.mojang.brigadier.Command;
import com.mojang.brigadier.CommandDispatcher;
import com.mojang.brigadier.builder.LiteralArgumentBuilder;
import com.mojang.brigadier.builder.RequiredArgumentBuilder;
import io.github.kituin.ChatImageCode.ImageAccess;

import java.util.function.BiConsumer;
import java.util.function.BinaryOperator;

import static com.mojang.brigadier.arguments.StringArgumentType.*;

/** Common Brigadier grammar. Only feedback and signed chat delivery depend on the loader. */
public final class ImageCommands {
    private ImageCommands() {}

    public static <S> void register(CommandDispatcher<S> dispatcher, boolean helpAtRoot,
                                    Command<S> help, Command<S> reload, BiConsumer<S, String> send) {
        LiteralArgumentBuilder<S> root = LiteralArgumentBuilder.literal("chatimage");
        if (helpAtRoot) root.executes(help);
        dispatcher.register(root
                .then(LiteralArgumentBuilder.<S>literal("send")
                        .then(RequiredArgumentBuilder.<S, String>argument("name", string())
                                .then(url(send, true))))
                .then(LiteralArgumentBuilder.<S>literal("url").then(url(send, false)))
                .then(LiteralArgumentBuilder.<S>literal("help").executes(help))
                .then(LiteralArgumentBuilder.<S>literal("reload").executes(reload)));
    }

    private static <S> RequiredArgumentBuilder<S, String> url(BiConsumer<S, String> send, boolean named) {
        return RequiredArgumentBuilder.<S, String>argument("url", greedyString()).executes(context -> {
            String message = ImageAccess.imageCommand(getString(context, "url"),
                    named ? getString(context, "name") : null);
            if (message.isEmpty()) return 0;
            send.accept(context.getSource(), message);
            return Command.SINGLE_SUCCESS;
        });
    }

    public interface HelpLine<C> {
        C create(String suggestion, String label, String translation);
    }

    public static <C> C help(int width, HelpLine<C> render, BinaryOperator<C> append) {
        C result = line(width, render, "help", "");
        result = append.apply(result, line(width, render, "send", "<name> <url>"));
        result = append.apply(result, line(width, render, "url", "<url>"));
        return append.apply(result, line(width, render, "reload", ""));
    }

    private static <C> C line(int width, HelpLine<C> render, String command, String args) {
        String suggestion = "/chatimage " + command + (args.isEmpty() && command.equals("help") ? "" : " ");
        StringBuilder label = new StringBuilder(suggestion).append(args);
        while (label.length() < width) label.append(' ');
        return render.create(suggestion, label.toString(), command + ".chatimage.command");
    }
}
