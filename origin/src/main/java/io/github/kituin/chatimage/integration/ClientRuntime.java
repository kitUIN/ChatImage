package io.github.kituin.chatimage.integration;

import io.github.kituin.ChatImageCode.ChatImageCodeInstance;
import io.github.kituin.ChatImageCode.ChatImageConfig;
import io.github.kituin.ChatImageCode.ClientStorage;
import io.github.kituin.ChatImageCode.ImageAccess;
import io.github.kituin.ChatImageCode.protocol.V2;
import io.github.kituin.chatimage.message.MinecraftMessages;
import io.github.kituin.chatimage.network.PlaySession;

import java.nio.file.Path;

/** The loader owns event registration. Each client owns exactly one active Play session. */
public final class ClientRuntime {
    private ClientRuntime() {}

    public static ChatImageConfig initialize(Path configDirectory) {
        ChatImageCodeInstance.LOGGER = new ChatImageLogger();
        ChatImageConfig.configFile = configDirectory.resolve("chatimageconfig.json").toFile();
        ChatImageConfig config = ChatImageConfig.loadConfig();
        ChatImageCodeInstance.CLIENT_ADAPTER = new ChatImageClientAdapter();
        ImageAccess.resetLocalPolicy();
        return config;
    }

    public static PlaySession sessions() {
        return new PlaySession(connection -> {
            V2.disconnect(connection);
            MinecraftMessages.clear();
            ClientStorage.clear();
        });
    }
}