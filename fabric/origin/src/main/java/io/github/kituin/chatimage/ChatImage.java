package io.github.kituin.chatimage;

import io.github.kituin.ChatImageCode.ChatImageCodeInstance;
import io.github.kituin.ChatImageCode.protocol.V2;
import io.github.kituin.chatimage.integration.ChatImageLogger;
import io.github.kituin.chatimage.network.ChatImagePacket;
import net.fabricmc.api.ModInitializer;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerLifecycleEvents;
import net.fabricmc.loader.api.FabricLoader;

// IF fabric-1.16.5
//import org.apache.logging.log4j.LogManager;
//import org.apache.logging.log4j.Logger;
// ELSE
//import com.mojang.logging.LogUtils;
//import org.slf4j.Logger;
// END IF

/**
 * @author kitUIN
 */
public class ChatImage implements ModInitializer {
// IF fabric-1.16.5
//    public static final Logger LOGGER = LogManager.getLogger();
// ELSE
//    public static final Logger LOGGER = LogUtils.getLogger();
// END IF
    static {
        ChatImageCodeInstance.LOGGER = new ChatImageLogger();
    }

    @Override
    public void onInitialize() {
        ServerLifecycleEvents.SERVER_STARTING.register(server -> V2.startServer(FabricLoader.getInstance().getConfigDir()));
        ServerLifecycleEvents.SERVER_STOPPED.register(server -> V2.stopServer());
        ChatImagePacket.register();
    }
}