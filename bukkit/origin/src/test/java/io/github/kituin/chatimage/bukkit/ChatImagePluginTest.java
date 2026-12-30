package io.github.kituin.chatimage.bukkit;

import io.github.kituin.ChatImageCode.ChatImageCodeInstance;
import io.github.kituin.ChatImageCode.protocol.Frame;
import io.github.kituin.ChatImageCode.protocol.V2;
import net.minecraftforge.fml.ModList;
import org.bukkit.Server;
import org.bukkit.entity.Player;
import org.bukkit.event.player.PlayerQuitEvent;
import org.bukkit.plugin.PluginManager;
import org.bukkit.plugin.messaging.StandardMessenger;
import org.bukkit.scheduler.BukkitScheduler;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import org.mockito.ArgumentCaptor;
import org.mockito.MockedStatic;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Collections;
import java.util.UUID;
import java.util.concurrent.BlockingQueue;
import java.util.concurrent.LinkedBlockingQueue;
import java.util.concurrent.TimeUnit;
import java.util.logging.Logger;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

class ChatImagePluginTest {
    private static final String C2S = "chatimage:v2_c2s";
    private static final String S2C = "chatimage:v2_s2c";
    private final StandardMessenger messenger = new StandardMessenger();
    private final ChatImagePlugin plugin = mock(ChatImagePlugin.class, CALLS_REAL_METHODS);
    private final Server server = mock(Server.class);
    private final Player player = mock(Player.class);
    private final UUID id = UUID.randomUUID();
    private final BlockingQueue<Runnable> queued = new LinkedBlockingQueue<>();
    private final Frame hello = Frame.hello(Frame.RAW, 1 << 20, Frame.MAX_CHUNK, 8);

    @BeforeEach
    void setup(@TempDir Path folder) throws Exception {
        doReturn(folder.toFile()).when(plugin).getDataFolder();
        String directory = folder.resolve("cache").toString().replace('\\', '/');
        Files.writeString(folder.resolve("chatimageconfig.json"),
                "{\"MaxFileSize\": 5120, \"serverCache\": {\"directory\": \"" + directory + "\"}}");
        ModList.get().mods.add("forge");
        BukkitScheduler scheduler = mock(BukkitScheduler.class);
        when(scheduler.runTask(eq(plugin), any(Runnable.class))).thenAnswer(call -> {
            queued.add(call.getArgument(1));
            return null;
        });
        when(server.getScheduler()).thenReturn(scheduler);
        when(server.getPluginManager()).thenReturn(mock(PluginManager.class));
        when(server.getMessenger()).thenReturn(messenger);
        when(server.getPlayer(id)).thenReturn(player);
        when(player.getUniqueId()).thenReturn(id);
        when(player.getListeningPluginChannels()).thenReturn(Collections.singleton(S2C));
        doReturn(server).when(plugin).getServer();
        doReturn(true).when(plugin).isEnabled();
        doReturn(mock(Logger.class)).when(plugin).getLogger();
    }

    @AfterEach
    void disable() {
        ModList.get().mods.clear();
        plugin.onDisable();
        assertTrue(messenger.getIncomingChannels().isEmpty());
        assertTrue(messenger.getOutgoingChannels().isEmpty());
    }

    private Runnable handshake() throws InterruptedException {
        messenger.dispatchIncomingMessage(player, C2S, hello.encode());
        Runnable task = queued.poll(3, TimeUnit.SECONDS);
        assertNotNull(task, "V2 did not schedule a response");
        verify(player, never()).sendPluginMessage(any(), anyString(), any());
        return task;
    }

    @Test
    void yieldsToChatImageModWithoutTouchingItsProtocol() {
        ModList.get().mods.add("chatimage");
        try (MockedStatic<V2> protocol = mockStatic(V2.class)) {
            plugin.onEnable();
            verify(plugin.getLogger()).warning(contains("ChatImage mod"));
            verify(server.getPluginManager()).disablePlugin(plugin);
            verify(server.getPluginManager(), never()).registerEvents(any(), any());
            assertTrue(messenger.getIncomingChannels().isEmpty());
            assertTrue(messenger.getOutgoingChannels().isEmpty());
            plugin.onDisable();
            protocol.verifyNoInteractions();
        }
    }

    @Test
    void invalidConfigurationLogsAndDoesNotAdvertiseChannels() throws Exception {
        Files.writeString(plugin.getDataFolder().toPath().resolve("chatimageconfig.json"),
                "{\"serverCache\":{\"maxFiles\":0}}");
        plugin.onEnable();
        verify(plugin.getLogger()).severe(contains("chatimageconfig.json"));
        verify(server.getPluginManager()).disablePlugin(plugin);
        verify(server.getPluginManager(), never()).registerEvents(any(), any());
        assertNull(ChatImageCodeInstance.LOGGER);
        assertTrue(messenger.getIncomingChannels().isEmpty());
        assertTrue(messenger.getOutgoingChannels().isEmpty());
    }

    @Test
    void unloadReleasesWorkersAndReenableDoesNotDeliverOldReplies() throws Exception {
        plugin.onEnable();
        Runnable stale = handshake();
        plugin.onDisable();
        assertNull(ChatImageCodeInstance.LOGGER);
        for (Thread thread : Thread.getAllStackTraces().keySet()) {
            if (thread.getName().equals("ChatImage V2") || thread.getName().equals("ChatImage index")) {
                assertFalse(thread.isAlive(), thread.getName());
            }
        }
        plugin.onEnable();
        stale.run();
        verify(player, never()).sendPluginMessage(any(), anyString(), any());
        handshake().run();
        verify(player, times(1)).sendPluginMessage(eq(plugin), eq(S2C), any());
    }

    @Test
    void servesV2OnForgeWhenChatImageModIsAbsent() throws InterruptedException {
        hello.features |= Frame.DIRECTIONAL_LIMITS;
        plugin.onEnable();
        verify(server.getPluginManager(), never()).disablePlugin(any());
        assertEquals(Collections.singleton(C2S), messenger.getIncomingChannels());
        assertEquals(Collections.singleton(S2C), messenger.getOutgoingChannels());
        handshake().run();
        ArgumentCaptor<byte[]> response = ArgumentCaptor.forClass(byte[].class);
        verify(player).sendPluginMessage(eq(plugin), eq(S2C), response.capture());
        Frame welcome = Frame.decode(response.getValue());
        assertEquals(Frame.WELCOME, welcome.type);
        assertEquals(5 << 20, welcome.maxFile);
        welcome.checkWelcome(hello);
    }

    @Test
    void dropsQueuedRepliesAfterReconnectWithSameUuid() throws InterruptedException {
        plugin.onEnable();
        Runnable pending = handshake();
        plugin.onQuit(new PlayerQuitEvent(player, null));
        Player replacement = mock(Player.class);
        when(server.getPlayer(id)).thenReturn(replacement);
        pending.run();
        verify(player, never()).sendPluginMessage(any(), anyString(), any());
        verifyNoInteractions(replacement);
    }

    @Test
    void dropsQueuedRepliesWhenClientStopsListening() throws InterruptedException {
        plugin.onEnable();
        Runnable pending = handshake();
        when(player.getListeningPluginChannels()).thenReturn(Collections.emptySet());
        pending.run();
        verify(player, never()).sendPluginMessage(any(), anyString(), any());
    }
}