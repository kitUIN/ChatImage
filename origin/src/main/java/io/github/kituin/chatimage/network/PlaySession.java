package io.github.kituin.chatimage.network;

import java.util.function.BooleanSupplier;
import java.util.function.Consumer;

/** Client-thread gate for one HELLO per Play connection, including late channel registration. */
public final class PlaySession {
    private final Consumer<Object> cleanup;
    private Object current;
    private boolean started;

    public PlaySession(Consumer<Object> cleanup) {
        this.cleanup = cleanup;
    }

    public void join(Object connection) {
        if (connection == null || connection == current) return;
        leave(current);
        current = connection;
    }

    public boolean start(Object connection, BooleanSupplier canSend) {
        if (connection == null || current != connection || started || !canSend.getAsBoolean()) return false;
        started = true;
        return true;
    }

    public boolean active(Object connection) {
        return started && current == connection;
    }

    public void leave(Object connection) {
        // Forge can also fire a null logout while preparing a new integrated server.
        if (connection == null || connection != current) return;
        current = null;
        started = false;
        cleanup.accept(connection);
    }
}
