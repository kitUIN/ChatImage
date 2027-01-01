package io.github.kituin.chatimage.integration;

import io.github.kituin.ChatImageCode.ChatImageCodeInstance;
import io.github.kituin.ChatImageCode.ChatImageConfig;
import io.github.kituin.ChatImageCode.ClientStorage;
import io.github.kituin.ChatImageCode.ImageAccess;
import io.github.kituin.ChatImageCode.protocol.V2;
import io.github.kituin.chatimage.message.MinecraftMessages;
import io.github.kituin.chatimage.network.PlaySession;
import io.github.kituin.chatimage.paste.ChatDraft;
import io.github.kituin.chatimage.paste.DraftController;

import java.nio.file.Path;

/** The loader owns event registration. Each client owns exactly one active Play session. */
public final class ClientRuntime {
    private ClientRuntime() {}

    public static ChatImageConfig initialize(Path configDirectory) {
        ChatImageCodeInstance.LOGGER = new ChatImageLogger();
        ChatImageConfig.configFile = configDirectory.resolve("chatimageconfig.json").toFile();
        ChatImageConfig config = ChatImageConfig.loadConfig();
        ChatImageCodeInstance.CLIENT_ADAPTER = new ChatImageClientAdapter() {
            @Override
            public void uploadStarted() {
                DraftController draft = currentDraft();
                if (draft != null) draft.uploadStarted();
            }
        };
        ImageAccess.resetLocalPolicy();
        return config;
    }

    public static DraftController currentDraft() {
// IF >= *-26.1
//        Object screen = io.github.kituin.chatimage.tool.SimpleUtil.getScreen(net.minecraft.client.Minecraft.getInstance());
// ELSE IF >= fabric-1.16.5
//        Object screen = net.minecraft.client.MinecraftClient.getInstance().currentScreen;
// ELSE
//        Object screen = net.minecraft.client.Minecraft.getInstance().screen;
// END IF
        return screen instanceof ChatDraft ? ((ChatDraft) screen).chatimage$controller() : null;
    }

    public static PlaySession sessions() {
        return new PlaySession(connection -> {
            V2.disconnect(connection);
            MinecraftMessages.clear();
            ClientStorage.clear();
        });
    }
}
