// ONLY >= neoforge-26.1
// RENAME ChatImage.java
package io.github.kituin.chatimage;

import com.mojang.logging.LogUtils;
import org.slf4j.Logger;
import net.neoforged.fml.common.Mod;
import net.neoforged.fml.loading.FMLPaths;
import net.neoforged.neoforge.event.server.ServerStartingEvent;
import net.neoforged.bus.api.IEventBus;
import io.github.kituin.ChatImageCode.protocol.V2;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.server.ServerStoppedEvent;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.player.Player;
import io.github.kituin.ChatImageCode.ChatImageCodeInstance;
import io.github.kituin.chatimage.integration.ChatImageLogger;
import io.github.kituin.chatimage.network.ChatImagePacket;

@Mod("chatimage")
public final class ChatImage {
    public static final Logger LOGGER = LogUtils.getLogger();

    public ChatImage(IEventBus bus) {
        ChatImageCodeInstance.LOGGER = new ChatImageLogger();
        bus.addListener(ChatImagePacket::register);
        NeoForge.EVENT_BUS.addListener((ServerStartingEvent starting) -> V2.startServer(FMLPaths.CONFIGDIR.get()));
        NeoForge.EVENT_BUS.addListener((ServerStoppedEvent stopped) -> V2.stopServer());
        NeoForge.EVENT_BUS.addListener((PlayerEvent.PlayerLoggedOutEvent event) -> {
            // This event returns Player in 26.1 and ServerPlayer in later 26.x releases.
            Player player = event.getEntity();
            if (player instanceof ServerPlayer sender) V2.serverDisconnect(sender.connection);
        });
    }
}
