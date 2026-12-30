package io.github.kituin.chatimage.bukkit;

import io.github.kituin.ChatImageCode.ChatImageCodeInstance;
import io.github.kituin.ChatImageCode.protocol.V2;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.player.PlayerQuitEvent;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.plugin.messaging.Messenger;
import org.bukkit.plugin.messaging.PluginMessageListener;
import org.bukkit.scheduler.BukkitScheduler;

public final class ChatImagePlugin extends JavaPlugin implements Listener, PluginMessageListener {
    private static final String C2S = "chatimage:v2_c2s";
    private static final String S2C = "chatimage:v2_s2c";
    private BukkitLogger serving;

    @Override
    public void onEnable() {
        if (hasChatImageMod("net.minecraftforge.fml.ModList", "get", "isLoaded")
                || hasChatImageMod("net.neoforged.fml.ModList", "get", "isLoaded")
                || hasChatImageMod("net.fabricmc.loader.api.FabricLoader", "getInstance", "isModLoaded")) {
            getLogger().warning("ChatImage mod is already loaded. Disabling the Bukkit plugin to avoid duplicate V2 replies.");
            getServer().getPluginManager().disablePlugin(this);
            return;
        }

        serving = new BukkitLogger(getLogger());
        ChatImageCodeInstance.LOGGER = serving;
        if (!V2.tryStartServer(getDataFolder().toPath())) {
            getLogger().severe("Cannot start ChatImage. Check chatimageconfig.json. No attachment channels registered.");
            release();
            getServer().getPluginManager().disablePlugin(this);
            return;
        }
        try {
            Messenger messenger = getServer().getMessenger();
            messenger.registerIncomingPluginChannel(this, C2S, this);
            messenger.registerOutgoingPluginChannel(this, S2C);
            getServer().getPluginManager().registerEvents(this, this);
        } catch (RuntimeException failure) {
            onDisable();
            throw failure;
        }
    }

    // Query the server's mod registry without linking the plugin to any particular loader.
    private boolean hasChatImageMod(String api, String accessor, String query) {
        try {
            Class<?> type = Class.forName(api, false, getServer().getClass().getClassLoader());
            Object registry = type.getMethod(accessor).invoke(null);
            return registry != null && Boolean.TRUE.equals(type.getMethod(query, String.class).invoke(registry, "chatimage"));
        } catch (ClassNotFoundException absent) {
            return false;
        } catch (ReflectiveOperationException | LinkageError | SecurityException failure) {
            getLogger().warning("Could not check for the ChatImage mod via " + api + ": " + failure);
            return false;
        }
    }

    @Override
    public void onPluginMessageReceived(String channel, Player player, byte[] message) {
        if (!C2S.equals(channel) || !canReply(player)) return;

        // Each message is a complete V2 frame. The core calls back on its worker thread.
        BukkitScheduler scheduler = getServer().getScheduler();
        BukkitLogger session = serving;
        V2.serverReceive(player, message, reply -> scheduler.runTask(this, () -> {
            if (session == serving && canReply(player)) player.sendPluginMessage(this, S2C, reply);
        }));
    }

    private boolean canReply(Player player) {
        // A reconnect can have the same UUID but must never receive a previous session's replies.
        return serving != null && isEnabled() && getServer().getPlayer(player.getUniqueId()) == player
                && player.getListeningPluginChannels().contains(S2C);
    }

    @EventHandler
    public void onQuit(PlayerQuitEvent event) {
        V2.serverDisconnect(event.getPlayer());
    }

    @Override
    public void onDisable() {
        // disablePlugin also calls onDisable when the mod owns the protocol.
        if (serving == null) return;
        try {
            Messenger messenger = getServer().getMessenger();
            messenger.unregisterIncomingPluginChannel(this);
            messenger.unregisterOutgoingPluginChannel(this);
        } finally {
            release();
        }
    }

    private void release() {
        BukkitLogger logger = serving;
        serving = null;
        V2.stopServerAndWait();
        if (ChatImageCodeInstance.LOGGER == logger) ChatImageCodeInstance.LOGGER = null;
    }
}